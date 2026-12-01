"""Streamlit frontend for the multi-agent SEO content system."""
from __future__ import annotations

import asyncio
import json
import os
import re

import streamlit as st
from autogen_agentchat.base import TaskResult
from autogen_agentchat.messages import (
    ModelClientStreamingChunkEvent,
    TextMessage,
    ToolCallRequestEvent,
)
from dotenv import load_dotenv

from agents import (
    AGENT_META,
    AGENT_ORDER,
    APPROVAL_KEYWORD,
    FINAL_ARTICLE_HEADING,
    MAX_MESSAGES,
    NEXT_SPEAKER,
    RESEARCH,
    SEO,
    build_team,
)
from sample_topics import SAMPLE_TOPICS
from ui3d import inject_3d_styles, render_hero

load_dotenv()

st.set_page_config(page_title="AI SEO Content Team", page_icon="📝", layout="wide")

MODELS = ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini", "gpt-4.1"]
TONES = ["Professional", "Conversational", "Friendly", "Authoritative", "Playful"]


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def run_async(coro):
    """Run a coroutine on a fresh event loop (Streamlit's script thread has none)."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def set_topic(value: str) -> None:
    """Button callback: runs before the rerun, so it may set the Topic widget's state."""
    st.session_state["topic"] = value


def new_state() -> dict:
    return {n: {"history": [], "buffer": "", "tools": []} for n in AGENT_ORDER}


def render_agent(placeholder, state: dict) -> None:
    """Draw one agent's expander body: tool calls, finished rounds, live text."""
    entries = list(state["history"])
    if state["buffer"]:
        entries.append(state["buffer"] + " ▌")
    parts = []
    if state["tools"]:
        parts.append("\n".join(f"- 🔧 {t}" for t in state["tools"]))
    multi = len(entries) > 1
    for i, text in enumerate(entries, 1):
        parts.append((f"**Round {i}**\n\n" if multi else "") + text)
    placeholder.markdown("\n\n---\n\n".join(parts) if parts else "_Waiting…_")


def describe_call(call) -> str:
    try:
        args = json.loads(call.arguments)
        arg_txt = ", ".join(f"{k}={v!r}" for k, v in args.items())
    except Exception:
        arg_txt = call.arguments
    return f"`{call.name}({arg_txt})`"


def split_seo_output(text: str) -> tuple[str, str]:
    """Split the SEO agent's reply into (metadata/notes, final article)."""
    m = re.search(rf"(?im)^\s*{re.escape(FINAL_ARTICLE_HEADING)}\s*$", text)
    if not m:
        return "", text.strip()
    return text[: m.start()].strip(), text[m.end():].strip()


async def run_pipeline(topic, model, api_key, tone, word_count, states, placeholders, status):
    team, client = build_team(model, api_key, tone, word_count)
    stop_reason = ""
    try:
        async for event in team.run_stream(task=f"Topic: {topic}"):
            if isinstance(event, TaskResult):
                stop_reason = event.stop_reason or ""
                continue
            src = getattr(event, "source", None)
            if src not in states:
                continue
            s = states[src]
            if isinstance(event, ModelClientStreamingChunkEvent):
                s["buffer"] += event.content
            elif isinstance(event, ToolCallRequestEvent):
                s["tools"].extend(describe_call(c) for c in event.content)
            elif isinstance(event, TextMessage):
                s["history"].append(event.content)
                s["buffer"] = ""
                src = NEXT_SPEAKER.get(src, src)  # status shows who is up next
            else:
                continue
            render_agent(placeholders[event.source], s)
            icon, label = AGENT_META[src]
            status.update(label=f"{icon} {label} is working…")
    finally:
        await client.close()
    return stop_reason


def show_final(result: dict) -> None:
    st.divider()
    with st.container(key="final_panel"):  # styled as a raised 3D panel in ui3d.py
        if result["approved"]:
            st.success("✅ Approved by the Reviewer Agent.")
        else:
            st.warning(
                f"Reviewer did not approve within {MAX_MESSAGES} messages. "
                "Showing the latest SEO-optimized draft."
            )
        if not result["article"]:
            st.error("No article was produced.")
            return
        if result["seo_notes"]:
            with st.expander("SEO metadata, changes & link suggestions", expanded=True):
                st.markdown(result["seo_notes"])
        st.subheader("Final article")
        tab_preview, tab_md = st.tabs(["Preview", "Markdown (copy)"])
        with tab_preview:
            st.markdown(result["article"])
        with tab_md:
            st.code(result["article"], language="markdown", wrap_lines=True)  # built-in copy button
        st.download_button(
            "⬇️ Download Markdown",
            data=result["article"],
            file_name="seo_article.md",
            mime="text/markdown",
        )


# ----------------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Settings")
    api_key = st.text_input(
        "OpenAI API key",
        value=os.getenv("OPENAI_API_KEY", ""),
        type="password",
        help="Loaded from .env (OPENAI_API_KEY) if present.",
    )
    model = st.selectbox("Model", MODELS, index=MODELS.index(os.getenv("OPENAI_MODEL", MODELS[0]))
                         if os.getenv("OPENAI_MODEL", MODELS[0]) in MODELS else 0)
    tone = st.selectbox("Tone", TONES)
    word_count = st.slider("Target word count", 400, 3000, 1200, step=100)
    st.caption(
        "Search: Tavily" if os.getenv("TAVILY_API_KEY") else "Search: DuckDuckGo (no key needed)"
    )

# ----------------------------------------------------------------------------
# Main page
# ----------------------------------------------------------------------------
inject_3d_styles()
render_hero()

topic = st.text_input("Topic", placeholder="e.g. sustainable travel in Southeast Asia", key="topic")

with st.expander("💡 Sample topics (click one to use it)"):
    for g, (group, topics) in enumerate(SAMPLE_TOPICS.items()):
        st.caption(group)
        with st.container(horizontal=True):
            for i, t in enumerate(topics):
                st.button(t, key=f"sample_{g}_{i}", on_click=set_topic, args=(t,))

generate = st.button("Generate article", type="primary", key="generate")

status_box = st.container()
sections, placeholders = {}, {}
for name in AGENT_ORDER:
    icon, label = AGENT_META[name]
    with st.container(key=f"agent_{name}"):  # keyed so ui3d.py can style it as a 3D card
        sections[name] = st.expander(f"{icon} {label}", expanded=True)
        placeholders[name] = sections[name].empty()

if generate:
    if not topic.strip():
        st.warning("Please enter a topic.")
    elif not api_key.strip():
        st.error("Please provide an OpenAI API key in the sidebar or in your .env file.")
    else:
        states = new_state()
        for n in AGENT_ORDER:
            render_agent(placeholders[n], states[n])
        with status_box:
            status = st.status("Starting agents…", expanded=False)
        try:
            stop_reason = run_async(
                run_pipeline(topic.strip(), model, api_key.strip(), tone, word_count,
                             states, placeholders, status)
            )
        except Exception as exc:  # auth errors, rate limits, network, etc.
            status.update(label="Failed", state="error")
            st.error(f"Something went wrong: {exc}")
            st.session_state.pop("result", None)
        else:
            seo_drafts = states[SEO]["history"]
            notes, article = split_seo_output(seo_drafts[-1]) if seo_drafts else ("", "")
            approved = APPROVAL_KEYWORD in stop_reason
            status.update(
                label="Done" if approved else "Finished (not approved)",
                state="complete",
            )
            st.session_state["result"] = {
                "topic": topic.strip(),
                "states": states,
                "seo_notes": notes,
                "article": article,
                "approved": approved,
            }
            show_final(st.session_state["result"])
elif "result" in st.session_state:
    # Rerun (e.g. after clicking download): redraw the saved output instead of losing it.
    saved = st.session_state["result"]
    for n in AGENT_ORDER:
        render_agent(placeholders[n], saved["states"][n])
    show_final(saved)
