"""Application service for KB updates and common FC/BC query execution."""
from __future__ import annotations
from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from inference.inference_engine import InferenceEngine


class QueryService:
    def __init__(self, knowledge_base: KnowledgeBase, max_depth: int = 80,
                 max_steps: int = 20000, max_time_ms: float = 5000):
        self.kb = knowledge_base
        self.engine = InferenceEngine(
            knowledge_base, max_depth=max_depth, max_steps=max_steps,
            max_time_ms=max_time_ms,
        )

    def add_fact(self, fact: Predicate) -> dict:
        before_revision = self.kb.revision
        added = self.engine.add_fact(fact)
        return {
            "added": added,
            "revision_before": before_revision,
            "revision_after": self.kb.revision,
            "fact_count": len(self.kb.facts),
        }

    def execute_query(self, query: Predicate, strategy: str = "backward", query_id: str = "Q-1") -> dict:
        return self.engine.run(query, strategy=strategy, query_id=query_id)

    def execute_many(self, queries: list[dict], strategy_override: str | None = None) -> list[dict]:
        results = []
        for item in queries:
            strategy = strategy_override or item.get("strategy", "backward")
            query = item["predicate"]
            results.append(self.execute_query(query, strategy, item.get("id", "Q-1")))
        return results


def execute_query(query: Predicate, knowledge_base: KnowledgeBase,
                  strategy: str = "backward", query_id: str = "Q-1") -> dict:
    return QueryService(knowledge_base).execute_query(query, strategy, query_id)
