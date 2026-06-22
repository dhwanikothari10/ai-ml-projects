"""Retrieval + grounded answer generation.

The model is only ever shown the retrieved chunks, never the whole document
and never its own general knowledge as a substitute. The prompt explicitly
requires citing which source/page each claim came from, and requires saying
NOT_IN_DOCUMENTS if the retrieved chunks don't actually contain the answer —
the same grounding discipline as the NL-to-SQL project's CANNOT_ANSWER,
applied here to unstructured text instead of a database schema.
"""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

TOP_K = 4  # how many chunks to retrieve per question

ANSWER_PROMPT = """You are a document Q&A assistant. Answer the question using
ONLY the excerpts below. Each excerpt is labeled with its source file and
page number.

Rules:
- If the excerpts don't contain enough information to answer, respond with
  exactly: NOT_IN_DOCUMENTS
- Never use outside knowledge, even if you happen to know the answer.
- After each claim, cite the source in this exact format: (source_file, p.page_number)
- Be concise. Do not repeat the excerpts verbatim — summarize in your own words.

Excerpts:
{context}

Question: {question}
"""


def _format_context(chunks) -> str:
    parts = []
    for c in chunks:
        src = c.metadata.get("source_file", "unknown")
        page = c.metadata.get("page_number", "?")
        parts.append(f"[{src}, p.{page}]\n{c.page_content}")
    return "\n\n---\n\n".join(parts)


def retrieve(store, question: str, k: int = TOP_K):
    """Return the top-k most relevant chunks for a question, plus their
    similarity scores (useful for showing retrieval confidence in the UI)."""
    results = store.similarity_search_with_score(question, k=k)
    return results  # list of (Document, score) tuples


def answer_question(store, question: str, llm, k: int = TOP_K):
    """Full RAG pipeline: retrieve relevant chunks, then ask the LLM to
    answer strictly from them. Returns (answer_text, retrieved_chunks)."""
    results = retrieve(store, question, k=k)
    chunks = [doc for doc, score in results]

    if not chunks:
        return "NOT_IN_DOCUMENTS", []

    context = _format_context(chunks)
    prompt = ChatPromptTemplate.from_template(ANSWER_PROMPT)
    chain = prompt | llm | StrOutputParser()
    answer = chain.invoke({"context": context, "question": question})

    return answer.strip(), results
