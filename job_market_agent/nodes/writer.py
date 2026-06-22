"""Writer agent.

Synthesizes the researcher's raw notes into a structured markdown report.
If the critic sent back feedback, that feedback is included so the writer
revises rather than starting over from scratch.
"""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

WRITER_PROMPT = """You are a research analyst writing a job-market report.

Original question: {query}

Research notes gathered from web search (question, then source snippets):
{notes}

{critique_section}
Write a clear, well-organized report in markdown with:
- A 2-3 sentence executive summary at the top
- Separate sections for each relevant theme (e.g. salary, demand, required skills, top companies/locations, outlook) — only include themes the research notes actually support
- A short "Sources" list at the end with the URLs you drew on

Ground every claim in the research notes above. If the notes don't cover
something, say the data wasn't available rather than inventing numbers.
"""


def _format_notes(research_notes: list[dict]) -> str:
    lines = []
    for note in research_notes:
        lines.append(f"\nQ: {note['question']}")
        if not note["results"]:
            lines.append("  (no search results found for this question)")
        for r in note["results"]:
            lines.append(f"  - {r['content']}\n    Source: {r['url']}")
    return "\n".join(lines)


def writer_node(state, llm):
    critique_section = ""
    if state.get("critique"):
        critique_section = (
            f"The previous draft was reviewed and needs these fixes:\n"
            f"{state['critique']}\n\n"
            f"Revise the draft below to address this feedback.\n"
        )

    prompt = ChatPromptTemplate.from_template(WRITER_PROMPT)
    chain = prompt | llm | StrOutputParser()
    draft = chain.invoke({
        "query": state["query"],
        "notes": _format_notes(state["research_notes"]),
        "critique_section": critique_section,
    })

    revision_count = state.get("revision_count", 0)
    label = "Draft revised" if revision_count > 0 else "Draft written"
    return {"draft": draft, "status": label}
