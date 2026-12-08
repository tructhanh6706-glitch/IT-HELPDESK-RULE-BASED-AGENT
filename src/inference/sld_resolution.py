"""Public SLD-resolution entry points backed by the backward solver."""
from __future__ import annotations

from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from inference.backward_chaining import BackwardChainingSolver


def resolve(query: Predicate, knowledge_base: KnowledgeBase, query_id: str = "Q-1",
            max_depth: int = 80, max_steps: int = 20000,
            max_time_ms: float = 5000) -> dict:
    """Resolve one goal and return the standard query-result payload."""
    return BackwardChainingSolver(knowledge_base, max_depth, max_steps,
                                  max_time_ms).solve(query, query_id)
