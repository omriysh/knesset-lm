# AGENTS.md

Instructions for coding agents, and a map of the codebase for humans. `CLAUDE.md` imports this file; edit only this one.

## What this is

KnessetLM makes the activity of the Israeli Knesset (parliament) searchable and readable, with every claim linked to its source. It runs at [meorav.com](https://meorav.com) ("מעורב ירושלמי") and has four surfaces over the same data:

- **Website** (`web/`): MK profiles, shared subjects, a protocol reader, setup for using the data in your own chatbot, and an "היכרות" game.
- **REST API** (`/v1`) and **MCP server** (`/mcp`) (`src/api/`): read-only access to the research tools, for other people's agents.
- **Research agent** (`src/agent/`): a plan-and-execute agent that runs in the website with the visitor's own Google API key. Not under active development and hidden in the website.
- **Data pipeline** (`scripts/`): downloads protocols, summarizes them with Gemini and builds one SQLite file.

The UI is in Hebrew (RTL); code, comments and docs are in English.

## Commands

Run everything from the repo root.

```
python -m pip install -r requirements-dev.txt
python -m pytest tests -q -m "not network"     # tests that need knesset.db skip when it is missing
python scripts/run_web.py                      # http://localhost:5000
python scripts/build_css.py                    # after adding or changing Tailwind classes
```

- `KNESSETLM_OFFLINE=1` makes the network tests skip.
- The full suite with a real database takes minutes. While working, run the test files of the area you changed.
- **Agents: don't start a web server.** One may already be running, and on Windows a second process breaks its log rotation. Test through FastAPI's `TestClient`, or ask.

## Data

Data is **not** in the repo. `config.DATA_DIR` is `Data/` *next to* the repo folder, so clone into a folder of its own:

```
KnessetLM/
├── knesset-lm/     this repo
└── Data/           knesset.db, transcripts, summaries, caches, logs
```

- Agents: never read files under `Data/` directly, they are huge. Query `knesset.db` with small SQL queries, opened read-only.
- Never commit data, API keys, logs or visitor questions. The repo is public.

## Layout

```
src/                       import root (see "Imports")
  config.py                every constant and data path; don't add other config files
  api/                     REST /v1, MCP, API docs, rate limits, argument validation, request log
  agent/                   state-machine runner, plan-execute loop, research agent, LLM backends
  retrieval/               knesset_db_store.py (schema + SQL), ktiv.py + lemmatize.py (Hebrew query expansion)
  utils/                   knesset_db.py (Knesset APIs), tools.py (tool handlers), protocol download, HTTP cache
  profiles/                MK activity, subject queries, game logic
  subjects/                Gemini pipeline that groups MK themes into shared subjects
  summarization/           prompts, Gemini Batch plumbing, output parsing, summary files
  indexing/                protocol speaker label → mk_id
web/                       FastAPI app and routers, templates/, static/ (vanilla JS, no bundler)
machines/                  agent state machines (JSON)
scripts/                   data pipeline and server entry points
devtools/designer/         web editor for the state machines
tests/                     pytest
docs/                      how each part works
```

Read the doc of the area you are changing:

| Doc | Covers |
|---|---|
| [docs/data-pipeline.md](docs/data-pipeline.md) | From raw protocols to `knesset.db`, file formats, what costs money |
| [docs/data-sources.md](docs/data-sources.md) | The Knesset and oknesset APIs and their traps |
| [docs/search-and-tools.md](docs/search-and-tools.md) | Keyword search and the 8 research tools |
| [docs/web-and-api.md](docs/web-and-api.md) | Website, election mode, REST, MCP, limits |
| [docs/research-agent.md](docs/research-agent.md) | State machine and plan-execute loop |

## Rules

- **Never swallow exceptions silently.** Every `except` uses `as exc` and prints a message that includes `{exc}` before falling back or continuing.
- **Look for an existing implementation first.** Reuse it, and add the new use case to its tests.
- **Few comments.** Comment only what the code can't show. Prefer a long, obvious name over a short name with a comment. Remove redundant comments you come across.
- **Imports are absolute, with `src/` as the root** (`from utils import knesset_db`), never relative. Scripts start with `sys.path.insert(0, str(Path(__file__).parent.parent / "src"))`.
- **Constants go in `src/config.py`.** API keys come only from environment variables.
- **One code path for queries.** The agent, REST and MCP all call `utils.tools.dispatch` on `RESEARCH_TOOL_REGISTRY`. Don't put query logic in routes.
- **Validate at the boundary.** The site is public: check every new parameter (`src/api/validation.py`, `src/api/tool_arguments.py`) and bind SQL values.
- **Escape everything put into HTML** with `_esc` / `pfEsc`, including `data-*` values. Page events go through `data-click="action"` and the `PAGE_ACTIONS` map in `web/static/actions.js`; inline handlers are blocked by the CSP. Tests enforce both.
- **Stay neutral and sourced.** Text about politicians must come from the data, link to its source, and be marked when AI wrote it. An `opinion` is an AI summary; only a `quote` with `quote_verified = 1` may be shown as the MK's words.
- **The server must stay light.** It runs on a small VPS: no embeddings, no vector store and no server-paid LLM calls. `torch` and `transformers` must not load with the web app (`tests/test_web_imports.py`).

## Environment variables

| Variable | Used for |
|---|---|
| `GOOGLE_API_KEY` (or `GEMINI_API_KEY`) | Pipeline scripts and command-line agent runs. The website uses the visitor's key instead |
| `KNESSET_MACHINE_PATH`, `KNESSET_PORT`, `KNESSET_TOP_K_BROWSE`, `KNESSET_TRANSCRIPTIONS_DIR`, `KNESSET_SESSIONS_DIR` | Web server overrides (`web/settings.py`); `run_web.py` flags set the first three |
| `KNESSETLM_OFFLINE` | Skip network tests |
