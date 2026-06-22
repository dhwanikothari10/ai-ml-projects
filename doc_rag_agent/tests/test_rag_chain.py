"""Tests for rag_chain.py that don't require any API key or network call —
they test the pure logic: context formatting and citation metadata."""

from langchain_core.documents import Document

from rag_chain import _format_context


def test_format_context_includes_source_and_page():
    docs = [
        Document(
            page_content="Refunds are issued within 14 days.",
            metadata={"source_file": "policy.pdf", "page_number": 3},
        )
    ]
    formatted = _format_context(docs)
    assert "policy.pdf" in formatted
    assert "p.3" in formatted
    assert "Refunds are issued within 14 days." in formatted


def test_format_context_handles_missing_metadata_gracefully():
    docs = [Document(page_content="Some text with no metadata.", metadata={})]
    formatted = _format_context(docs)
    assert "unknown" in formatted
    assert "p.?" in formatted


def test_format_context_joins_multiple_chunks_with_separator():
    docs = [
        Document(page_content="First chunk.", metadata={"source_file": "a.pdf", "page_number": 1}),
        Document(page_content="Second chunk.", metadata={"source_file": "a.pdf", "page_number": 2}),
    ]
    formatted = _format_context(docs)
    assert "First chunk." in formatted
    assert "Second chunk." in formatted
    assert formatted.count("---") == 1
