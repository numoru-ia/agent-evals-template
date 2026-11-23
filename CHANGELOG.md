# Changelog

## 2026-11-23

### Changed
- README: documented the Langfuse Cloud v4 cutover of 2026-11-16. Legacy ingestion via
  `/api/public/ingestion` and the dataset-run read endpoints were removed on Cloud, and
  trace-level LLM-as-a-judge evaluators stopped producing results
  (https://langfuse.com/docs/compatibility,
  https://langfuse.com/docs/evaluation/evaluation-methods/llm-as-a-judge).
- README: the regression-guard baseline is now documented as coming from the `main`
  CI artifact only. The "Langfuse stored metric" option was dropped because the
  dataset-run read endpoints it relied on are gone on Cloud.

### Not affected
- No code changes. The pipeline (Promptfoo, DeepEval, Go guard) keeps datasets,
  rubrics and thresholds in this repo and never used Langfuse evaluators or the
  OpenAI Evals product, which OpenAI retires on 2026-11-30
  (https://openai.com/index/introducing-agentkit/).
- `OPENAI_API_KEY` is only the model key for DeepEval's judge metrics, not OpenAI Evals.
