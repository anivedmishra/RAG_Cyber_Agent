# 🔐 Cybersecurity Awareness RAG Agent

A domain-specific RAG agent that answers cybersecurity questions using LangGraph, ChromaDB, and HuggingFace embeddings — with built-in search and answer evaluation + automatic retry logic.

## Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Add your OpenAI API key
echo "OPENAI_API_KEY=your-key-here" > .env

# Ingest the cybersecurity knowledge base
python app/ingest.py

# Run interactive CLI
python main.py

# Or run the Streamlit UI
streamlit run streamlit_app.py
```

## Project Structure

```
rag-cyber-agent/
  app/
    agent.py              ← LangGraph workflow + all nodes
    graph.py              ← GraphState schema
    ingest.py             ← Document ingestion pipeline
    chunking_strategies.py← 4 chunking strategies
    evaluation.py         ← All search + answer metrics
    main.py               ← CLI entry point
  data/
    docs/
      cybersecurity_fundamentals.md
      cybersecurity_threats_2024.md
      cybersecurity_incident_response.md
  evaluation_questions.json ← 12 test questions
  config.yaml               ← Model and threshold config
  PROJECT_REPORT.md         ← Full project report
  requirements.txt
```

## LangGraph Workflow

```
Question → Retrieve → Search Eval → Generate → Answer Eval → Decision
                                                                  ├─ Passed → END
                                                                  ├─ Search failed → retry_retrieve (expanded top_k)
                                                                  └─ Answer failed → retry_generate (strict prompt)
```

## Evaluation Metrics

| Type | Metrics |
|---|---|
| Search | MRR, Precision@k, Recall, F1, NDCG |
| Answer | ROUGE-1, ROUGE-2, Grounding %, FP Rate %, Relevance |

## Embedding Model

- **Old:** `all-MiniLM-L6-v2` (384 dims)
- **New:** `all-mpnet-base-v2` (768 dims) — better semantic accuracy for technical content
