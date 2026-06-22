---
title: Doc RAG Agent
emoji: 📄
colorFrom: purple
colorTo: blue
sdk: docker
app_port: 8501
pinned: false
---

# Ask Your Documents — RAG-based PDF Q&A

Upload one or more PDFs and ask questions in plain English. Answers are
generated **strictly from the document content** — never from the model's
general knowledge — with citations back to the exact source file and page.

This is a Retrieval-Augmented Generation (RAG) system: instead of feeding an
entire document to the LLM (expensive, and prone to "needle in a haystack"
misses on long documents), it splits documents into small chunks, embeds
them, and retrieves only the most relevant chunks for each question before
asking the LLM to answer.

## Tech stack

Python, LangChain, Chroma (local vector store), sentence-transformers (local
embeddings), Google Gemini / Anthropic / OpenAI / Groq (your choice, for
answer generation only), Streamlit.

## Why these specific choices

- **Local embeddings (sentence-transformers), not an API embedding model.**
  Embeddings run once per document chunk and there can be hundreds of them —
  doing this locally means zero ongoing cost and the project works offline
  after the one-time model download. Only the final answer-generation step
  needs an API key.
- **Chroma as the vector store.** Runs embedded in-process with no separate
  server to manage, and persists to disk so you don't re-embed documents
  every time you restart the app.
- **Chunk size 1000 / overlap 150.** Small enough chunks keep retrieval
  precise (a chunk is about one paragraph's worth of content, not a whole
  page of mixed topics); the 15% overlap means a fact sitting right on a
  chunk boundary still appears whole in at least one chunk.
- **OCR fallback for scanned pages.** A naive PDF loader returns nothing for
  scanned/image-only pages and silently indexes an empty chunk. This project
  checks the extracted text length per page; if it's near-empty, it
  rasterizes that page and runs OCR (pytesseract) instead, so scanned
  documents still get indexed rather than silently dropped. Pages where OCR
  was used are flagged in the UI's retrieved-excerpts panel, since OCR text
  is lower-confidence than a real text layer.
- **Tables extracted as Markdown, not flattened into prose.** Plain text
  extraction reads a table's cells left-to-right, top-to-bottom with no
  row/column awareness — a table silently turns into a jumbled run-on
  sentence. This project uses pdfplumber's table detection and converts each
  detected table into a Markdown table, preserving row/column structure for
  both the LLM and a human checking citations.
- **Explicit refusal (NOT_IN_DOCUMENTS) instead of guessing.** If the
  retrieved chunks don't actually contain the answer, the model is required
  to say so rather than fall back on its own general knowledge — the same
  grounding discipline used in the NL-to-SQL project's CANNOT_ANSWER.
- **Citations are mandatory, not optional.** Every answer is expected to
  reference (source_file, p.page_number), and the UI also shows the raw
  retrieved excerpts so you can verify the answer yourself rather than trust
  it blindly.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# edit .env and add an LLM key for whichever provider you choose —
# Google Gemini and Groq are both free with no credit card
```

The first time you run an embedding, sentence-transformers will download the
all-MiniLM-L6-v2 model (~80MB) automatically. This requires internet access
once; after that, embeddings run fully offline.

### System packages required for OCR (scanned PDFs)

OCR fallback needs two system-level binaries in addition to the pip
packages — `pip install` alone will not be enough for OCR to actually work:

- **Tesseract OCR engine** (used by `pytesseract`)
- **Poppler** (used by `pdf2image` to rasterize PDF pages)

Install them with:

```bash
# Windows: download installers from
#   https://github.com/UB-Mannheim/tesseract-wiki (Tesseract)
#   https://github.com/oschwartz10612/poppler-windows/releases (Poppler)
# then add both their bin/ folders to your PATH.

# macOS
brew install tesseract poppler

# Debian/Ubuntu (also what Hugging Face Spaces' Docker images use)
sudo apt-get install -y tesseract-ocr poppler-utils
```

If these aren't installed, OCR will raise a clear `ImportError`/runtime
error rather than fail silently — but regular text-based PDFs (the common
case) work fully without installing either of these.

### Deploying to Hugging Face Spaces

This repo includes a `Dockerfile`, so the Space type should be set to
**Docker** (not Streamlit) when you create the Space. The Dockerfile
installs `tesseract-ocr` and `poppler-utils` itself before installing
Python dependencies, which is what lets the OCR fallback work on a deployed
Space without any extra manual setup.

(A `Dockerfile` was needed instead of the simpler `packages.txt` approach
because, as of mid-2026, Hugging Face's standard Streamlit-SDK base image
sometimes fails to locate certain apt packages — including `tesseract-ocr`
— due to a known issue with how that base image's Debian package index is
built. Using a custom Dockerfile sidesteps this. This file has no effect
when running locally — see the section above for installing these two
packages on your own machine.)

## Run

```bash
streamlit run app.py
```

Then in the browser:
1. Upload one or more PDFs.
2. Click "Process documents" (this chunks + embeds them — only needed once
   per document, unless you change the file).
3. Ask a question. Expand "Show retrieved excerpts" to see exactly which
   chunks the model was given, and how confident the retrieval was.

## Project structure

```
app.py               # Streamlit UI: upload, ingest, ask, display
llm.py               # LLM provider config (Google / Anthropic / OpenAI / Groq)
ingest.py            # PDF loading, chunking, embedding, vector store persistence
rag_chain.py         # Retrieval + grounded answer generation with citations
documents/           # Uploaded PDFs land here (gitignored)
chroma_store/        # Persisted vector index (gitignored, rebuilds from documents/)
tests/               # Unit tests for chunking and citation formatting
```

## Known limitations

- OCR (for scanned pages) uses Tesseract's default settings — works well for
  clean scans, but rotated pages, handwriting, or low-resolution scans will
  likely need extra preprocessing (deskewing, contrast adjustment) for
  reliable results.
- Table detection (pdfplumber) works well for tables with visible
  gridlines/borders; tables relying purely on whitespace alignment with no
  ruling lines are harder to detect reliably and may still get flattened
  into prose.
- Retrieval is similarity-search only (no re-ranking step), so for very
  large document sets, retrieval precision could be improved by adding a
  re-ranking model on top of the initial top-k results.
- This hasn't been run end-to-end in the environment that generated it
  (no network access available here to install packages). Syntax has been
  verified, but run pytest locally before relying on it for a demo.
