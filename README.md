# AI SEO Content Team

A multi-agent SEO article generator built with [AutoGen](https://microsoft.github.io/autogen/) (v0.4+ API) and a Streamlit front end with a 3D-styled UI.

Enter a topic and four agents collaborate to produce a publish-ready article:

| Step | Agent | What it does |
|------|-------|--------------|
| 1 | 🔎 **Research Agent** | Searches the web and news (`web_search`, `trending_news`) for trending angles, keywords, questions and sourced facts. |
| 2 | ✍️ **Content Writer Agent** | Writes the article from the research brief only, in your chosen tone and length. |
| 3 | 📈 **SEO Agent** | Audits and fixes keyword placement, headings, readability and links; produces title tag, meta description and URL slug. |
| 4 | 🧐 **Reviewer Agent** | Approves (`APPROVE`) or sends numbered fixes back to the writer. |

Speaker order is deterministic (no LLM call spent on speaker selection). If the reviewer rejects a draft it goes back to the writer and through SEO and review again, up to `MAX_MESSAGES` (14) messages in total.

## Features

- Sample topics (trending, evergreen, local, tech, marketing) you can click to fill the topic box
- Live streaming of every agent's output, including tool calls
- Sidebar settings for OpenAI API key, model, tone and target word count
- Final article shown as a rendered preview and as copyable Markdown, with SEO metadata and link suggestions
- One-click Markdown download
- Free search via DuckDuckGo by default; Tavily is used automatically when a key is set
- 3D UI: rotating CSS cube hero, tilt-on-hover agent cards, a pressable 3D generate button and a raised result panel (pure CSS, honours `prefers-reduced-motion`)

## Project structure

```
app.py                 Streamlit UI and pipeline runner
agents.py              Agent definitions, team and speaker order
tools.py               web_search / trending_news tools (Tavily or DuckDuckGo)
ui3d.py                3D styling (CSS) and hero component
sample_topics.py       Sample topics shown as one-click suggestions (edit to add your own)
.streamlit/config.toml Dark theme
.env.example           Environment variable template
requirements.txt
Dockerfile             Container image (Python 3.12, Streamlit on port 8501)
docker-compose.yml     One-command run with .env passed at runtime
```

## Setup

Requires Python 3.10+.

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env     # then edit .env
```

### Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | Yes | OpenAI API key (can also be entered in the sidebar). |
| `OPENAI_MODEL` | No | Default model: `gpt-4o-mini`, `gpt-4o`, `gpt-4.1-mini` or `gpt-4.1`. |
| `TAVILY_API_KEY` | No | Better search quality than the DuckDuckGo default. |

## Run

```bash
streamlit run app.py
```

Open http://localhost:8501, enter a topic, adjust the sidebar settings and click **Generate article**.

## Run with Docker

The image does not contain your `.env`; the keys are passed in at runtime.

```bash
# Docker Compose (reads .env automatically)
docker compose up --build

# or plain Docker
docker build -t seo-agent-system .
docker run --rm -p 8501:8501 --env-file .env seo-agent-system
```

Then open http://localhost:8501.

## Customising

- **Agent prompts, order and limits:** `agents.py` (`NEXT_SPEAKER`, `MAX_MESSAGES`, system messages)
- **Models and tones:** `MODELS` and `TONES` in `app.py`
- **Sample topics:** `SAMPLE_TOPICS` in `sample_topics.py`
- **3D look:** edit the CSS in `ui3d.py`; colours live in `.streamlit/config.toml`
- **Search tools:** `tools.py`

## Notes

- Never commit `.env`; it holds your API keys.
- The researcher is told to base all facts on tool results, and the writer may only use facts from the brief, but always fact-check before publishing.
