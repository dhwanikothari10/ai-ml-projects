# Job Market Research Agent

A multi-agent research assistant built with **LangGraph** that researches job-market questions (salaries, demand, required skills, hiring trends) and produces a grounded, cited markdown report — with a built-in revision loop so the system checks and improves its own output before showing it to you.

Ask something like: *"What's the demand and salary outlook for AI/ML engineers in India in 2026?"*

## Why this isn't just "call an LLM"

A single LLM call on a question like that will confidently make up numbers. This project instead splits the work across four cooperating agents, each with one job, and gives the system a way to catch and fix its own mistakes:

```mermaid
graph LR
    A[User question] --> P[Planner]
    P -->|sub-questions| R[Researcher]
    R -->|web search results| W[Writer]
    W -->|draft report| C[Critic]
    C -->|"needs revision"| W
    C -->|"approved"| F[Final report]
```

| Agent | Job |
|---|---|
| **Planner** | Breaks the question into 3-5 specific, searchable sub-questions (salary, demand, skills, etc.) |
| **Researcher** | Runs a real web search (Tavily) for each sub-question and collects sources |
| **Writer** | Synthesizes the research into a structured, cited markdown report |
| **Critic** | Checks the draft against the original question and the research notes; sends it back to the writer with specific feedback if it's incomplete or unsupported, up to 2 revision rounds |

The critic → writer loop is the part a simple linear chain can't do — it's what makes this a *graph* rather than a pipeline.

## Tech stack

Python, LangGraph, LangChain, Anthropic Claude or OpenAI (your choice), Tavily Search API, Streamlit.

## Setup

```bash
git clone <your-repo-url>
cd job_market_agent
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# then edit .env and add your API keys:
#   - an LLM key: Google Gemini is free with no credit card (aistudio.google.com/apikey),
#     or use Anthropic / OpenAI if you prefer — both require a payment method on file
#   - a Tavily key for web search (free tier, no card, at tavily.com)
```

By default this project is configured to run entirely free, using Gemini (`LLM_PROVIDER=google`) and Tavily's free search tier — no credit card needed anywhere.

## Run it

```bash
streamlit run app.py
```

Open the local URL Streamlit prints, type a job-market question, and watch the agents work — the UI shows each agent's status live as it plans, researches, writes, and critiques.

## Run the tests

The test suite uses fake LLM and search responses, so it runs instantly with **no API keys required** — useful for verifying the graph logic itself:

```bash
pytest tests/ -v
```

## Project structure

```
app.py                  # Streamlit UI
graph.py                # LangGraph wiring (the agent flow above)
state.py                # Shared state schema passed between agents
llm.py                  # LLM provider config (Anthropic / OpenAI)
tools.py                # Tavily search tool setup
nodes/
  planner.py            # Planner agent
  researcher.py         # Researcher agent
  writer.py              # Writer agent
  critic.py             # Critic agent
tests/
  test_graph_structure.py  # Tests with fake LLM/search — no API key needed
```

## Deploying

The easiest free option is **Hugging Face Spaces** (Streamlit SDK):

1. Create a new Space, choose the Streamlit SDK
2. Push this repo to the Space's git remote
3. Add `ANTHROPIC_API_KEY` (or `OPENAI_API_KEY`) and `TAVILY_API_KEY` as Space secrets — never commit `.env`
4. The Space will build and run `app.py` automatically

## Possible extensions

- Swap Tavily for a domain-specific data source (e.g. a jobs API) for sharper numbers
- Add a "source credibility" check as a fifth agent
- Cache research results by question to cut down repeat API costs
- Stream the writer's tokens live instead of waiting for the full draft
