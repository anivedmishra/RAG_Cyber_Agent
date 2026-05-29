"""
Cybersecurity Awareness RAG Agent
==================================
LangGraph workflow:
  START
    → retrieve
    → search_eval
    → generate
    → answer_eval
    → decision
        → passed  → END
        → failed  → retry_retrieve (if search failed) or retry_generate (if answer failed)
                  → back to search_eval / answer_eval
                  → max retries → END (with warning)
"""
import os
import yaml
from typing import List
from colorama import Fore, Style
from dotenv import load_dotenv

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.documents import Document
from langgraph.graph import StateGraph, END

from app.graph import GraphState
from app.evaluation import (
    evaluate_search,
    evaluate_answer,
    check_search_thresholds,
    check_answer_thresholds,
)

load_dotenv()


# ── Prompts ──────────────────────────────────────────────────────────────────

NORMAL_SYSTEM_PROMPT = """You are a cybersecurity awareness assistant.

Answer the user's question using ONLY the information provided in the context below.

RULES:
1. If the answer is clearly in the context, provide a clear and concise response.
2. If the answer is NOT in the context, say: "I don't have information about that in the provided documents."
3. Do NOT make up information or use external knowledge.
4. Cite the source document when answering (e.g., "According to [source]...").
5. Be specific and helpful — focus on practical cybersecurity guidance.

Context:
{context}
"""

STRICT_SYSTEM_PROMPT = """You are a cybersecurity awareness assistant operating in STRICT SOURCE-ONLY mode.

Answer the user's question using ONLY the EXACT information provided in the context below.

STRICT RULES:
1. ONLY use information that is explicitly stated in the context.
2. Do NOT infer, extrapolate, or add any information not present word-for-word in the context.
3. If information is not in the context, clearly say so.
4. Quote or closely paraphrase the source text.
5. Cite the source document for every claim.

Context:
{context}
"""


# ── Agent ─────────────────────────────────────────────────────────────────────

class RAGAgent:
    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, "r") as f:
            self.config = yaml.safe_load(f)

        # Embeddings — new model: all-mpnet-base-v2
        self.embeddings = HuggingFaceEmbeddings(
            model_name=self.config["embeddings"]["model_name"]
        )

        # Vector store
        self.vectorstore = Chroma(
            collection_name=self.config["vectordb"]["collection_name"],
            embedding_function=self.embeddings,
            persist_directory=self.config["vectordb"]["persist_directory"],
        )

        # LLM
        self.llm = ChatOpenAI(
            model=self.config["llm"]["model"],
            temperature=self.config["llm"]["temperature"],
        )

        # Prompts
        self.normal_prompt = ChatPromptTemplate.from_messages([
            ("system", NORMAL_SYSTEM_PROMPT),
            ("human", "{question}"),
        ])
        self.strict_prompt = ChatPromptTemplate.from_messages([
            ("system", STRICT_SYSTEM_PROMPT),
            ("human", "{question}"),
        ])

        self.max_retries = self.config.get("evaluation", {}).get("max_retries", 2)

    # ── Node: Retrieve ────────────────────────────────────────────────────────

    def retrieve_node(self, state: GraphState) -> GraphState:
        """Retrieve relevant documents from the vector store."""
        question = state["question"]
        mode     = state.get("retrieval_mode", "normal")

        # On retry: expand top_k to surface more candidates
        top_k = self.config["retrieval"]["top_k"]
        if mode == "expanded":
            top_k = min(top_k + 3, 10)
            print(f"{Fore.YELLOW}  ↺ Retry retrieval: expanding top_k to {top_k}{Style.RESET_ALL}")

        docs = self.vectorstore.similarity_search(question, k=top_k)

        sources = [
            {"source": d.metadata.get("source", "Unknown"),
             "page":   d.metadata.get("page", "N/A")}
            for d in docs
        ]

        state["context"] = docs
        state["sources"] = sources
        return state

    # ── Node: Search Evaluation ───────────────────────────────────────────────

    def search_eval_node(self, state: GraphState) -> GraphState:
        """Evaluate retrieval quality: MRR, Precision, F1, NDCG."""
        docs     = state["context"]
        question = state["question"]

        scores = evaluate_search(docs, question)
        passed, failures = check_search_thresholds(scores, self.config)

        state["search_mrr"]       = scores["mrr"]
        state["search_precision"] = scores["precision"]
        state["search_f1"]        = scores["f1"]
        state["search_passed"]    = passed

        print(f"\n{Fore.CYAN}── Search Evaluation ──{Style.RESET_ALL}")
        print(f"  MRR:       {scores['mrr']:.3f}  {'✅' if scores['mrr'] >= 0.8 else '⚠️'}")
        print(f"  Precision: {scores['precision']:.3f}  {'✅' if scores['precision'] >= 0.8 else '⚠️'}")
        print(f"  Recall:    {scores['recall']:.3f}")
        print(f"  F1:        {scores['f1']:.3f}  {'✅' if scores['f1'] >= 0.7 else '⚠️'}")
        print(f"  NDCG:      {scores['ndcg']:.3f}")
        if failures:
            print(f"  {Fore.YELLOW}Failures: {', '.join(failures)}{Style.RESET_ALL}")
        print(f"  Result: {'✅ PASSED' if passed else '❌ FAILED'}")

        return state

    # ── Node: Generate ────────────────────────────────────────────────────────

    def generate_node(self, state: GraphState) -> GraphState:
        """Generate an answer using the retrieved context."""
        question = state["question"]
        context  = state["context"]
        mode     = state.get("generation_mode", "normal")

        if not context:
            state["answer"] = (
                "I don't have any relevant cybersecurity information to answer this question."
            )
            return state

        context_text = "\n\n".join([
            f"[Source: {d.metadata.get('source','Unknown')}, "
            f"Page: {d.metadata.get('page','N/A')}]\n{d.page_content}"
            for d in context
        ])

        prompt = self.strict_prompt if mode == "strict" else self.normal_prompt
        if mode == "strict":
            print(f"{Fore.YELLOW}  ↺ Retry generation: using STRICT prompt{Style.RESET_ALL}")

        chain    = prompt | self.llm
        response = chain.invoke({"context": context_text, "question": question})
        state["answer"] = response.content
        return state

    # ── Node: Answer Evaluation ───────────────────────────────────────────────

    def answer_eval_node(self, state: GraphState) -> GraphState:
        """Evaluate answer quality: ROUGE-1, Grounding, FP Rate, Relevance."""
        answer   = state["answer"]
        docs     = state["context"]
        question = state["question"]

        scores = evaluate_answer(answer, docs, question)
        passed, failures = check_answer_thresholds(scores, self.config)

        state["answer_rouge1"]   = scores["rouge1"]
        state["answer_grounding"] = scores["grounding"]
        state["answer_fp_rate"]  = scores["fp_rate"]
        state["answer_passed"]   = passed

        # Build full eval log
        state["eval_log"] = {
            "search": {
                "mrr":       state.get("search_mrr", 0),
                "precision": state.get("search_precision", 0),
                "f1":        state.get("search_f1", 0),
                "passed":    state.get("search_passed", False),
            },
            "answer": {
                "rouge1":    scores["rouge1"],
                "rouge2":    scores["rouge2"],
                "grounding": scores["grounding"],
                "fp_rate":   scores["fp_rate"],
                "relevance": scores["relevance"],
                "passed":    passed,
            },
            "retries": state.get("retry_count", 0),
        }

        print(f"\n{Fore.CYAN}── Answer Evaluation ──{Style.RESET_ALL}")
        print(f"  ROUGE-1:   {scores['rouge1']:.3f}  {'✅' if scores['rouge1'] >= 0.3 else '⚠️'}")
        print(f"  ROUGE-2:   {scores['rouge2']:.3f}")
        print(f"  Grounding: {scores['grounding']:.3f}  {'✅' if scores['grounding'] >= 0.6 else '⚠️'}")
        print(f"  FP Rate:   {scores['fp_rate']:.3f}  {'✅' if scores['fp_rate'] <= 0.2 else '⚠️'}")
        print(f"  Relevance: {scores['relevance']}  {'✅' if scores['relevance'] == 1 else '⚠️'}")
        if failures:
            print(f"  {Fore.YELLOW}Failures: {', '.join(failures)}{Style.RESET_ALL}")
        print(f"  Result: {'✅ PASSED' if passed else '❌ FAILED'}")

        return state

    # ── Node: Decision ────────────────────────────────────────────────────────

    def decision_node(self, state: GraphState) -> str:
        """
        Routing logic:
          - Both passed          → 'final'
          - Search failed        → 'retry_retrieve'
          - Only answer failed   → 'retry_generate'
          - Max retries reached  → 'final' (with warning)
        """
        retries      = state.get("retry_count", 0)
        search_ok    = state.get("search_passed", True)
        answer_ok    = state.get("answer_passed", True)

        if retries >= self.max_retries:
            print(f"{Fore.RED}  Max retries ({self.max_retries}) reached — returning best answer{Style.RESET_ALL}")
            return "final"

        if search_ok and answer_ok:
            print(f"\n{Fore.GREEN}✅ All evaluations passed — returning final answer{Style.RESET_ALL}")
            return "final"

        if not search_ok:
            print(f"\n{Fore.YELLOW}↺ Search failed — retrying retrieval with expanded top_k{Style.RESET_ALL}")
            return "retry_retrieve"

        # search ok but answer failed
        print(f"\n{Fore.YELLOW}↺ Answer failed — retrying generation with strict prompt{Style.RESET_ALL}")
        return "retry_generate"

    # ── Node: Retry Retrieve ──────────────────────────────────────────────────

    def retry_retrieve_node(self, state: GraphState) -> GraphState:
        """Increment retry count, switch to expanded mode, re-retrieve."""
        state["retry_count"]    = state.get("retry_count", 0) + 1
        state["retrieval_mode"] = "expanded"
        return self.retrieve_node(state)

    # ── Node: Retry Generate ──────────────────────────────────────────────────

    def retry_generate_node(self, state: GraphState) -> GraphState:
        """Increment retry count, switch to strict mode, re-generate."""
        state["retry_count"]     = state.get("retry_count", 0) + 1
        state["generation_mode"] = "strict"
        return self.generate_node(state)

    # ── Build Graph ───────────────────────────────────────────────────────────

    def build_graph(self):
        """
        Build the LangGraph workflow.

        Graph structure:
          START
            → retrieve
            → search_eval
            → generate
            → answer_eval
            → decision  (conditional routing)
                'final'          → END
                'retry_retrieve' → retry_retrieve → search_eval → generate → answer_eval → decision
                'retry_generate' → retry_generate → answer_eval → decision
        """
        workflow = StateGraph(GraphState)

        # Add all nodes
        workflow.add_node("retrieve",        self.retrieve_node)
        workflow.add_node("search_eval",     self.search_eval_node)
        workflow.add_node("generate",        self.generate_node)
        workflow.add_node("answer_eval",     self.answer_eval_node)
        workflow.add_node("retry_retrieve",  self.retry_retrieve_node)
        workflow.add_node("retry_generate",  self.retry_generate_node)

        # Main path
        workflow.set_entry_point("retrieve")
        workflow.add_edge("retrieve",    "search_eval")
        workflow.add_edge("search_eval", "generate")
        workflow.add_edge("generate",    "answer_eval")

        # Decision node (conditional)
        workflow.add_conditional_edges(
            "answer_eval",
            self.decision_node,
            {
                "final":          END,
                "retry_retrieve": "retry_retrieve",
                "retry_generate": "retry_generate",
            },
        )

        # Retry paths loop back
        workflow.add_edge("retry_retrieve", "search_eval")
        workflow.add_edge("retry_generate", "answer_eval")

        return workflow.compile()

    # ── Public Query Interface ────────────────────────────────────────────────

    def query(self, question: str) -> dict:
        """Run the full RAG pipeline for a question."""
        graph = self.build_graph()

        result = graph.invoke({
            "question":        question,
            "context":         [],
            "answer":          "",
            "sources":         [],
            "retry_count":     0,
            "retrieval_mode":  "normal",
            "generation_mode": "normal",
            "search_mrr":      0.0,
            "search_precision": 0.0,
            "search_f1":       0.0,
            "search_passed":   False,
            "answer_rouge1":   0.0,
            "answer_grounding": 0.0,
            "answer_fp_rate":  0.0,
            "answer_passed":   False,
            "eval_log":        {},
        })

        # Print final eval summary
        self._print_eval_summary(result.get("eval_log", {}))

        return {
            "question": question,
            "answer":   result["answer"],
            "sources":  result["sources"],
            "eval_log": result.get("eval_log", {}),
        }

    def _print_eval_summary(self, log: dict):
        """Print a clean final evaluation summary."""
        if not log:
            return
        print(f"\n{Fore.CYAN}{'─'*50}")
        print(f"📊 Final Evaluation Summary")
        print(f"{'─'*50}{Style.RESET_ALL}")

        s = log.get("search", {})
        a = log.get("answer", {})

        print(f"  Search  │ MRR: {s.get('mrr',0):.3f}  Precision: {s.get('precision',0):.3f}  F1: {s.get('f1',0):.3f}  {'✅' if s.get('passed') else '❌'}")
        print(f"  Answer  │ ROUGE-1: {a.get('rouge1',0):.3f}  Grounding: {a.get('grounding',0):.3f}  FP: {a.get('fp_rate',0):.3f}  {'✅' if a.get('passed') else '❌'}")
        print(f"  Retries │ {log.get('retries', 0)}")
        print(f"{Fore.CYAN}{'─'*50}{Style.RESET_ALL}\n")
