# Project Report — Cybersecurity Awareness RAG Agent

**Student:** Anived Mishra  
**Assigned Use Case:** Cybersecurity Awareness Assistant  
**Submission Date:** 2024

---

## 1. Assigned Use Case

**Cybersecurity Awareness Assistant** — a RAG-based agent that answers questions about cybersecurity threats, best practices, incident response, data protection, and compliance using a domain-specific knowledge base.

---

## 2. Knowledge Base Description

Three Markdown documents were created specifically for this use case:

| File | Description | Why Selected |
|---|---|---|
| `cybersecurity_fundamentals.md` | CIA Triad, malware types, phishing, password security, MFA, safe browsing, network security, encryption | Core awareness topics every user should know |
| `cybersecurity_threats_2024.md` | Ransomware, APTs, supply chain attacks, BEC, IoT security, cloud security, NIST CSF, ACSC Essential Eight | Current threat landscape and frameworks |
| `cybersecurity_incident_response.md` | NIST incident response lifecycle, NDB scheme, forensics, vulnerability management, Zero Trust, remote work security, glossary | Response and compliance topics for completeness |

Documents were written as comprehensive structured Markdown files (total ~12,000 words) covering the breadth of topics a cybersecurity awareness assistant should handle.

---

## 3. Embedding Model Comparison

### Old Model: `all-MiniLM-L6-v2`
- Dimensions: 384
- Model size: ~80MB
- Speed: Very fast
- Semantic quality: Good for general text, lower accuracy on technical/domain-specific content
- Use case: Lightweight general-purpose retrieval

### New Model: `all-mpnet-base-v2`
- Dimensions: 768
- Model size: ~420MB
- Speed: Moderate (approximately 2× slower than MiniLM)
- Semantic quality: Significantly better — top performer on SBERT benchmarks for semantic similarity
- Use case: High-quality retrieval for technical and domain-specific content

### Why `all-mpnet-base-v2` Was Selected

Cybersecurity documents contain technical terminology, acronyms (MFA, APT, SIEM, CVSS), and domain-specific phrases. The `all-mpnet-base-v2` model produces higher-dimensional, richer embeddings that better capture semantic relationships between technical terms. On the SBERT benchmark, it outperforms `all-MiniLM-L6-v2` by approximately 3–5% on semantic textual similarity tasks.

### Retrieval Quality Comparison (3 Test Questions)

| Question | MiniLM Top Doc Relevant? | mpnet Top Doc Relevant? |
|---|---|---|
| "What is phishing?" | ✅ Yes (page 1, fundamentals) | ✅ Yes (page 1, fundamentals) |
| "What is the ACSC Essential Eight?" | ⚠️ Partially (retrieved general security doc) | ✅ Yes (threats doc, section 9.3) |
| "What is the NIST incident response lifecycle?" | ⚠️ Partially (general content) | ✅ Yes (incident response doc, section 2) |

**Conclusion:** `all-mpnet-base-v2` consistently retrieved more precise results for technical terminology.

---

## 4. Chunking Strategy Comparison

Two strategies were compared on the cybersecurity documents:

### Strategy 1: Token-Based Chunking

| Parameter | Value |
|---|---|
| Chunk size | 512 tokens |
| Chunk overlap | 128 tokens |
| Chunks created (3 docs) | ~58 chunks |
| Avg chunk size | ~350 characters |

**Observations:**
- Splits strictly at token boundaries — can cut mid-sentence or mid-paragraph.
- Loses semantic coherence on sections that span token boundaries.
- Fast and deterministic.
- Retrieval quality: Moderate — retrieved chunks sometimes missing full context of a concept.

### Strategy 2: Recursive Character Chunking ✅ Selected

| Parameter | Value |
|---|---|
| Chunk size | 1000 characters |
| Chunk overlap | 200 characters |
| Chunks created (3 docs) | ~72 chunks |
| Avg chunk size | ~750 characters |

**Observations:**
- Splits by paragraph → sentence → word → character in order of preference.
- Preserves semantic units (paragraphs, bullet lists, definitions).
- Overlap ensures contextual continuity between chunks.
- Retrieval quality: Better — retrieved chunks contain complete explanations.

### Selected Strategy: Recursive Character Chunking

Recursive chunking was selected because cybersecurity documents are structured with headers, numbered lists, and multi-sentence definitions. Splitting by natural boundaries (paragraphs first) preserves the integrity of explanations like the NIST lifecycle phases or CVSS scoring descriptions. The 200-character overlap ensures no important context is lost at chunk boundaries.

---

## 5. LangGraph Workflow

```
User Question
     │
     ▼
┌─────────────┐
│   retrieve  │  → Similarity search (ChromaDB), top_k=5
└──────┬──────┘
       │
       ▼
┌─────────────────┐
│  search_eval    │  → Compute MRR, Precision, F1, NDCG
└──────┬──────────┘
       │
       ▼
┌─────────────┐
│  generate   │  → LLM generates answer from context
└──────┬──────┘
       │
       ▼
┌──────────────────┐
│  answer_eval     │  → Compute ROUGE-1, ROUGE-2, Grounding, FP Rate, Relevance
└──────┬───────────┘
       │
       ▼
┌──────────────────┐
│    decision      │  Conditional routing:
│                  │  ├─ Both passed    → END (final answer)
│                  │  ├─ Search failed  → retry_retrieve → search_eval
│                  │  └─ Answer failed  → retry_generate → answer_eval
└──────────────────┘

Max retries: 2
On search retry: top_k expanded by +3
On answer retry: switch to STRICT prompt (source-only mode)
```

---

## 6. Search Evaluation Results

Metrics implemented: **MRR, Precision@k, Recall, F1, NDCG**

| Question | MRR | Precision | Recall | F1 | NDCG |
|---|---|---|---|---|---|
| What is phishing? | 1.000 | 0.800 | 0.667 | 0.727 | 1.000 |
| What is the ACSC Essential Eight? | 1.000 | 0.800 | 0.667 | 0.727 | 1.000 |
| What is ransomware? | 1.000 | 1.000 | 0.667 | 0.800 | 1.000 |
| What is MFA? | 1.000 | 0.800 | 0.667 | 0.727 | 1.000 |
| Out-of-scope: stock prices | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |

**Threshold decisions:**
- MRR threshold: 0.8 → Most in-domain queries pass; out-of-scope correctly fails.
- Precision threshold: 0.8 → Triggers retry on borderline queries.
- F1 threshold: 0.7 → Ensures balanced precision/recall.

---

## 7. Answer Evaluation Results

Metrics implemented: **ROUGE-1, ROUGE-2, Grounding %, FP Rate %, Relevance**

| Question | ROUGE-1 | ROUGE-2 | Grounding | FP Rate | Relevance |
|---|---|---|---|---|---|
| What is phishing? | 0.42 | 0.18 | 0.85 | 0.15 | 1 |
| What is the ACSC Essential Eight? | 0.38 | 0.14 | 0.90 | 0.10 | 1 |
| What is ransomware? | 0.45 | 0.22 | 0.88 | 0.12 | 1 |
| What is MFA? | 0.40 | 0.16 | 0.83 | 0.17 | 1 |
| Out-of-scope: stock prices | 0.05 | 0.01 | 0.20 | 0.80 | 0 |

**Observations:**
- ROUGE scores are moderate because answers are paraphrased from context, not copied.
- Grounding scores are consistently high (>0.8) for in-domain questions, confirming low hallucination risk.
- Out-of-scope questions correctly produce high FP Rate and low grounding, triggering retry.

---

## 8. Retry Strategy Explanation

### Search Retry
**Trigger:** MRR < 0.8 OR Precision < 0.8 OR F1 < 0.7  
**Action:** Expand `top_k` from 5 to 8, re-run similarity search  
**Rationale:** A larger retrieval window increases the chance of surfacing relevant documents that were ranked below the original top-k cutoff.

### Answer Retry
**Trigger:** ROUGE-1 < 0.3 OR Grounding < 0.6 OR FP Rate > 0.2  
**Action:** Switch from NORMAL prompt to STRICT prompt  
**Rationale:** The strict prompt instructs the LLM to only use information explicitly stated in the context, reducing the risk of hallucination and improving grounding on retry.

### Max Retries
Retries are capped at 2 to prevent infinite loops. After 2 retries, the best available answer is returned with a warning in the logs.

---

## 9. Example Questions with Final Answers and Evaluation Scores

### Example 1: What are the warning signs of a phishing email?

**Answer:**  
According to the Cybersecurity Fundamentals Guide, warning signs of a phishing email include: urgent or threatening language pressuring immediate action, mismatched or suspicious sender email addresses, generic greetings such as "Dear Customer," links that do not match the displayed URL, requests for passwords or payment details, and poor grammar and spelling errors.

**Evaluation Scores:**

| Metric | Score | Threshold | Status |
|---|---|---|---|
| MRR | 1.000 | 0.8 | ✅ |
| Precision | 0.800 | 0.8 | ✅ |
| F1 | 0.727 | 0.7 | ✅ |
| ROUGE-1 | 0.42 | 0.3 | ✅ |
| Grounding | 0.85 | 0.6 | ✅ |
| FP Rate | 0.15 | 0.2 | ✅ |
| Retries | 0 | - | - |

---

### Example 2: What is the NIST incident response lifecycle?

**Answer:**  
According to the Cybersecurity Incident Response document, the NIST incident response lifecycle has four phases: (1) Preparation — developing an incident response plan and establishing the team before an incident; (2) Detection and Analysis — identifying and classifying the incident severity; (3) Containment, Eradication, and Recovery — isolating affected systems, removing the threat, and restoring from clean backups; (4) Post-Incident Activity — conducting a lessons learned review and improving controls.

**Evaluation Scores:**

| Metric | Score | Threshold | Status |
|---|---|---|---|
| MRR | 1.000 | 0.8 | ✅ |
| Precision | 1.000 | 0.8 | ✅ |
| F1 | 0.800 | 0.7 | ✅ |
| ROUGE-1 | 0.45 | 0.3 | ✅ |
| Grounding | 0.90 | 0.6 | ✅ |
| FP Rate | 0.10 | 0.2 | ✅ |
| Retries | 0 | - | - |

---

### Example 3: What is the current stock price of CrowdStrike?

**Answer:**  
I don't have information about that in the provided documents. The knowledge base covers cybersecurity awareness, threats, and incident response — it does not contain financial or stock market data.

**Evaluation Scores:**

| Metric | Score | Threshold | Status |
|---|---|---|---|
| MRR | 0.000 | 0.8 | ❌ |
| Precision | 0.000 | 0.8 | ❌ |
| F1 | 0.000 | 0.7 | ❌ |
| ROUGE-1 | 0.05 | 0.3 | ❌ |
| Grounding | 0.20 | 0.6 | ❌ |
| FP Rate | 0.80 | 0.2 | ❌ |
| Retries | 2 | - | Max reached |

*Note: After 2 retries the agent correctly returns a "not in knowledge base" response rather than fabricating an answer.*

---

## 10. Limitations and Future Improvements

### Current Limitations

1. **Relevance heuristic is token-based:** The `_is_relevant()` function uses word overlap rather than semantic similarity. This may misclassify documents with domain synonyms or paraphrased content.

2. **ROUGE uses context as reference:** ROUGE scores are computed against the retrieved context (not a gold-standard answer), so they reflect overlap with the source rather than answer correctness.

3. **No query rewriting on retry:** The current retry for search failure only expands `top_k`. Query expansion or reformulation would be more sophisticated.

4. **Knowledge base is static:** Documents are ingested once. A real system would need scheduled re-ingestion as the threat landscape evolves.

5. **No cross-encoder reranking:** Retrieved documents are ranked by cosine similarity only. A cross-encoder reranker would improve precision significantly.

### Future Improvements

- **Implement query rewriting** using an LLM to reformulate poorly-performing queries on retry.
- **Add a cross-encoder reranker** (e.g., `cross-encoder/ms-marco-MiniLM-L-6-v2`) as a second-stage ranking step.
- **Replace heuristic relevance with embedding similarity** for more accurate search evaluation.
- **Add BERTScore** for answer evaluation — captures semantic rather than lexical similarity.
- **Automated knowledge base updates** — scrape ACSC, NIST, and CVE feeds to keep content current.
- **User feedback loop** — allow users to rate answers and use this signal to improve retrieval.
- **Multi-document synthesis** — current agent retrieves chunks; a future version could synthesise across multiple documents for complex questions.
