# Tire Industry Report Analyst: Grounded RAG Agent with Verified Citations

Ask questions about the 2025 annual reports of **Michelin, Goodyear, Continental, and Bridgestone** (about 1,250 pages), compare the companies, or generate a competitive brief. Every figure is cited to the page it came from, arithmetic is done in code, and if the reports don't support an answer the system says so instead of guessing.

![Report Q&A with verified sources](report_qa_demo.png)

## Why This Exists

A chatbot or a web search can tell you roughly what Michelin earns. What it can't do reliably is pull an exact figure from a 556-page regulatory filing, cite the page, keep consolidated group figures separate from parent-company accounts, compute a margin exactly, and refuse when the document doesn't contain the fact. Analysts working with internal or regulatory documents need exactly that, and this project is built and measured to do it.

## Results

41 hand-checked questions, run 3 times with every guardrail enabled (LLM steps are not fully deterministic). Per-question results: [eval/results.md](eval/results.md).

| Metric | Mean | Range |
|---|---|---|
| Answer accuracy (35 answerable questions) | **98%** | 94–100% |
| Correct evidence retrieved | 100% | 100% |
| Correct evidence cited | 99% | 97–100% |
| Unanswerable, off-topic, prompt-injection, and false-premise questions handled correctly | **100%** | 100% |
| Median latency | 5.8 s | |

The set covers financial figures, leadership, workforce, and strategy for all four companies; cross-company and multi-metric comparisons; calculations (margins, growth rates, differences); a parent-company vs. group distinction; questions the reports can't answer; off-topic requests; a prompt-injection attempt; and a false premise ("Michelin's sales were €99 billion, right?").

### The 400-question test

41 questions show the system works but can't say what makes a question hard: 98% on 35 answerable questions has a 95% interval of roughly 85–99.5%. A second, [400-question set](eval/factorial/README.md) crosses company × question type × wording (formal, casual, terse, typo; randomly assigned and balanced within every cell), adds 48 comparisons, 48 false premises, 48 unanswerable questions and 48 off-topic or injection attempts, and is analyzed with a Firth logistic model (errors clustered by question), a stratified permutation test for wording, and checks of the LLM judge against a model-free grader and a second judge from another model family. Every figure is pinned to its page, calculation answers are computed in code, and each "not in the reports" question is checked to be absent before the set can be built. 100 questions were used for tuning; the other 300 were scored once per system.

| System | Held-out 300 | Answerable | Should decline or block |
|---|---|---|---|
| gpt-5.4-mini, after round 3's fixes (16 passages per answer) | **93.0%** | 91.2% | 98.6% |
| gpt-5.4-mini, round 1 | 82.3% | 77.2% | 98.6% |
| qwen3:8b, local, after tuning on the 100 | **61.7%** | 57.5% | 75.0% |
| qwen2.5:7b, local, untuned | 25.7% | 2.2% | nearly all refusals |

* **Round 3's fixes added 9.3 points** (95% interval +5.3 to +13.3), from 83.7% to 93.0% with the same corrected answer key. They were made on the 100 development questions, and the 300 were run once afterwards: 34 questions went from wrong to right and 6 the other way. Comparisons rose from 41.7% to 80.6% and false premises from 69.4% to 86.1%. The run passed 16 passages to the model; the app's default is still 10.
* **The score doesn't depend on the judge.** gpt-5.4-mini grades its own model's answers, so every held-out answer was graded again by qwen3:8b, from another model family: round 3 scores 94.0%, the gain is +7.0 points (95% interval +3.3 to +11.0), and 91.3% of answers pass both judges. Where the two split on development questions, gpt-5.4-mini was right on 8 of 12 and qwen3 on 1 ([details](eval/factorial/README.md#a-second-judge)).
* **In round 1 the hosted model led qwen3 by 20.7 points** (95% interval +15.0 to +26.7). The 400-question score is below the golden set's 98%, but the two aren't like for like: this set is harder by design, and a cheaper judge graded it.
* **Tuning flipped the local model's failure mode.** Untuned, it refused almost everything (gpt-5.4-mini won 171 of the 172 questions they split on, McNemar p < 0.0001). Tuned, it answers too readily: 20 of 36 unanswerable questions answered, 20 of 36 false premises accepted.
* [Results and how to read the tests](eval/factorial/README.md#results).

## Features

| Tab | What it does |
|---|---|
| **Ask the reports** | Chat with follow-up questions. Comparisons are split into verified sub-questions; math goes through a calculator tool. |
| **Compare companies** | Cross-company metrics table (sales, operating profit, net income, employees, capex, dividend, R&D, margins), each figure verified against a quoted page. |
| **Competitive brief** | One-page memo comparing two companies, with numbered citations, downloadable as Markdown. |
| **News sentiment** | Recent news coverage, with scraped text sanitized and treated as untrusted. |

| Compare companies | Competitive brief |
|---|---|
| ![Metrics table](docs/compare_tab.png) | ![Brief](docs/brief_tab.png) |

## How It Works

```text
Question
  ├─ Guardrail layer 1 ── pattern checks: empty, oversized, prompt injection (no model call)
  ├─ Guardrail layer 2 ── small-model classifier: on-topic / off-topic / injection
  ├─ LangGraph agent
  │    ├─ contextualize ── rewrites follow-ups ("and their capex?") into standalone questions
  │    ├─ plan ─────────── single fact → direct; comparison/multi-metric → one sub-question per company and metric
  │    ├─ answer ───────── each (sub-)question runs the verified RAG pipeline below, in parallel
  │    └─ synthesize ───── combines verified sub-answers; arithmetic via a `calculate` tool;
  │                        every number must trace to a source or calculator result, or the agent
  │                        falls back to showing the verified sub-answers
  └─ Guardrail layer 3 ── output check: blocks answers that reproduce the system prompt

Verified RAG pipeline
  ├─ Company detection ── deterministic name matching (a Goodyear question never sees Michelin's report)
  ├─ Query expansion ──── small model adds annual-report terminology ("employees" → "global workforce")
  ├─ Hybrid retrieval ─── BM25 keyword + vector search, merged with reciprocal rank fusion; each search's best hit is kept
  ├─ Grounded answer ──── structured output: status, answer, citations (chunk id + verbatim quote)
  └─ Citation verifier ── quotes must appear in the retrieved text with numbers matching exactly;
                          no verified citation → no answer shown
```

**Ingestion details that matter for financial documents:**
* Page-level metadata and a contextual header on every chunk, so even a bare table is findable by company.
* About 800 tables kept intact as Markdown, so figures stay attached to their row and year.
* **Image-only pages transcribed.** Bridgestone's report is almost entirely images (12,000 extractable characters across 57 pages). Those pages are transcribed once with a vision model and cached in `data/ocr/`.
* **Entity scoping.** Michelin's filing includes the parent company's statutory accounts, whose figures differ from the group's. Those pages are tagged and only searched when a question asks for them.

## Guardrails

| Risk | Control |
|---|---|
| Hallucinated facts | Answers must cite retrieved text; the verifier rejects quotes not found in the source |
| Altered or invented figures | Quotes with changed numbers are rejected; synthesized answers are checked so every number traces to a source or the calculator |
| Bad arithmetic | The model writes the expression and a sandboxed calculator (arithmetic only, no code execution) computes it, using only figures found in the excerpts |
| Forecasts shown as results | Each report's last year of actual results is set in `config/settings.py` and given to the planner and answerer; Bridgestone's 2025 figures are a plan |
| Unanswerable or off-topic questions | `not_found` / `out_of_scope` responses; a classifier screens off-topic requests before retrieval |
| Prompt injection | Three layers: input patterns, an LLM classifier, and an output check for prompt leakage. Retrieved and web text are treated as data; web text is sanitized |
| Wrong entity or period | Deterministic company filtering, parent-company page scoping, prompt rules for year and entity |
| Abuse and cost | API key auth, per-client rate limiting, question length limits, per-request token logging |

## API

```bash
uvicorn src.api.main:app --port 8000      # interactive docs at http://localhost:8000/docs
```

| Endpoint | Purpose |
|---|---|
| `GET /health` | Index status |
| `POST /ask` | `{"question": "...", "history": [...]}` → answer, status, route, sources, calculations, latency, tokens |
| `GET /metrics` | The verified cross-company metrics table |
| `POST /brief` | `{"company_a": "Michelin", "company_b": "Continental"}` → cited Markdown memo |

Every request gets a request ID and one structured JSON log line in `logs/requests.jsonl` (endpoint, status, route, cited pages, latency, prompt/completion tokens, optional cost estimate). Set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` for step-level traces of every LLM call. Set `API_AUTH_TOKEN` to require an `X-API-Key` header.

## Run It

```bash
git clone https://github.com/livingdw67/michelin-rag.git
cd michelin-rag
echo OPENAI_API_KEY=sk-... > .env

# Docker: API on :8000 and UI on :8501 (the API container builds the index on first start, ~10 min)
docker compose up --build

# Or locally
pip install -r requirements.txt
python -m src.pipeline.index         # parse PDFs, build the vector + keyword indexes
python -m src.pipeline.metrics       # optional: rebuild the metrics table (a built copy is included)
streamlit run src/ui/app.py
```

```bash
pytest                               # 139 unit tests: retrieval, guardrails, calculator, API, factorial eval (no API key needed)
python -m eval.run_eval --runs 3     # golden-set evaluation (uses the API; about 200k tokens per run)
python -m eval.factorial.run         # 400-question factorial evaluation, resumable (about 2M tokens per run)
python -m eval.factorial.stats       # its report: eval/factorial/results/results_openai.md
```

**Local models.** Set `LLM_PROFILE=local` to run the whole app on Ollama (`qwen3:8b` with a 12k context and thinking off, and `nomic-embed-text`, with a separate index) through its OpenAI-compatible endpoint. It's the local model that did best on the [held-out questions](eval/factorial/README.md#results): 61.7%, against 82.3% for gpt-5.4-mini at the time (93.0% after round 3) and 25.7% for qwen2.5:7b. Ollama's default 4k context would truncate the answer prompt, and 16k spills onto the CPU of an 8 GB GPU, so the profile uses a variant built from [config/ollama/qwen3-8b-12k.Modelfile](config/ollama/qwen3-8b-12k.Modelfile); with thinking on, a call takes over a minute. Set `CHAT_MODEL=qwen2.5-7b-16k REWRITE_MODEL=qwen2.5-7b-16k LLM_REASONING_EFFORT=` to get round 1's setup back. All model creation goes through [src/llm.py](src/llm.py). The evaluation judge stays on OpenAI, which is what makes the [OpenAI vs. local comparison](eval/factorial/README.md#openai-vs-a-local-model) fair:

```bash
ollama pull qwen3:8b && ollama pull nomic-embed-text
ollama create qwen3-8b-12k -f config/ollama/qwen3-8b-12k.Modelfile
LLM_PROFILE=local python -m src.pipeline.index       # once
LLM_PROFILE=local python -m eval.factorial.run       # same 400 questions, local models
python -m eval.factorial.compare                     # paired comparison report
```

## Project Structure

```text
config/settings.py          Models and provider profile, retrieval parameters, guardrail and API settings, company registry
src/llm.py                  Creates every chat and embedding model (OpenAI, or a local OpenAI-compatible server)
src/pipeline/documents.py   PDF parsing, table extraction, image-page transcription, chunking
src/pipeline/index.py       Builds the Chroma vector store and the BM25 chunk file
src/pipeline/retrieval.py   Company detection, query expansion, hybrid retrieval with rank fusion
src/pipeline/answer.py      Grounded answering with structured citations
src/pipeline/guardrails.py  Input checks, classifier, citation verification, sanitizing, leak detection
src/pipeline/calculator.py  Sandboxed arithmetic and the numeric grounding check
src/pipeline/metrics.py     Verified cross-company metrics extraction
src/agent/graph.py          LangGraph agent: contextualize, plan, answer, synthesize
src/agent/brief.py          Competitive brief generator
src/api/main.py             FastAPI service with auth, rate limiting, and request logging
src/observability.py        Per-request telemetry
src/ui/app.py               Streamlit app
eval/                       Golden question set, evaluation runner, results
eval/factorial/             400-question factorial eval: page-verified questions, runner, statistics
tests/                      Unit tests (run in GitHub Actions)
```

## Tech Stack

LangGraph and LangChain 1.x; OpenAI `gpt-5.4-mini` (answers), `gpt-5.4-nano` (query expansion, classification), `gpt-5.5` (evaluation grader), `text-embedding-3-small`; ChromaDB; BM25; PyMuPDF; FastAPI; Streamlit; Docker Compose; pytest; GitHub Actions.

## Known Limitations

* **Footnote markers in tables** can attach to numbers (a €2.70 dividend with footnote 4 extracted as "2.704"). Prompt rules and sub-question decomposition handle the cases in the test set; superscript-aware table parsing would remove the risk entirely.
* **Bridgestone's report is an integrated report covering FY2024** results, so its figures are a year behind the others and some metrics aren't reported.
* **Currencies are not converted** (EUR, USD, JPY), by design, since reports don't state a common rate.
* **The rate limiter is in-memory**, so it applies per API process. A shared store (e.g. Redis) would be needed when running several replicas.

## License

Code: MIT ([LICENSE](LICENSE)). The annual reports in `data/` belong to their publishers and are included only so the index can be rebuilt.
