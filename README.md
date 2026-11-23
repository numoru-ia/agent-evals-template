# agent-evals-template

[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF.svg?logo=github-actions&logoColor=white)](.github/workflows/agent-evals.yml)
[![Promptfoo](https://img.shields.io/badge/promptfoo-0.105.0-ff6b6b.svg)](https://promptfoo.dev)
[![DeepEval](https://img.shields.io/badge/deepeval-2.3.0-6f42c1.svg)](https://github.com/confident-ai/deepeval)
[![Langfuse](https://img.shields.io/badge/Langfuse-compatible-0ea5e9.svg)](https://langfuse.com)
[![Go](https://img.shields.io/badge/go-1.23-00ADD8.svg?logo=go&logoColor=white)](https://go.dev)
[![Python](https://img.shields.io/badge/python-3.12-3776AB.svg?logo=python&logoColor=white)](https://www.python.org)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)

> **Drop-in CI/CD regression guard for LLM agents.** Promptfoo runs deterministic prompt evals, DeepEval scores RAG quality, a Go binary blocks merges when the PR score regresses past a configurable threshold - all wired together through a single GitHub Actions workflow.

Companion article (Spanish): [Evals de agentes en CI/CD](https://numoru.com/contribuciones/evals-agentes-ci-cd-promptfoo) - [English version](https://numoru.com/en/contributions/evals-agentes-ci-cd-promptfoo).

---

## Why

Shipping LLM agents without evals is how production silently degrades:

- A prompt tweak lands on Friday and on Monday 8% of refund requests get hallucinated policies.
- A RAG retriever update shifts `Faithfulness` from 0.91 to 0.73 and nobody notices for a sprint.
- "It worked on my laptop" - because a dev ran 5 cases by hand instead of 200 regression cases in CI.

This template codifies the pipeline Numoru runs in production: **every PR that touches `prompts/**` or `evals/**` re-runs the golden suite, uploads artifacts, and refuses to merge if the aggregate score drops more than the configured delta.**

It is intentionally thin - one workflow, ~20 lines of Go, ~50 lines of Python. Fork it, point `promptfoo.yml` at your agent endpoint, drop in your golden dataset, and you have guardrails the same afternoon.

---

## How it compares

### vs. rolling your own eval pipeline

| Concern | `agent-evals-template` | Hand-rolled `pytest` + shell | LangSmith UI runs | Manual QA spreadsheet |
|---|---|---|---|---|
| Blocks merge on regression | Yes (Go binary, exit 1) | Possible, reinvent | Separate service | No |
| Deterministic prompt contracts | Yes (Promptfoo asserts) | Custom code | Partial | No |
| RAG metrics (Faithfulness, Recall) | Yes (DeepEval) | Implement yourself | Yes | No |
| Production trace replay | Yes (via Langfuse datasets) | No | Vendor-locked | No |
| Cost per PR (120 + 80 cases) | ~2.40 USD | Varies | Subscription | Engineer time |
| Vendor lock-in | None - OSS only | None | High | None |
| Bootstrap time | Minutes | Days | Hours | - |

### vs. picking a single eval tool

| Capability | Promptfoo | DeepEval | Ragas | This template |
|---|---|---|---|---|
| Deterministic assertions (`contains-all`, `latency`, regex) | Yes | Partial | No | Yes (Promptfoo layer) |
| LLM-rubric scoring | Yes | Yes | Yes | Yes |
| RAG-specific metrics (Faithfulness, Contextual Recall) | Basic | Yes | Yes | Yes (DeepEval layer) |
| YAML-first golden datasets | Yes | No (Python code) | No | Yes (both formats) |
| Native CI output (JSON artifact) | Yes | Via pytest | Yes | Yes + baseline diff |
| Merge-blocking regression guard | Manual | Manual | Manual | Built-in |
| Language | Node | Python | Python | Polyglot (Node + Python + Go) |

This template's opinion: **you want all of them**. Promptfoo for hard contracts, DeepEval for the fuzzy RAG quality axis, and a tiny Go guard for the bit none of them ship - comparing the PR score to a baseline.

---

## Install and quick start

### 1. Fork and clone

```bash
gh repo fork numoru-ia/agent-evals-template --clone
cd agent-evals-template
```

### 2. Point `promptfoo.yml` at your agent

The provider block currently ships wired to a LiteLLM gateway:

```yaml
providers:
  - id: litellm
    config:
      apiBaseUrl: https://api.numoru.com/v1
      apiKey: ${LITELLM_MASTER_KEY}
      model: claude-sonnet
      temperature: 0.0
```

Swap `apiBaseUrl` and `model` for your own gateway (OpenAI, Anthropic direct, vLLM, Ollama - anything Promptfoo supports).

### 3. Drop in your golden datasets

- **Deterministic + rubric cases** -> `evals/datasets/golden-support-v3.yml`
- **RAG cases with expected contexts** -> `evals/datasets/golden-rag-v2.yml`

Two example cases (`SUP-001`, `SUP-002`, `RAG-001`, `RAG-002`) ship as a reference.

### 4. Set GitHub Actions secrets

```bash
gh secret set LITELLM_MASTER_KEY
gh secret set AGENT_URL
gh secret set OPENAI_API_KEY
# optional, for trace replay:
gh secret set LANGFUSE_URL
gh secret set LANGFUSE_KEY
```

### 5. Run locally (optional)

```bash
# Promptfoo layer
npm install -g promptfoo@0.105.0
promptfoo eval -c promptfoo.yml --output results.json

# DeepEval layer
pip install deepeval==2.3.0 pyyaml httpx
pytest evals/rag/ -v

# Regression guard
go build -o guard ./cmd/regression-guard
./guard --baseline 0.80 --pr 0.82
```

### 6. Open a PR

Anything touching `prompts/**`, `evals/**`, or the workflow file triggers the pipeline automatically.

---

## Architecture

### Pipeline, end-to-end

The workflow [`.github/workflows/agent-evals.yml`](.github/workflows/agent-evals.yml) runs three jobs - the first two in parallel, the third gated on both.

```mermaid
flowchart TD
    PR[Pull Request touches prompts or evals] --> T{GitHub Actions trigger}

    T --> P[job: promptfoo / ubuntu-latest]
    T --> D[job: deepeval / ubuntu-latest]

    P --> P_co[actions/checkout@v4]
    P_co --> P_node[setup-node@v4 node 20]
    P_node --> P_inst[npm i -g promptfoo@0.105.0]
    P_inst --> P_run[promptfoo eval -c promptfoo.yml --output results.json]
    P_run --> P_up[upload-artifact: promptfoo-results]

    D --> D_co[actions/checkout@v4]
    D_co --> D_py[setup-python@v5 python 3.12]
    D_py --> D_inst[pip install deepeval==2.3.0 pyyaml httpx]
    D_inst --> D_run[pytest evals/rag/ -v]

    P_up --> G[job: regression-guard needs promptfoo and deepeval]
    D_run --> G

    G --> G_co[actions/checkout@v4]
    G_co --> G_go[setup-go@v5 go 1.23]
    G_go --> G_build[go build -o guard ./cmd/regression-guard]
    G_build --> G_run[./guard --baseline 0.80 --pr 0.82]

    G_run --> DEC{delta within threshold}
    DEC -->|yes| OK[exit 0 - merge allowed]
    DEC -->|no| FAIL[exit 1 - merge blocked]

    style PR fill:#dbeafe,stroke:#2563eb
    style FAIL fill:#fee2e2,stroke:#dc2626
    style OK fill:#dcfce7,stroke:#16a34a
    style G fill:#fef3c7,stroke:#d97706
```

### Eval lifecycle (per case)

Each case walks through four states, from YAML on disk to a verdict on the PR.

```mermaid
stateDiagram-v2
    [*] --> Loaded: load_golden(path)
    Loaded --> Executed: call_agent(input) or promptfoo provider call

    Executed --> Scored_Deterministic: Promptfoo asserts contains-all, not-contains-any, latency
    Executed --> Scored_Rubric: llm-rubric threshold 0.75
    Executed --> Scored_RAG: DeepEval Faithfulness, AnswerRelevancy, ContextualRelevancy, ContextualRecall

    Scored_Deterministic --> Aggregated
    Scored_Rubric --> Aggregated
    Scored_RAG --> Aggregated

    Aggregated --> Compared: regression-guard baseline vs pr
    Compared --> Passed: delta within threshold
    Compared --> Blocked: delta beyond threshold

    Passed --> [*]: exit 0
    Blocked --> [*]: exit 1 (merge blocked)
```

### Regression guard sequence

How the Go binary in `cmd/regression-guard/main.go` produces the verdict GitHub surfaces as a required check.

```mermaid
sequenceDiagram
    autonumber
    participant GH as GitHub Actions
    participant PF as Promptfoo job
    participant DE as DeepEval job
    participant RG as regression-guard (Go)
    participant API as GitHub Checks API

    GH->>PF: run promptfoo eval -c promptfoo.yml
    PF-->>GH: results.json (artifact promptfoo-results)
    GH->>DE: pytest evals/rag/
    DE-->>GH: pytest exit code and stdout
    Note over GH: both jobs must succeed

    GH->>RG: go build -o guard ./cmd/regression-guard
    GH->>RG: ./guard --baseline 0.80 --pr 0.82 --threshold 0.05
    RG->>RG: delta = pr - baseline
    alt regression detected
        RG-->>GH: stderr "regresion detectada", exit 1
        GH->>API: mark check regression-guard failed
        API-->>GH: PR merge blocked
    else within threshold
        RG-->>GH: stdout "baseline pr delta", exit 0
        GH->>API: mark check passed
        API-->>GH: PR merge allowed
    end
```

---

## Configuration

### GitHub Actions secrets

| Secret | Used by | Purpose |
|---|---|---|
| `LITELLM_MASTER_KEY` | `promptfoo` job | Auth against the LiteLLM gateway declared in `promptfoo.yml` |
| `AGENT_URL` | `deepeval` job | HTTP endpoint DeepEval hits via `call_agent()` in `evals/rag/test_rag.py` |
| `OPENAI_API_KEY` | `deepeval` job | Model backing DeepEval LLM-as-judge metrics |
| `LANGFUSE_URL` | optional | Base URL for Langfuse dataset / trace replay (roadmap) |
| `LANGFUSE_KEY` | optional | Langfuse API key (roadmap) |

### Workflow triggers (`on.pull_request.paths`)

| Path | Why it matters |
|---|---|
| `prompts/**` | Any change to the system prompt re-runs the suite |
| `evals/**` | Dataset, metric, or threshold changes re-run the suite |
| `.github/workflows/agent-evals.yml` | Workflow itself is under eval control |

### Regression guard flags (`cmd/regression-guard/main.go`)

| Flag | Default | Description |
|---|---|---|
| `--baseline` | `0.80` | Rolling baseline score (fetch from the main-branch CI artifact) |
| `--pr` | `0.0` | PR aggregate score |
| `--threshold` | `0.05` | Maximum tolerated regression. If delta drops below `-threshold`, exit 1 |

### Eval thresholds shipped by default

| Layer | Metric | Threshold | Source |
|---|---|---|---|
| Promptfoo | `llm-rubric` | `0.75` | `promptfoo.yml` |
| Promptfoo | `latency` | `6000` ms | `promptfoo.yml` |
| DeepEval | `FaithfulnessMetric` | `0.85` | `evals/rag/test_rag.py` |
| DeepEval | `AnswerRelevancyMetric` | `0.80` | `evals/rag/test_rag.py` |
| DeepEval | `ContextualRelevancyMetric` | `0.75` | `evals/rag/test_rag.py` |
| DeepEval | `ContextualRecallMetric` | `0.70` | `evals/rag/test_rag.py` |
| Guard | `--threshold` (regression delta) | `0.05` | `cmd/regression-guard/main.go` |

### Pinned tool versions

| Tool | Version | Why pinned |
|---|---|---|
| Node | `20` | Promptfoo runtime |
| `promptfoo` | `0.105.0` | Assertion types change across minors |
| Python | `3.12` | DeepEval 2.x |
| `deepeval` | `2.3.0` | Metric signatures change |
| Go | `1.23` | Guard build |

---

## Integrated tools

### Promptfoo - deterministic prompt contracts

Configured in [`promptfoo.yml`](promptfoo.yml). In this template it:

- Loads the system prompt from `prompts/support_system.txt`.
- Talks to the agent through a `litellm` provider (swap for any Promptfoo provider).
- For every row in `evals/datasets/golden-support-v3.yml`, asserts:
  - `llm-rubric` scoring against the case-level rubric (weighted criteria), `threshold: 0.75`.
  - `contains-all` - required facts must appear in the output.
  - `not-contains-any` - forbidden phrases (e.g. `"no puedo ayudarte"`) must not.
  - `latency` - response under `6000` ms.
- Writes `results.json`, uploaded as the `promptfoo-results` artifact.

This is your **hard contract layer** - regex, keywords, latency SLOs, JSON-schema checks. Cheap, fast, deterministic.

### DeepEval - RAG quality metrics

Driven by [`evals/rag/test_rag.py`](evals/rag/test_rag.py). In this template it:

- Loads YAML cases from `evals/datasets/golden-rag-v2.yml` via `load_golden()`.
- Calls the live agent with `call_agent()` (POST to `${AGENT_URL}`), expecting a JSON body with `output` and `retrieved_contexts`.
- Wraps each case in an `LLMTestCase(input, actual_output, expected_output, retrieval_context)`.
- Evaluates against four metrics: `FaithfulnessMetric`, `AnswerRelevancyMetric`, `ContextualRelevancyMetric`, `ContextualRecallMetric`.
- Runs inside `pytest`, so failure surfaces as a failed job.

This is your **fuzzy RAG quality layer** - did the retrieved context actually ground the answer? Did the agent hallucinate beyond what was retrieved?

### Langfuse - production trace replay (wired, extensible)

The secrets `LANGFUSE_URL` and `LANGFUSE_KEY` exist so you can extend the DeepEval job to replay real production traces from a Langfuse dataset instead of (or alongside) the static YAML. The hook points live at the top of `evals/rag/test_rag.py` - swap `load_golden()` for a `langfuse.get_dataset(...)` call and keep the rest of the pipeline identical.

> Pair this template with [`numoru-ia/langfuse-go`](https://github.com/numoru-ia/langfuse-go) to instrument your Go agent and feed traces back into the same dataset the evals run on.

> **Langfuse v4 note (2026-11-23).** On 2026-11-16 Langfuse Cloud became v4-only. Per the [compatibility table](https://langfuse.com/docs/compatibility): legacy trace/observation ingestion via `/api/public/ingestion` (what `langfuse-go` currently sends) and the dataset-run read endpoints (`/api/public/datasets/{name}/runs`, `/api/public/dataset-run-items`) are removed on Cloud; dataset runs move to the Experiments API, and score ingestion is still supported. Trace-level LLM-as-a-judge evaluators also stopped producing results ([docs](https://langfuse.com/docs/evaluation/evaluation-methods/llm-as-a-judge)). This template does not use them: its rubrics, datasets and thresholds live in this repo. On Langfuse Cloud, ingest traces via OpenTelemetry and keep the baseline as a CI artifact.

### Regression guard - baseline diff blocker

`cmd/regression-guard/main.go` is deliberately minimal:

```go
delta := *pr - *baseline
if delta < -*threshold {
    fmt.Fprintln(os.Stderr, "regresion detectada: bloqueando merge")
    os.Exit(1)
}
```

The CI step in the workflow currently passes literal values (`--baseline 0.80 --pr 0.82`) as a placeholder. Wire it to real numbers by:

1. Computing the PR score from `results.json` and the pytest output.
2. Fetching the baseline from the most recent successful run on `main` (via `actions/download-artifact` with `workflow_run`). Reading it back from Langfuse dataset runs no longer works on Langfuse Cloud since 2026-11-16 (those read endpoints moved to the Experiments API), so the CI artifact is the recommended source.

---

## Best practices

- **Version your datasets in the filename**, not in a column. `golden-support-v3.yml` to `golden-support-v4.yml` forces a PR, forces a review.
- **Cases are code.** Keep rubrics short, weighted, and in the same repo as the prompts they score.
- **One assertion type per concern.** Do not overload `llm-rubric` with things `contains-all` can catch deterministically - it is slower and non-reproducible.
- **Pin every tool version** in the workflow. An eval pipeline that changes behavior on its own is worse than no pipeline.
- **Treat the threshold as a policy knob, not a default.** `--threshold 0.05` (5%) is a starting point - widen for exploratory features, tighten for regulated paths.
- **Upload artifacts always.** Even failing runs produce `results.json` - that is how you debug what drifted.
- **Keep the guard dumb.** It does one thing: compare two numbers. Resist the urge to add a statistics package.

---

## Roadmap

| Status | Item |
|---|---|
| Stub | Auto-compute `--pr` from `results.json` + pytest output instead of literal flags |
| Stub | Fetch `--baseline` from previous `main` run via `workflow_run` artifact |
| Planned | Langfuse dataset loader in `evals/rag/test_rag.py` (replace `load_golden()`) |
| Planned | Per-tag threshold overrides (e.g. `regulated` cases get `--threshold 0.02`) |
| Planned | PR comment bot with score delta and failing-cases table |
| Planned | Cost accounting output (tokens in / out per run) |
| Planned | Second example dataset for a tool-calling agent |

---

## Cost

Running the full suite on every PR with the example thresholds and **120 Promptfoo cases + 80 DeepEval cases** costs approximately **2.40 USD per PR** at current Anthropic Sonnet + OpenAI judge prices. Expect linear scaling with dataset size and near-quadratic scaling with rubric criteria (every criterion is an LLM call).

---

## License

Apache License 2.0 - see [LICENSE](LICENSE).

Part of the [Numoru](https://numoru.com) open-source stack. Sibling repos:

- [`langfuse-go`](https://github.com/numoru-ia/langfuse-go) - zero-dep Go client for Langfuse
- [`agent-memory-go`](https://github.com/numoru-ia/agent-memory-go) - agent memory primitives
- [`mcp-templates-es`](https://github.com/numoru-ia/mcp-templates-es) - MCP server templates
