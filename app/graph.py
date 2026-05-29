"""
LangGraph State Machine
Defines the RAG workflow with evaluation and retry:
Retrieve → Search Eval → Generate → Answer Eval → Decision → (Retry or Final Answer)
"""
from typing import TypedDict, List, Optional
from langchain_core.documents import Document


class GraphState(TypedDict):
    """
    State schema for the cybersecurity RAG graph

    Attributes:
        question:           User's input question
        context:            Retrieved document chunks
        answer:             Generated answer
        sources:            Source metadata for citations
        retry_count:        Number of retries so far
        retrieval_mode:     'normal' or 'expanded' (used on retry)
        generation_mode:    'normal' or 'strict' (used on retry)

        # Search evaluation scores
        search_mrr:         Mean Reciprocal Rank
        search_precision:   Precision@k
        search_f1:          F1 score of retrieval
        search_passed:      Whether search eval passed thresholds

        # Answer evaluation scores
        answer_rouge1:      ROUGE-1 score vs reference context
        answer_grounding:   % of answer claims grounded in context
        answer_fp_rate:     % of answer claims NOT in context (hallucination)
        answer_passed:      Whether answer eval passed thresholds

        # Final evaluation log (printed at end)
        eval_log:           Dict of all scores for logging
    """
    question: str
    context: List[Document]
    answer: str
    sources: List[dict]
    retry_count: int
    retrieval_mode: str
    generation_mode: str

    # Search eval
    search_mrr: float
    search_precision: float
    search_f1: float
    search_passed: bool

    # Answer eval
    answer_rouge1: float
    answer_grounding: float
    answer_fp_rate: float
    answer_passed: bool

    # Log
    eval_log: dict
