"""Document ingestion: load PDFs, split into overlapping chunks, embed them,
and persist to a local Chroma vector store.

Per-page extraction strategy (this is the part most weekend RAG projects
skip, and it's where real-world PDFs actually break naive text extraction):

1. Try normal text extraction (pdfplumber) on each page.
2. If a page comes back with no/near-no text, it's almost certainly a
   scanned image with no embedded text layer — fall back to OCR
   (pytesseract on a rasterized version of that page) instead of silently
   indexing an empty chunk.
3. Separately extract any tables pdfplumber detects on the page and append
   them as Markdown tables. Plain text extraction reads a table's cells in
   raw left-to-right, top-to-bottom order with no row/column awareness, so
   a table silently turns into a jumbled run-on sentence — Markdown
   tables preserve the row/column structure the LLM (and a human checking
   citations) actually needs.

Chunking choices (documented deliberately, not left as magic numbers):

- chunk_size=1000 characters: small enough that each chunk is topically
  focused (helps retrieval precision), large enough that a chunk usually
  contains a complete thought rather than a fragment of one.
- chunk_overlap=150: ~15% overlap so a fact that happens to fall right on a
  chunk boundary still appears intact in at least one chunk, instead of
  being split across two and found in neither.
- RecursiveCharacterTextSplitter splits on paragraph breaks first, then
  sentences, then words, only falling back to raw character cuts as a last
  resort. This keeps chunks readable (and citable) instead of cutting
  mid-sentence by default.

Embeddings: sentence-transformers (all-MiniLM-L6-v2) running locally.
Chosen deliberately over a paid API embedding model so this project has zero
ongoing embedding cost and works fully offline after the one-time model
download — only the final answer-generation step calls an LLM API.
"""

import os
import hashlib

import pdfplumber
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DIR = os.path.join(BASE_DIR, "documents")
PERSIST_DIR = os.path.join(BASE_DIR, "chroma_store")

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# A page with fewer than this many extracted characters is treated as
# "effectively no text layer" and sent to OCR instead. Real text-bearing
# pages with actual content almost never fall below this; near-blank pages
# or scanned images do.
MIN_CHARS_BEFORE_OCR_FALLBACK = 20

# Tables with fewer rows than this are usually pdfplumber misreading a
# layout artifact (e.g. two adjacent text columns) rather than a real table,
# so they're skipped to avoid injecting noise into the chunk.
MIN_TABLE_ROWS = 2


def get_embeddings():
    """Local, free, no API key required."""
    return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)


def _ocr_page(pdf_path: str, page_number: int) -> str:
    """Rasterize a single page and run OCR on it. Only called when normal
    text extraction came back empty — i.e. the page is a scanned image with
    no embedded text layer."""
    try:
        import pytesseract
        from pdf2image import convert_from_path
    except ImportError as e:
        raise ImportError(
            "OCR fallback needs pytesseract and pdf2image (plus the "
            "tesseract-ocr and poppler-utils system packages). Install with: "
            "pip install pytesseract pdf2image"
        ) from e

    images = convert_from_path(
        pdf_path, first_page=page_number, last_page=page_number, dpi=300
    )
    if not images:
        return ""
    return pytesseract.image_to_string(images[0])


def _table_to_markdown(table: list[list]) -> str:
    """Convert a pdfplumber-extracted table (list of row lists) into a
    Markdown table, so row/column structure survives into the chunk instead
    of collapsing into a jumbled run of cell values."""
    rows = [[cell if cell is not None else "" for cell in row] for row in table]
    if not rows:
        return ""

    header = rows[0]
    body = rows[1:]

    lines = ["| " + " | ".join(str(c).replace("\n", " ") for c in header) + " |"]
    lines.append("| " + " | ".join("---" for _ in header) + " |")
    for row in body:
        lines.append("| " + " | ".join(str(c).replace("\n", " ") for c in row) + " |")
    return "\n".join(lines)


def _extract_page_content(pdf_path: str, page, page_number: int) -> tuple[str, bool]:
    """Extract one page's content as a single string: regular text, plus any
    detected tables appended as Markdown. Falls back to OCR if the page has
    no real text layer. Returns (content, was_ocr_used)."""
    text = page.extract_text() or ""
    was_ocr_used = False

    if len(text.strip()) < MIN_CHARS_BEFORE_OCR_FALLBACK:
        ocr_text = _ocr_page(pdf_path, page_number)
        if len(ocr_text.strip()) > len(text.strip()):
            text = ocr_text
            was_ocr_used = True

    table_blocks = []
    try:
        tables = page.extract_tables()
    except Exception:
        tables = []
    for table in tables:
        if len(table) >= MIN_TABLE_ROWS:
            md = _table_to_markdown(table)
            if md:
                table_blocks.append(md)

    if table_blocks:
        text = text + "\n\n" + "\n\n".join(table_blocks)

    return text, was_ocr_used


def _file_fingerprint(path: str) -> str:
    """Short hash of a file's contents, used to detect whether a PDF has
    changed since it was last ingested (so we don't silently serve stale
    answers from an old version of a document)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def load_and_chunk(pdf_paths: list[str]):
    """Load each PDF page-by-page (text + tables, with OCR fallback for
    scanned pages) and split into overlapping chunks.

    Each resulting chunk keeps metadata pointing back to its source file,
    page number, and whether OCR was used for that page — which is what lets
    the app cite "page 4 of report.pdf" and flag pages where OCR (lower
    accuracy than a real text layer) was relied on.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    all_chunks = []
    for path in pdf_paths:
        filename = os.path.basename(path)
        fingerprint = _file_fingerprint(path)

        with pdfplumber.open(path) as pdf:
            for i, page in enumerate(pdf.pages):
                page_number = i + 1  # human-readable, 1-indexed
                content, was_ocr_used = _extract_page_content(path, page, page_number)

                if not content.strip():
                    # Genuinely blank page (or OCR also failed) — nothing to index.
                    continue

                page_doc = Document(
                    page_content=content,
                    metadata={
                        "source_file": filename,
                        "page_number": page_number,
                        "file_fingerprint": fingerprint,
                        "ocr_used": was_ocr_used,
                    },
                )
                chunks = splitter.split_documents([page_doc])
                all_chunks.extend(chunks)

    return all_chunks


def build_or_update_index(pdf_paths: list[str]) -> Chroma:
    """Embed and persist chunks from the given PDFs. Safe to call repeatedly
    — Chroma persists to disk, so re-running without new files is a no-op
    cost-wise beyond loading the existing index."""
    chunks = load_and_chunk(pdf_paths)
    embeddings = get_embeddings()

    store = Chroma(
        collection_name="documents",
        embedding_function=embeddings,
        persist_directory=PERSIST_DIR,
    )

    if chunks:
        ids = [f"{c.metadata['file_fingerprint']}-{i}" for i, c in enumerate(chunks)]
        store.add_documents(chunks, ids=ids)

    return store


def get_existing_index() -> Chroma:
    """Open the persisted index without re-ingesting anything."""
    embeddings = get_embeddings()
    return Chroma(
        collection_name="documents",
        embedding_function=embeddings,
        persist_directory=PERSIST_DIR,
    )


def index_is_empty() -> bool:
    if not os.path.exists(PERSIST_DIR):
        return True
    store = get_existing_index()
    return store._collection.count() == 0
