> Read the full article on Numoru: https://numoru.com/en/contributions/evals-agentes-ci-cd-promptfoo

# agent-evals-template

Template CI/CD pipeline for LLM agents: **Promptfoo + DeepEval + Langfuse + GitHub Actions**.
Blocks merge if the PR score drops >5% from the baseline.

Companion to: [Evals de agentes en CI/CD](https://numoru.com/contribuciones/evals-agentes-ci-cd-promptfoo).

## Fork & use

1. Fork this repo template.
2. Add your golden dataset at `evals/datasets/golden-support-v3.yml`.
3. Update `promptfoo.yml` with your agent endpoint.
4. Set GitHub secrets: `LITELLM_MASTER_KEY`, `LANGFUSE_URL`, `LANGFUSE_KEY`.
5. Open a PR: the workflow runs automatically.

## Included

- `promptfoo.yml` — deterministic prompt evals
- `evals/rag/` — DeepEval RAG metrics
- `cmd/regression-guard/main.go` — baseline diff blocker
- `.github/workflows/agent-evals.yml` — CI pipeline
- Example golden datasets (customer support, RAG)

## Cost

~2.40 USD per PR with 120 + 80 cases.
