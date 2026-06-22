"""Streamlit front-end for the job-market research agent.

Shows each agent's progress live as the graph runs, then renders the final
report. Run with: streamlit run app.py
"""

from dotenv import load_dotenv

load_dotenv()

import streamlit as st
from graph import build_graph, initial_state

st.set_page_config(page_title="Job Market Research Agent", page_icon="📊", layout="centered")

st.title("📊 Job Market Research Agent")
st.caption(
    "A multi-agent system built with LangGraph — a planner, researcher, writer, "
    "and critic agent collaborate (and revise each other's work) to produce a "
    "grounded job-market report."
)

query = st.text_input(
    "Ask a job-market question",
    placeholder="e.g. What's the demand and salary outlook for AI/ML engineers in India in 2026?",
)

run_clicked = st.button("Research", type="primary")

if run_clicked and not query.strip():
    st.warning("Enter a question first.")

if run_clicked and query.strip():
    try:
        graph = build_graph()
    except RuntimeError as e:
        st.error(str(e))
        st.stop()

    progress_container = st.container()
    progress_lines: list[str] = []
    final_state = None

    with st.status("Running agents...", expanded=True) as status_ui:
        for step in graph.stream(initial_state(query)):
            for node_name, node_update in step.items():
                label = node_update.get("status", node_name)
                progress_lines.append(f"**{node_name}** — {label}")
                status_ui.update(label=label)
                progress_container.markdown("\n\n".join(progress_lines))
                final_state = {**(final_state or {}), **node_update}
        status_ui.update(label="Done", state="complete")

    st.markdown("---")

    report = (final_state or {}).get("final_report") or (final_state or {}).get("draft")
    if report:
        st.markdown(report)
    else:
        st.error("No report was generated. Check the terminal for errors.")

    if final_state and final_state.get("research_notes"):
        with st.expander("Research plan and raw sources"):
            for note in final_state["research_notes"]:
                st.markdown(f"**{note['question']}**")
                for r in note["results"]:
                    st.markdown(f"- [{r['title'] or r['url']}]({r['url']})")
