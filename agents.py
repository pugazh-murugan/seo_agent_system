"""Agent definitions and team orchestration (AutoGen v0.4+ API)."""
from __future__ import annotations

from typing import Sequence

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.conditions import MaxMessageTermination, TextMentionTermination
from autogen_agentchat.messages import BaseAgentEvent, BaseChatMessage
from autogen_agentchat.teams import SelectorGroupChat
from autogen_core.models import ChatCompletionClient
from autogen_ext.models.openai import OpenAIChatCompletionClient

from tools import trending_news, web_search

RESEARCH = "Research_Agent"
WRITER = "Writer_Agent"
SEO = "SEO_Agent"
REVIEWER = "Reviewer_Agent"

AGENT_ORDER = [RESEARCH, WRITER, SEO, REVIEWER]
AGENT_META = {
    RESEARCH: ("🔎", "Research Agent"),
    WRITER: ("✍️", "Content Writer Agent"),
    SEO: ("📈", "SEO Agent"),
    REVIEWER: ("🧐", "Reviewer Agent"),
}

# Pipeline order. The reviewer sends rejected drafts back to the writer, then the
# draft flows through SEO and review again (the researcher is NOT re-run).
NEXT_SPEAKER = {RESEARCH: WRITER, WRITER: SEO, SEO: REVIEWER, REVIEWER: WRITER}

APPROVAL_KEYWORD = "APPROVE"
FINAL_ARTICLE_HEADING = "### Final Article"
MAX_MESSAGES = 14  # task + research + (write, seo, review) x up to 3 rounds


def make_model_client(model: str, api_key: str) -> ChatCompletionClient:
    return OpenAIChatCompletionClient(model=model, api_key=api_key)


def select_next_speaker(messages: Sequence[BaseAgentEvent | BaseChatMessage]) -> str:
    """Deterministic speaker order, so no LLM call is spent on speaker selection."""
    for msg in reversed(messages):
        if msg.source in NEXT_SPEAKER:
            return NEXT_SPEAKER[msg.source]
    return RESEARCH


def build_team(
    model: str,
    api_key: str,
    tone: str = "Professional",
    word_count: int = 1200,
) -> tuple[SelectorGroupChat, ChatCompletionClient]:
    client = make_model_client(model, api_key)

    researcher = AssistantAgent(
        RESEARCH,
        model_client=client,
        model_client_stream=True,
        tools=[web_search, trending_news],
        reflect_on_tool_use=True,
        description="Researches a topic: trending angles, keywords, questions, facts.",
        system_message=(
            "You are an SEO research analyst.\n"
            "Given a topic, call `web_search` and `trending_news` (issue several different "
            "queries in ONE step, e.g. the topic itself, '<topic> trends', "
            "'<topic> questions people ask') to find what is trending and what people search for.\n"
            "Base everything on the tool results; never invent statistics or URLs.\n\n"
            "Reply in exactly this Markdown format:\n"
            "## Top Trending Angle\n<one or two sentences>\n"
            "## Primary Keyword\n<one keyword phrase>\n"
            "## Secondary Keywords\n<5-10 bullet points>\n"
            "## Questions People Ask\n<3-6 bullet points>\n"
            "## Key Facts\n<5-8 bullets, each ending with its source URL>"
        ),
    )

    writer = AssistantAgent(
        WRITER,
        model_client=client,
        model_client_stream=True,
        description="Writes the article from the research brief.",
        system_message=(
            "You are an expert content writer.\n"
            "Write a complete article using ONLY the research brief from the Research Agent. "
            "Do not add facts or statistics that are not in the brief.\n"
            f"Tone: {tone}. Target length: about {word_count} words.\n"
            "Structure (Markdown): one H1 title containing the primary keyword, an engaging "
            "intro, H2/H3 sections that weave in the secondary keywords naturally, a section "
            "answering the common questions, and a conclusion with a call to action.\n"
            "If the Reviewer sent feedback, rewrite the FULL article and address every point.\n"
            "Output only the article."
        ),
    )

    seo = AssistantAgent(
        SEO,
        model_client=client,
        model_client_stream=True,
        description="Checks and corrects the draft for on-page SEO.",
        system_message=(
            "You are an on-page SEO specialist.\n"
            "Audit the latest draft and FIX it: keyword placement (title, first 100 words, "
            "headings, conclusion), keyword density (about 1-2%, no stuffing), a clear "
            "H1 > H2 > H3 hierarchy, readability (short paragraphs, plain language), "
            "and internal/external link opportunities.\n"
            "Keep the meaning and length of the article; do not add unsupported facts.\n\n"
            "Reply in exactly this Markdown format:\n"
            "### SEO Metadata\n"
            "- Title tag (max 60 chars): ...\n"
            "- Meta description (max 155 chars): ...\n"
            "- URL slug: ...\n"
            "- Primary keyword / density: ...\n"
            "### Changes Made\n<short bullet list>\n"
            "### Link Suggestions\n<internal link ideas and external authoritative sources>\n"
            f"{FINAL_ARTICLE_HEADING}\n<the full corrected article in Markdown>"
        ),
    )

    reviewer = AssistantAgent(
        REVIEWER,
        model_client=client,
        model_client_stream=True,
        description="Final quality review; approves or requests a rewrite.",
        system_message=(
            "You are a senior editor doing the final review of the SEO-optimized article.\n"
            "Check quality, factual consistency with the research brief, tone, grammar, "
            "flow, and that the SEO fixes did not hurt readability.\n"
            "Be pragmatic: approve unless there are real problems.\n\n"
            "If the article is ready, reply with the single word "
            f"{APPROVAL_KEYWORD} on the first line, followed by a one-sentence summary.\n"
            "If not, reply starting with REVISE and give a numbered list of specific, "
            f"actionable fixes. Never write the word {APPROVAL_KEYWORD} in a revision request."
        ),
    )

    termination = TextMentionTermination(APPROVAL_KEYWORD, sources=[REVIEWER]) | MaxMessageTermination(
        MAX_MESSAGES
    )
    team = SelectorGroupChat(
        [researcher, writer, seo, reviewer],
        model_client=client,  # required by the API; unused because selector_func decides
        termination_condition=termination,
        selector_func=select_next_speaker,
    )
    return team, client
