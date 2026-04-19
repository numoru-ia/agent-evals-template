"""DeepEval RAG metrics for production agents."""
from __future__ import annotations

import os
import yaml
import httpx
from pathlib import Path

from deepeval import evaluate
from deepeval.metrics import (
    FaithfulnessMetric,
    AnswerRelevancyMetric,
    ContextualRelevancyMetric,
    ContextualRecallMetric,
)
from deepeval.test_case import LLMTestCase


def load_golden(path: str):
    with open(path) as f:
        return yaml.safe_load(f)


def call_agent(text: str):
    r = httpx.post(
        os.getenv("AGENT_URL", "https://api.numoru.com/v1/agents/support"),
        json={"input": text},
        timeout=30,
    )
    data = r.json()
    return data.get("output", ""), data.get("retrieved_contexts", [])


def test_rag_suite():
    golden = load_golden(Path(__file__).parent.parent / "datasets" / "golden-rag-v2.yml")
    cases = []
    for case in golden:
        output, contexts = call_agent(case["input"])
        cases.append(LLMTestCase(
            input=case["input"],
            actual_output=output,
            expected_output=case.get("expected", ""),
            retrieval_context=contexts,
        ))
    metrics = [
        FaithfulnessMetric(threshold=0.85),
        AnswerRelevancyMetric(threshold=0.80),
        ContextualRelevancyMetric(threshold=0.75),
        ContextualRecallMetric(threshold=0.70),
    ]
    evaluate(cases, metrics)
