"""
Cybersecurity Awareness RAG Agent — Streamlit UI
"""
import os
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="Cybersecurity Awareness Agent",
    page_icon="🔐",
    layout="centered",
)

VECTORSTORE_DB = Path("./vectorstore/chroma.sqlite3")


def check_api_key() -> bool:
    return bool(os.getenv("OPENAI_API_KEY"))


@st.cache_resource(show_spinner="Loading cybersecurity knowledge base…")
def load_agent():
    if not VECTORSTORE_DB.exists():
        from app.ingest import DocumentIngestion
        DocumentIngestion(strategy="recursive").run()
    from app.agent import RAGAgent
    return RAGAgent()


def format_source(meta: dict) -> str:
    raw  = meta.get("source", "Unknown")
    name = Path(raw).stem.replace("-", " ").replace("_", " ").title()
    page = meta.get("page", "N/A")
    return f"**{name}** — section {page}"


def render_eval_scores(eval_log: dict):
    """Render evaluation scores in an expander."""
    if not eval_log:
        return
    s = eval_log.get("search", {})
    a = eval_log.get("answer", {})
    with st.expander("📊 Evaluation Scores", expanded=False):
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Search Quality**")
            st.metric("MRR",       f"{s.get('mrr', 0):.3f}",       delta="✅" if s.get('mrr', 0) >= 0.8 else "⚠️")
            st.metric("Precision", f"{s.get('precision', 0):.3f}",  delta="✅" if s.get('precision', 0) >= 0.8 else "⚠️")
            st.metric("F1",        f"{s.get('f1', 0):.3f}",         delta="✅" if s.get('f1', 0) >= 0.7 else "⚠️")
        with col2:
            st.markdown("**Answer Quality**")
            st.metric("ROUGE-1",   f"{a.get('rouge1', 0):.3f}",     delta="✅" if a.get('rouge1', 0) >= 0.3 else "⚠️")
            st.metric("Grounding", f"{a.get('grounding', 0):.3f}",  delta="✅" if a.get('grounding', 0) >= 0.6 else "⚠️")
            st.metric("FP Rate",   f"{a.get('fp_rate', 0):.3f}",    delta="✅" if a.get('fp_rate', 0) <= 0.2 else "⚠️")
        st.caption(f"Retries used: {eval_log.get('retries', 0)}")


# ── Sidebar ────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🔐 Cybersecurity Awareness Agent")
    st.markdown(
        "Ask anything about **cybersecurity threats**, **best practices**, "
        "**incident response**, **phishing**, **passwords**, and more. "
        "Answers are grounded in the loaded documents."
    )
    st.divider()
    st.subheader("Knowledge Base")
    st.markdown(
        "- Cybersecurity Fundamentals Guide\n"
        "- Threat Landscape & Best Practices\n"
        "- Incident Response & Data Protection\n"
    )
    st.divider()
    st.subheader("Evaluation Metrics")
    st.markdown(
        "Each answer is evaluated for:\n"
        "- 🔍 MRR, Precision, F1 (search quality)\n"
        "- 📝 ROUGE-1, Grounding, FP Rate (answer quality)\n"
        "- ↺ Automatic retry if thresholds not met\n"
    )
    st.divider()
    if st.button("Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# ── Main ───────────────────────────────────────────────────────────────────
st.title("🔐 Cybersecurity Awareness Agent")
st.caption("Grounded answers from your cybersecurity knowledge base · Powered by GPT-4.1-mini + LangGraph")

if not check_api_key():
    st.error("**OPENAI_API_KEY is not set.** Add it to a `.env` file.")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("Sources", expanded=False):
                for s in msg["sources"]:
                    st.markdown(f"- {format_source(s)}")
        if msg.get("eval_log"):
            render_eval_scores(msg["eval_log"])

agent = load_agent()

if prompt := st.chat_input("Ask about cybersecurity threats, best practices, or incident response…"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Searching knowledge base…"):
            result = agent.query(prompt)

        answer   = result["answer"]
        sources  = result.get("sources", [])
        eval_log = result.get("eval_log", {})

        st.markdown(answer)
        if sources:
            with st.expander("Sources", expanded=False):
                for s in sources:
                    st.markdown(f"- {format_source(s)}")
        render_eval_scores(eval_log)

    st.session_state.messages.append({
        "role":     "assistant",
        "content":  answer,
        "sources":  sources,
        "eval_log": eval_log,
    })
