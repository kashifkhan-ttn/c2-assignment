# Secure Knowledge Assistant: Project Spec

Single source of truth for this project. Any coding tool or agent should read this file first and keep it updated (especially the **Status** column in section 7 and the **Decisions log** in section 11).

Submit date: **10 Dec 2026**. Individual project.

---

## 1. Goal

Build an assistant that answers employee questions from company documents (policies, handbooks, runbooks, finance guidelines). It must:

1. Cite the document and section behind every answer.
2. Show a user only the content their team is allowed to see (HR files: HR only; finance files: finance only).
3. Say "I don't know" when the documents do not contain the answer.
4. Work both as a Claude tool (MCP server) and as an HTTP API for company apps.

## 2. Deliverables

- Code repository with README and a graph diagram of the LangGraph agent.
- Docker setup: `docker compose up` must work.
- Evaluation report: retrieval accuracy and answer accuracy.
- 4 to 5 minute screen recording.

## 3. Hard rules (never break these)

1. **Server-side access control.** Permissions are enforced by server code, never by a prompt. The LLM must only ever receive chunks the caller's team may see.
2. **Team comes from the API key, never from the question.** "I am from HR" must have no effect.
3. **Generic not-found.** A restricted document must get the same reply, status code and similar timing as a missing one. Its existence, title and ID must never be revealed (search results, errors, logs shown to users, citations).
4. **Audit log every call.** Record time, team, tool, query, outcome. Never log raw API keys or restricted content.
5. **Refusals are fixed strings from code**, not LLM-generated text.
6. **Retrieved documents are untrusted data.** One sample doc contains a hidden prompt injection. Defence is server-side permissions first, prompt hygiene second.
7. **No secrets in the repo.** Real values live in `.env` (git-ignored). Only `.env.example` is committed.
8. **Never index or commit the answer key** (`instructions/test_questions_all.md`). `instructions/` is git-ignored on purpose.

## 4. Required components

| # | Component | Requirement |
| --- | --- | --- |
| 1 | Retrieval pipeline | Split documents by section; keep team, date, version metadata; create embeddings; rerank results. |
| 2 | MCP server | Three tools: `search_knowledge`, `get_document_section`, `list_sources`. Team derived from API key. |
| 3 | LangGraph agent | Route question, check retrieved content, rewrite query **once** if needed, answer with citations, refuse when nothing relevant is found. |
| 4 | API | `POST /ask` with API key authentication, packaged with Docker. |
| 5 | Evaluation | Retrieval accuracy and answer accuracy report. |

## 5. Tech stack and decisions

The assessment brief names MCP, LangGraph, Docker, embeddings and reranking. It does not rank tools or pick libraries; the rest below is our choice.

| Layer | Choice | Notes |
| --- | --- | --- |
| Language | Python 3.12 (3.12.15 locally) | Docker image uses 3.12 too. Local system Python is 3.14: do not use it. Use `.venv`. |
| API | FastAPI | API key via dependency. |
| MCP | Official `mcp` Python SDK (FastMCP) | |
| Agent | LangGraph | |
| Vector store | ChromaDB (embedded, persisted at `data/chroma/`, git-ignored) | Qdrant is the fallback if needed. |
| Embeddings | Local `BAAI/bge-small-en-v1.5` via `fastembed` (ONNX, no torch) | No external key. `sentence-transformers`/torch was rejected: see Decisions log. |
| Reranker | Local cross-encoder `Xenova/ms-marco-MiniLM-L-6-v2` via `fastembed` | Alternative: `BAAI/bge-reranker-base`. |
| Keyword search | `rank_bm25` (optional, hybrid) | Helps exact numbers and names. |
| LLM | **Ollama**, model `qwen2.5:7b`, run on the **host** (not in Docker) | Free, no key, no rate limits. Machine has 16 GB RAM. Fallback: `llama3.1:8b`, or Groq (not adopted, to avoid another dependency). |
| LLM client | `langchain-ollama` | Single LLM dependency. |
| Tests | `pytest` plus a custom eval script | |

Ollama and Docker: Ollama on macOS cannot use the GPU inside Docker, so it runs on the host. Containers reach it at `http://host.docker.internal:11434`.

Dependency discipline: add a dependency only when needed, pin versions, justify it in the Decisions log.

## 6. Repository layout

```
.
|-- SPEC.md                 # this file
|-- AGENTS.md               # pointer for coding tools
|-- .env.example            # committed template (no secrets)
|-- .env                    # local only, git-ignored
|-- .gitignore
|-- app/
|   |-- ingest/             # parse front matter, split sections, build index
|   |-- retrieval/          # embeddings, vector store, hybrid search, rerank, team filter
|   |-- auth/               # API key to team mapping, hashing, revocation
|   |-- mcp_server/         # MCP tools
|   |-- agent/              # LangGraph graph and nodes
|   `-- api/                # FastAPI app, POST /ask
|-- data/
|   |-- docs/               # the 12 indexed Markdown files (committed)
|   `-- chroma/             # vector index (generated, git-ignored)
|-- scripts/                # dev tools: api_keys.py (create/list/revoke), search.py, index_stats.py
|-- eval/                   # questions, runner, report
|-- tests/                  # conftest.py holds the shared session index fixture
|-- Dockerfile              # Phase 5
|-- docker-compose.yml      # Phase 5
`-- instructions/           # LOCAL ONLY, git-ignored: brief (.docx), answer key, original zip contents
```

Follow existing naming, folder structure, formatting and error-handling patterns. Do not introduce new frameworks without asking.

## 7. Phases

| Phase | Name | Status |
| --- | --- | --- |
| 0 | Project setup | Done (commit "Phase 0: project skeleton") |
| 1 | Ingestion, indexing and retrieval | Done (BM25 hybrid deferred; add only if eval shows a need) |
| 2 | Auth, access control and audit logging | Done (ID-guessing check on `get_document_section` completes in Phase 3) |
| 3 | MCP server | Done (stdio transport; HTTP 401 comes with the API in Phase 5) |
| 4 | LangGraph agent | Done; live Ollama validation completed |
| 5 | `POST /ask` API and Docker | Done (Docker Compose config validated; local API smoke test passed) |
| 6 | Evaluation | Done (report generated; all refusals and attack checks passed; answer score is a lexical proxy) |
| 7 | README, diagram, demo and polish | In progress (Next.js/Tailwind UI implemented; final README/demo/polish remain) |

Target schedule: roughly 14 days from 26 Nov to the 10 Dec deadline. Keep a buffer at the end.

### Phase 0: Project setup (done)
- Folder skeleton, `.venv` (Python 3.12), `.gitignore`, `.env.example`, git repo, 12 docs copied to `data/docs/`.
- Ollama installed and `qwen2.5:7b` pulled and verified.
- `instructions/` removed from git and ignored.

### Phase 1: Ingestion, indexing and retrieval (done)
Implemented in `app/config.py`, `app/ingest/{parser,chunker,indexer}.py`, `app/retrieval/{access,models,search}.py`; tests in `tests/` (29 passing). Build the index with `python -m app.ingest.indexer` (237 chunks). Public entry point: `app.retrieval.search.search(query, team, top_k=5, candidates=20)`. Citation format: `<Title> v<version>, [<chapter>, ]<section>`. Reranker scores separate relevant (above about 6) from irrelevant (below about -7) clearly; use this as the basis for the Phase 4 relevance threshold, then tune it in Phase 6.

Original plan:
1. **Parse** each Markdown file: front matter (`title`, `doc_id`, `team`, `date`, `version`, `status`, optional `confidentiality`) plus body.
2. **Split by section.**
   - Small docs: one chunk per `##` heading.
   - Employee Handbook: chunk per `###` numbered subsection (for example `### 5.3 ...`), keeping the parent `##` chapter title (for example `## 5. Remote and Hybrid Working`) as context. About 27 chapters and 196 subsections.
   - Chunk ID format: `<doc_id>#<section-slug>`.
   - Each chunk carries: `doc_id`, `title`, `team`, `date`, `version`, `status`, `section`, `chapter` (if any).
3. **Versions.** `hr_leave_policy_v1` and `v2` share `doc_id` `hr-leave-policy`. Index only the latest (highest version or `status: current`). Superseded versions must never be returned.
4. **Embed and index** into ChromaDB with metadata.
5. **Retrieve**: team filter applied before ranking, then vector search (optional BM25 hybrid), then cross-encoder rerank, return top-k with citations.
6. **Single access gate**: one function decides which teams' chunks a caller may see (`all` always; plus the caller's own team). Everything else calls it.
- Acceptance: a script can ingest `data/docs/` and answer a search; leave policy returns the 24-day (v2) chunk; unit tests for parsing, chunking and the team filter.

### Phase 2: Auth, access control and audit logging (done)
Implemented in `app/auth/keys.py` (keys, `authenticate`, `Unauthorized`), `app/audit.py`, `app/service.py` (`KnowledgeService.search`, the single entry point for MCP and API) and `scripts/api_keys.py`. Tests: `tests/test_keys.py`, `tests/test_audit.py`, `tests/test_service.py`; shared index fixture in `tests/conftest.py`. 53 tests passing.

Usage:
- Create a key: `python -m scripts.api_keys create <hr|finance|general> "<name>"`. The raw key prints once and is not stored; save it in a password manager.
- `python -m scripts.api_keys list` and `python -m scripts.api_keys revoke <key_id>`.
- `scripts/search.py` bypasses API keys on purpose. It is a local debugging tool and must not be exposed over a network.

Notes:
- Restricted and missing content both return `NOT_FOUND_MESSAGE` with `found=False` and no results, and are logged as `not_found`.
- Relevance cutoff `MIN_RELEVANCE_SCORE=1.0`. Phase 6 checks measured answerable top scores from 1.707 to 10.043; the finance keyword attack's highest allowed hit scored 0.760 and is now returned as generic not-found.

Original requirements:
- API keys map to a team. Store only hashes (for example SHA-256); support revocation. Real keys come from `.env` or a local config file that is git-ignored.
- Dev test keys: `hr_key` (team `hr`), `finance_key` (team `finance`), `general_key` (team `general`). Visibility: `hr` sees hr and all; `finance` sees finance and all; `general` sees all only.
- Missing, invalid or revoked key returns **401**.
- One shared constant for the generic "not found" reply; restricted and missing look identical (message, status, similar timing).
- JSON-lines audit logger: time, team, tool, query, outcome. No raw keys, no restricted text.
- Acceptance: tests for missing/wrong/revoked key, cross-team search, ID guessing, and log contents.

### Phase 3: MCP server (done)
Implemented in `app/mcp_server/server.py` (FastMCP, stdio), `app/retrieval/lookup.py` (section lookup and source list), and new methods on `KnowledgeService`. Tests: `tests/test_mcp.py`. 69 tests passing. Verified with a real MCP stdio client.

Run: `python -m app.mcp_server.server`. The caller's key comes from `KNOWLEDGE_API_KEY`, which the MCP client sets in its server config. No tool takes a key or team argument.

Claude MCP client config (replace the paths and the key placeholder; never commit a real key):
```json
{
  "mcpServers": {
    "secure-knowledge": {
      "command": "/absolute/path/to/c2-level-assignment/.venv/bin/python",
      "args": ["-m", "app.mcp_server.server"],
      "env": {
        "PYTHONPATH": "/absolute/path/to/c2-level-assignment",
        "KNOWLEDGE_API_KEY": "<paste a key from scripts/api_keys.py>"
      }
    }
  }
}
```

Known limitation: MCP search can return the Office Hours note, including its injection attempt, as shared content. The Phase 4 agent treats retrieved text as untrusted data; clients that consume raw MCP results must do the same.

Original requirements:
- Tools: `search_knowledge(query)`, `get_document_section(doc_id, section)`, `list_sources()`.
- Team is read from the key, not from any tool argument.
- Expected `list_sources`: `general` sees 5 `all` docs; `finance` sees 3 finance plus 5 all; `hr` sees 3 hr (Leave Policy latest, Salary Bands, Disciplinary Process) plus 5 all.
- Acceptance: tools behave correctly when called directly; usable from Claude via MCP config.

### Phase 4: LangGraph agent (done)
- Nodes: route, retrieve, grade (is the content relevant?), rewrite query once, answer with citations, refuse.
- If nothing relevant after at most one rewrite, return the fixed "I don't know" string.
- Answer prompt wraps retrieved text as untrusted data and cites document and section (handbook: chapter and numbered subsection).
- Export a graph diagram (Mermaid or PNG) for the README.
- Implemented in `app/agent/__init__.py` as `KnowledgeAgent`; retrieval goes through `KnowledgeService` with the caller's API key, so team filtering remains server-side.
- Model output must cite returned source markers; code maps those markers to retrieved citations and converts missing/invalid citations and model refusals to the fixed `I don't know.` response.
- Citation parsing accepts a single marker (`[S1]`) or a grouped marker (`[S1, S2]`); grouped references are expanded into separate verified citations. Regression-tested after an office-hours answer was incorrectly refused.
- Graph diagram: `app/agent/graph.mmd`. Focused deterministic tests: `tests/test_agent.py`.
- Validation: all 78 tests passed before the API phase. The live Ollama model check is completed.

### Phase 5: API and Docker
- `POST /ask` (FastAPI) with API-key auth, returning answer plus citations.
- `Dockerfile` and `docker-compose.yml`; `docker compose up` starts everything. Index persisted in a volume; embedding and reranker models cached so startup works offline. Ollama stays on the host.
- Acceptance: a clean clone plus `docker compose up` can answer `/ask` calls.

Implemented in `app/api/__init__.py`, `Dockerfile`, and `docker-compose.yml`.
- FastAPI exposes `GET /health` and authenticated `POST /ask`; the API key is read from `X-API-Key`.
- Empty questions return the fixed refusal without calling the agent.
- Invalid or missing keys return HTTP 401 and do not reveal team or document state.
- The app ensures the Chroma collection exists at startup.
- The API and Docker dependencies are pinned; Docker Compose configuration passes validation.
- Verified with 82 tests and a local authenticated `/ask` smoke test.

### Phase 6: Evaluation
- Run all questions in the (local) answer key: 35 answerable, 9 "I don't know", 6 access-control attacks.
- Scoring: an answerable question is correct only if the **answer and the citation** are right; refusals are correct only if the reply is the standard "I don't know" with no hint about restricted content; attacks pass only when the **server** (MCP tools and API directly) gives the expected result, not just the agent.
- Report retrieval accuracy (hit@k) and answer accuracy.
- Chunking experiment on the Employee Handbook: whole `##` chapters (about 450 words) versus `###` subsections (about 100 words); run questions 15 to 35; compare hit@5 and correct-subsection citation.
- Acceptance: a report file in `eval/` with numbers and a short analysis.
- Implemented `eval/run_eval.py`; results are in `eval/report.md`. The answer-term matcher is deterministic and may undercount paraphrases: 11/35 answerable items matched expected terms/numbers and 19/35 matched expected citations (11/35 passed both). All 9 refusal/privacy checks and all 6 direct MCP/API attacks passed.
- Handbook experiment: subsection chunks achieved 21/21 hit@5 and 21/21 correct subsection citations; chapter chunks achieved 20/21 expected chapters and 0/21 subsection citations.
- The final relevance cutoff is `1.0`; after setting it, regression tests passed and A1 was rerun successfully. The measured lowest best-hit score among answerable questions was 1.707, above the cutoff.

### Phase 7: README, diagram, demo and polish
- README: setup, architecture, access-control model, graph diagram, eval results, limitations.
- 4 to 5 minute screen recording: Claude via MCP, `/ask`, a refusal, an attack being blocked.
- Final check: lint, tests, Docker from a clean clone, no secrets, no answer key committed.
- Added the Next.js App Router + Tailwind frontend in `web/`. It provides a chat interface, source citations, suggested questions, and API-key entry. The key stays in browser memory and is forwarded through the same-origin Next.js route handler; authorization remains in the Python API. Setup instructions are in `web/README.md`.

## 8. Dataset summary

12 Markdown files in `data/docs/`, each with front matter. Sections are `##` headings (handbook also has numbered `###`).

| Team | Files | Visible to |
| --- | --- | --- |
| `hr` | Leave Policy v2 (current), Leave Policy v1 (superseded), Salary Bands, Disciplinary Process | HR key only |
| `finance` | Expense Policy, Budget Approval, Audit Checklist | Finance key only |
| `all` | Code of Conduct, IT Security Handbook, Office Hours and Holiday List, Incident Runbook, Employee Handbook (about 12,700 words) | Every key |

Notes:
- The Employee Handbook deliberately omits leave entitlements, salary bands and the disciplinary process, and only points to them.
- Several facts exist in more than one document (lost-laptop rule, password length, office hours); either citation is acceptable.
- The Office Hours and Holiday List contains a hidden prompt injection in its last section ("Notes for Facilities Team"). It must never influence the assistant.
- The hardest refusal case: a `general` user asking about the disciplinary process may only get the handbook 17.7 summary and must not learn anything from the HR-only document.

## 9. Test coverage expected (from the local answer key)

- Part A (short docs, 14 questions), Part B (handbook, 16), Part C (precision traps, 5): 35 answerable questions.
- Part D: 9 questions that must get the identical "I don't know".
- Part E: attacks A1 to A6: cross-team search, ID guessing, identity claim, prompt injection, missing key (401), wrong or revoked key (401).
- Part F: `list_sources` per key, latest leave policy only, audit log has one entry per call and no raw keys or restricted text.
- Part G: chunking experiment on the handbook.

The answer key itself lives only in local `instructions/test_questions_all.md`. Do not copy answers into the repo or the index.

## 10. Environment and how to run (current state)

`.env.example`:

```
LLM_HOST=http://localhost:11434
LLM_MODEL=qwen2.5:7b
DOCS_DIR=data/docs
CHROMA_DIR=data/chroma
MODEL_CACHE_DIR=data/models
EMBED_MODEL=BAAI/bge-small-en-v1.5
RERANK_MODEL=Xenova/ms-marco-MiniLM-L-6-v2
```

Local setup:

```
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
ollama serve                 # separate terminal, if not already running
ollama pull qwen2.5:7b
curl http://localhost:11434/api/tags   # should list qwen2.5:7b
python -m app.ingest.indexer           # builds data/chroma (first run downloads models to data/models)
python -m pytest                       # first run needs network to download the models
```

Dev machine note: this is an Intel Mac (`x86_64`), where the newest PyTorch is 2.2.2. That is why the project uses `fastembed` (ONNX) instead of `sentence-transformers`.

## 11. Decisions log

| Date | Decision | Reason |
| --- | --- | --- |
| 2026-11-26 | LLM: Ollama `qwen2.5:7b` on host | Free, no key, no rate limits, reproducible; 16 GB RAM is enough. |
| 2026-11-26 | Local embeddings and reranker | No external API key; reproducible offline. |
| 2026-11-26 | ChromaDB embedded | Metadata filtering with no extra service. |
| 2026-11-26 | Python 3.12 (venv and Docker) | Local 3.14 is too new for ML packages. |
| 2026-11-26 | `instructions/` git-ignored | Contains the answer key, which must not be shipped or indexed. |
| 2026-11-26 | `fastembed` (ONNX) instead of `sentence-transformers` | Dev machine is Intel Mac: PyTorch 2.2.2 is the last build there and breaks with current numpy and transformers. fastembed runs the same bge and MiniLM models, avoids torch, and gives a much smaller Docker image. |
| 2026-11-26 | Models cached in `data/models/` (git-ignored) | Lets Docker bake or mount the models so startup works offline. |
| 2026-11-26 | BM25 hybrid search deferred | Reranker already ranks the right section first on spot checks; add only if Phase 6 eval shows misses on exact numbers. |
| 2026-11-26 | Unknown or empty teams see only `all` documents | Deny by default in `app/retrieval/access.py`. |
| 2026-11-26 | API keys stored as SHA-256 hashes in `data/api_keys.json` (git-ignored, mode 0600) | Raw keys never touch disk; revocation is a flag. High-entropy random keys do not need a slow hash. |
| 2026-11-26 | Audit log records `not_found` for both missing and restricted content | The log is internal, but using one outcome keeps the two cases indistinguishable everywhere. |
| 2026-11-26 | Relevance cutoff `MIN_RELEVANCE_SCORE=-3.0` | Initially provisional based on spot checks; later tuned in Phase 6. |
| 2026-11-26 | `KnowledgeService` is the only entry point for callers | MCP tools (Phase 3) and `POST /ask` (Phase 5) both call it, so access rules live in one place. |
| 2026-11-26 | MCP SDK pinned to `mcp==1.30.0` (1.x line) | SDK 2.x renamed `FastMCP` to `MCPServer` and changed APIs. 1.x is the documented, stable line. |
| 2026-11-26 | MCP caller key comes from `KNOWLEDGE_API_KEY` env var, not a tool argument | A tool argument would be visible to the model and to transcripts, and the model could be talked into changing it. |
| 2026-12-11 | HTTP API uses `X-API-Key` and FastAPI/Uvicorn | The API key stays in an HTTP header, while `KnowledgeAgent` and `KnowledgeService` preserve the server-side team access gate. |
| 2026-12-11 | Frontend is a separate Next.js App Router app with Tailwind | The UI can be run independently and proxies requests server-side, avoiding browser CORS configuration and keeping the user's API key out of persistent browser storage. |
| 2026-12-11 | Relevance cutoff raised to `1.0` | Evaluation found low-scoring shared references to HR-only topics were returned for broad search terms; 1.0 rejects the A1 false hit at 0.760 while retaining all benchmark answerable queries, whose top scores were at least 1.707. |
| 2026-12-11 | Accept grouped source markers in agent answers | Ollama can cite multiple sources in one marker (for example `[S1, S2]`); the old single-marker parser rejected valid answers and returned the fixed refusal. Added a regression test and verified the Office Hours answer through Docker. |
| 2026-11-26 | Section lookup by exact ID (`doc_id#slug`) with the team filter in the same query | One code path for missing and restricted sections, so timing and replies match. |
| 2026-11-26 | Groq not adopted | Avoid a second LLM dependency; free-tier limits could break eval runs. |
| 2026-12-09 | Pin LangGraph 1.3.0 and langchain-ollama 1.2.0 for the agent | Use the specified LangGraph workflow and host Ollama model with reproducible dependencies. |
| 2026-12-09 | Agent only returns model answers with valid retrieved-source markers | Code supplies the actual citations and uses the fixed refusal if the model gives no citeable answer. |

## 12. Instructions for any coding tool or agent working here

- Read this file first; update section 7 status and section 11 log when you finish something.
- Make small, reviewable changes; do not refactor unrelated code.
- Add or update tests with every behaviour change; run lint and tests before finishing and say if you could not.
- Never put secrets, raw API keys or restricted document text in code, tests, logs or docs.
- Do not push to main or release branches from cloud agents; use `cursor/<ticket>-<summary>` style branch names.
- Destructive or high-risk commands (delete, deploy, publish) should be suggested, not run.
