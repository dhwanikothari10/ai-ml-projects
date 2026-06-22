"""Streamlit front-end: upload PDFs, then ask questions answered strictly
from their contents, with citations back to source file + page number.

Run with: streamlit run app.py
"""

import os
from dotenv import load_dotenv

load_dotenv()

import streamlit as st

from llm import get_llm
from ingest import build_or_update_index, get_existing_index, index_is_empty, DOCS_DIR
from rag_chain import answer_question

os.makedirs(DOCS_DIR, exist_ok=True)

st.set_page_config(page_title="Ask Your Documents", page_icon="📄", layout="centered")
st.title("📄 Ask Your Documents")
st.caption(
    "Upload one or more PDFs, then ask questions in plain English. "
    "Answers are generated strictly from the document content, with citations "
    "back to the exact source file and page — never from the model's general knowledge."
)

# ---- File upload + ingestion ----
uploaded_files = st.file_uploader(
    "Upload PDF(s)", type=["pdf"], accept_multiple_files=True
)

if uploaded_files:
    saved_paths = []
    for f in uploaded_files:
        path = os.path.join(DOCS_DIR, f.name)
        with open(path, "wb") as out:
            out.write(f.getbuffer())
        saved_paths.append(path)

    if st.button("Process documents"):
        with st.spinner("Reading, chunking, and embedding your documents..."):
            build_or_update_index(saved_paths)
        st.success(f"Indexed {len(saved_paths)} document(s). Ask away below.")

st.divider()

# ---- Q&A ----
if index_is_empty():
    st.info("Upload and process at least one PDF before asking questions.")
    st.stop()

question = st.text_input(
    "Ask a question about your documents",
    placeholder="What does section 3 say about refund eligibility?",
)
run_clicked = st.button("Ask", type="primary")

if run_clicked and not question.strip():
    st.warning("Type a question first.")

if run_clicked and question.strip():
    try:
        llm = get_llm()
    except Exception as e:
        st.error(f"Could not initialize the LLM: {e}")
        st.stop()

    store = get_existing_index()

    with st.spinner("Searching documents and generating an answer..."):
        answer, results = answer_question(store, question, llm)

    if answer.strip().upper() == "NOT_IN_DOCUMENTS":
        st.warning(
            "This question can't be answered from the uploaded documents. "
            "Try rephrasing, or upload a document that covers this topic."
        )
        st.stop()

    st.markdown("**Answer:**")
    st.write(answer)

    with st.expander(f"Show retrieved excerpts ({len(results)} chunks used)"):
        for doc, score in results:
            src = doc.metadata.get("source_file", "unknown")
            page = doc.metadata.get("page_number", "?")
            ocr_flag = " · 🔍 OCR-extracted (scanned page, lower confidence)" if doc.metadata.get("ocr_used") else ""
            st.markdown(f"**{src}, page {page}** — similarity distance: `{score:.3f}`{ocr_flag}")
            st.caption(doc.page_content[:500] + ("..." if len(doc.page_content) > 500 else ""))
            st.divider()
