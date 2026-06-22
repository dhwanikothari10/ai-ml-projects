# Ask Your Database — Natural Language to SQL

Type a question in plain English ("How many candidates applied for Python Developer roles?") and get back the generated SQL, the actual query results, and a plain-English summary — backed by a real SQLite database.

## Why this is more than "send my question to an LLM"

The interesting part of this project isn't the LLM call — it's that the LLM is generating and executing arbitrary SQL based on user input, which is a genuine security problem if you don't handle it carefully. This project treats that seriously:

```mermaid
graph LR
    Q[User question] --> S[LLM generates SQL]
    S --> V{Safety guard}
    V -->|blocked keyword or multi-statement| R[Rejected]
    V -->|looks safe| D[Read-only SQLite connection]
    D --> E[LLM explains results in plain English]
```

Two independent layers stop a bad or adversarial query from ever modifying data:

1. **Keyword/shape validation** (`db_guard.py`) — rejects anything that isn't a single, unmodified `SELECT` statement (no `INSERT`, `UPDATE`, `DELETE`, `DROP`, stacked statements via `;`, etc.) before it's ever sent to the database.
2. **Read-only database connection** — even if something slipped past validation, the SQLite connection itself is opened in read-only URI mode (`file:...?mode=ro`), so the database engine physically refuses to write. This is tested directly in `tests/test_db_guard.py`.

This two-layer pattern (validate, then enforce at the data layer too) is the same general approach used in real systems that let an LLM touch a database — worth being able to explain in an interview.

## The data

A synthetic hiring-pipeline database (`schema.sql`, seeded by `seed_data.py`): companies, job postings, candidates, and applications, with realistic joins across all four tables. Auto-generated on first run — no external data source needed.

## Tech stack

Python, LangChain (for prompting), Google Gemini / Anthropic / OpenAI / Groq (your choice), SQLite, Streamlit.

## Setup

```bash
git clone <your-repo-url>
cd nl_sql_agent
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# edit .env and add an LLM key — Google Gemini is free with no credit card
# required: https://aistudio.google.com/apikey
```

## Run it

```bash
streamlit run app.py
```

The sample database is created automatically the first time you run the app (no separate setup step needed). Try questions like:

- "How many candidates applied for Python Developer roles?"
- "What's the average salary range for AI/ML Engineer postings?"
- "Which company has posted the most job openings?"
- "How many candidates were hired in the last 90 days?"
- "What are the top 5 highest paying job postings?"

## Run the tests

```bash
pytest tests/ -v
```

All 17 tests run with **no API key required** — they use a fake LLM for the language-model-dependent tests and a real temporary SQLite database for the safety-guard tests, including a test that directly attempts a write through the read-only connection to prove it's actually blocked, not just assumed to be.

## Project structure

```
app.py              # Streamlit UI
schema.sql           # Table definitions for the synthetic hiring database
seed_data.py         # Generates job_hiring.db with realistic sample data
db.py                # Schema introspection (so the LLM always sees the real schema)
db_guard.py          # The safety layer: query validation + read-only execution
nl_to_sql.py         # Question -> SQL, and results -> plain-English summary
llm.py               # LLM provider config (Google / Anthropic / OpenAI / Groq)
tests/
  test_db_guard.py     # Safety guard tests (no API key needed)
  test_nl_to_sql.py     # NL-to-SQL logic tests (fake LLM)
  test_end_to_end.py    # Full pipeline against the real seeded database
```

## Deploying

Same process as a typical Streamlit project — Hugging Face Spaces (Streamlit SDK) works well:

1. Create a Space with the Streamlit SDK
2. Upload all files except `.env`
3. Add your LLM API key (e.g. `GOOGLE_API_KEY`) as a repository secret
4. The app seeds its own database automatically on first launch

## Possible extensions

- Swap SQLite for a real Postgres/MySQL instance to demonstrate a production-style setup
- Add a query result cache so repeated questions don't re-call the LLM
- Let the user pick a database connection (e.g. a MongoDB variant) and show how the safety pattern adapts
- Add a "confidence" check: have a second LLM call sanity-check whether the generated SQL actually matches the question's intent before running it
