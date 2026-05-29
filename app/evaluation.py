"""
Evaluation Module for Cybersecurity RAG Agent
==========================================
Search Metrics:  MRR, Precision@k, F1
Answer Metrics:  ROUGE-1, Grounding %, FP Rate %

All metrics are computed algorithmically — no extra LLM calls needed.
"""
import re
import math
from typing import List, Dict, Tuple
from langchain_core.documents import Document


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _tokenize(text: str) -> List[str]:
    """Lowercase, strip punctuation, split into word tokens."""
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return [t for t in text.split() if len(t) > 1]


def _is_relevant(doc: Document, question: str, threshold: int = 1) -> bool:
    """
    Heuristic relevance check: a doc is relevant if it shares at least
    `threshold` meaningful tokens with the question.
    """
    q_tokens = set(_tokenize(question))
    d_tokens = set(_tokenize(doc.page_content))
    overlap = q_tokens & d_tokens
    # Ignore very common stop words
    stopwords = {"the", "is", "in", "of", "to", "and", "a", "an",
                 "are", "for", "what", "how", "why", "can", "do"}
    meaningful = overlap - stopwords
    return len(meaningful) >= threshold


# ---------------------------------------------------------------------------
# Search Evaluation Metrics
# ---------------------------------------------------------------------------

def compute_mrr(docs: List[Document], question: str) -> float:
    """
    Mean Reciprocal Rank (MRR)
    --------------------------
    Measures how soon the FIRST relevant document appears in the ranked list.
    Score = 1/rank_of_first_relevant_doc
    Perfect score = 1.0 (first doc is relevant)
    Range: 0 – 1, Good: > 0.8
    """
    for rank, doc in enumerate(docs, start=1):
        if _is_relevant(doc, question):
            return round(1.0 / rank, 4)
    return 0.0


def compute_precision(docs: List[Document], question: str) -> float:
    """
    Precision@k
    -----------
    What fraction of the retrieved documents are actually relevant?
    Score = relevant_retrieved / total_retrieved
    Range: 0 – 1, Good: > 0.8
    """
    if not docs:
        return 0.0
    relevant = sum(1 for d in docs if _is_relevant(d, question))
    return round(relevant / len(docs), 4)


def compute_recall(docs: List[Document], question: str,
                   estimated_total_relevant: int = 3) -> float:
    """
    Recall
    ------
    What fraction of ALL relevant documents did we retrieve?
    Since we don't know the true total, we estimate it as min(k, 3).
    Score = relevant_retrieved / estimated_total_relevant
    Range: 0 – 1, Good: > 0.7
    """
    if not docs:
        return 0.0
    relevant = sum(1 for d in docs if _is_relevant(d, question))
    return round(min(relevant / estimated_total_relevant, 1.0), 4)


def compute_f1(precision: float, recall: float) -> float:
    """
    F1 Score
    --------
    Harmonic mean of precision and recall.
    Balances both — penalises if either is very low.
    Range: 0 – 1, Good: > 0.7
    """
    if precision + recall == 0:
        return 0.0
    return round(2 * precision * recall / (precision + recall), 4)


def compute_ndcg(docs: List[Document], question: str) -> float:
    """
    NDCG (Normalised Discounted Cumulative Gain)
    --------------------------------------------
    Position-aware ranking quality. Relevant docs appearing early score higher.
    Range: 0 – 1, Good: > 0.8
    """
    if not docs:
        return 0.0

    # DCG: sum of (relevance / log2(rank+1))
    dcg = 0.0
    for rank, doc in enumerate(docs, start=1):
        rel = 1.0 if _is_relevant(doc, question) else 0.0
        dcg += rel / math.log2(rank + 1)

    # Ideal DCG: all relevant docs at top positions
    n_relevant = sum(1 for d in docs if _is_relevant(d, question))
    idcg = sum(1.0 / math.log2(i + 2) for i in range(n_relevant))

    if idcg == 0:
        return 0.0
    return round(dcg / idcg, 4)


def evaluate_search(docs: List[Document], question: str) -> Dict[str, float]:
    """
    Run all search metrics and return a results dict.
    """
    precision = compute_precision(docs, question)
    recall    = compute_recall(docs, question)
    f1        = compute_f1(precision, recall)
    mrr       = compute_mrr(docs, question)
    ndcg      = compute_ndcg(docs, question)

    return {
        "mrr":       mrr,
        "precision": precision,
        "recall":    recall,
        "f1":        f1,
        "ndcg":      ndcg,
    }


# ---------------------------------------------------------------------------
# Answer Evaluation Metrics
# ---------------------------------------------------------------------------

def compute_rouge1(answer: str, reference: str) -> float:
    """
    ROUGE-1
    -------
    Unigram (word-level) overlap between the answer and the reference text.
    Reference here = concatenation of all retrieved context chunks.
    Range: 0 – 1, Good: > 0.3 (context-as-reference tends to be lower)
    """
    if not answer or not reference:
        return 0.0
    ans_tokens = set(_tokenize(answer))
    ref_tokens = set(_tokenize(reference))
    if not ref_tokens:
        return 0.0
    overlap = ans_tokens & ref_tokens
    precision = len(overlap) / len(ans_tokens) if ans_tokens else 0
    recall    = len(overlap) / len(ref_tokens) if ref_tokens else 0
    if precision + recall == 0:
        return 0.0
    return round(2 * precision * recall / (precision + recall), 4)


def compute_rouge2(answer: str, reference: str) -> float:
    """
    ROUGE-2
    -------
    Bigram (two-word phrase) overlap between answer and reference.
    Stricter than ROUGE-1 — tests phrase-level similarity.
    Range: 0 – 1, Good: > 0.2
    """
    def bigrams(tokens):
        return set(zip(tokens[:-1], tokens[1:]))

    ans_tokens = _tokenize(answer)
    ref_tokens = _tokenize(reference)
    ans_bg = bigrams(ans_tokens)
    ref_bg = bigrams(ref_tokens)
    if not ans_bg or not ref_bg:
        return 0.0
    overlap = ans_bg & ref_bg
    precision = len(overlap) / len(ans_bg)
    recall    = len(overlap) / len(ref_bg)
    if precision + recall == 0:
        return 0.0
    return round(2 * precision * recall / (precision + recall), 4)


def compute_grounding(answer: str, docs: List[Document]) -> float:
    """
    Grounding Score
    ---------------
    What fraction of the answer's sentences can be traced back to
    at least one retrieved document chunk?

    Method: for each sentence in the answer, check if it shares
    enough meaningful tokens with any retrieved doc.

    Range: 0.0 – 1.0, Good: > 0.6
    """
    if not answer or not docs:
        return 0.0

    # Split answer into sentences
    sentences = [s.strip() for s in re.split(r"[.!?]", answer) if len(s.strip()) > 10]
    if not sentences:
        return 0.0

    context_text = " ".join(d.page_content for d in docs)
    context_tokens = set(_tokenize(context_text))

    grounded = 0
    for sentence in sentences:
        sent_tokens = set(_tokenize(sentence))
        overlap = sent_tokens & context_tokens
        stopwords = {"the", "is", "in", "of", "to", "and", "a", "an",
                     "are", "for", "what", "how", "why", "can", "do",
                     "you", "your", "this", "that", "it", "be", "as"}
        meaningful_overlap = overlap - stopwords
        # A sentence is grounded if >= 30% of its meaningful words come from context
        meaningful_sent = sent_tokens - stopwords
        if meaningful_sent and len(meaningful_overlap) / len(meaningful_sent) >= 0.30:
            grounded += 1

    return round(grounded / len(sentences), 4)


def compute_fp_rate(answer: str, docs: List[Document]) -> float:
    """
    False Positive (Hallucination) Rate
    ------------------------------------
    What fraction of the answer's sentences are NOT grounded in any
    retrieved document? High FP = high hallucination risk.

    Range: 0.0 – 1.0, Good: < 0.2
    """
    grounding = compute_grounding(answer, docs)
    return round(1.0 - grounding, 4)


def compute_relevance(answer: str, question: str) -> int:
    """
    Relevance (0 or 1)
    ------------------
    Binary check: does the answer address the question at all?
    Uses token overlap heuristic.
    Returns 1 if relevant, 0 if not.
    """
    if not answer or not question:
        return 0
    q_tokens = set(_tokenize(question))
    a_tokens = set(_tokenize(answer))
    stopwords = {"the", "is", "in", "of", "to", "and", "a", "an",
                 "are", "for", "what", "how", "why", "can", "do"}
    q_meaningful = q_tokens - stopwords
    overlap = q_meaningful & a_tokens
    if not q_meaningful:
        return 1
    return 1 if len(overlap) / len(q_meaningful) >= 0.25 else 0


def evaluate_answer(answer: str, docs: List[Document], question: str) -> Dict[str, float]:
    """
    Run all answer metrics and return a results dict.
    """
    reference = " ".join(d.page_content for d in docs)
    grounding = compute_grounding(answer, docs)
    fp_rate   = compute_fp_rate(answer, docs)
    rouge1    = compute_rouge1(answer, reference)
    rouge2    = compute_rouge2(answer, reference)
    relevance = compute_relevance(answer, question)

    return {
        "rouge1":    rouge1,
        "rouge2":    rouge2,
        "grounding": grounding,
        "fp_rate":   fp_rate,
        "relevance": relevance,
    }


# ---------------------------------------------------------------------------
# Threshold Checker
# ---------------------------------------------------------------------------

def check_search_thresholds(scores: Dict[str, float], config: dict) -> Tuple[bool, List[str]]:
    """
    Check search scores against configured thresholds.
    Returns (passed: bool, failures: list of failure messages)
    """
    thresholds = config.get("evaluation", {}).get("search", {})
    failures = []

    if scores["mrr"] < thresholds.get("mrr_threshold", 0.8):
        failures.append(
            f"MRR {scores['mrr']:.3f} < {thresholds.get('mrr_threshold', 0.8)} threshold"
        )
    if scores["precision"] < thresholds.get("precision_threshold", 0.8):
        failures.append(
            f"Precision {scores['precision']:.3f} < {thresholds.get('precision_threshold', 0.8)} threshold"
        )
    if scores["f1"] < thresholds.get("f1_threshold", 0.7):
        failures.append(
            f"F1 {scores['f1']:.3f} < {thresholds.get('f1_threshold', 0.7)} threshold"
        )

    return len(failures) == 0, failures


def check_answer_thresholds(scores: Dict[str, float], config: dict) -> Tuple[bool, List[str]]:
    """
    Check answer scores against configured thresholds.
    Returns (passed: bool, failures: list of failure messages)
    """
    thresholds = config.get("evaluation", {}).get("answer", {})
    failures = []

    if scores["rouge1"] < thresholds.get("rouge1_threshold", 0.3):
        failures.append(
            f"ROUGE-1 {scores['rouge1']:.3f} < {thresholds.get('rouge1_threshold', 0.3)} threshold"
        )
    if scores["grounding"] < thresholds.get("grounding_threshold", 0.6):
        failures.append(
            f"Grounding {scores['grounding']:.3f} < {thresholds.get('grounding_threshold', 0.6)} threshold"
        )
    if scores["fp_rate"] > thresholds.get("fp_threshold", 0.2):
        failures.append(
            f"FP Rate {scores['fp_rate']:.3f} > {thresholds.get('fp_threshold', 0.2)} threshold"
        )

    return len(failures) == 0, failures
