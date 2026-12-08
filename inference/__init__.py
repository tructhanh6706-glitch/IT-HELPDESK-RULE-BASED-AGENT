"""Inference strategies and shared dispatch facade."""
from .backward_chaining import BackwardChainingSolver, solve
from .forward_chaining import run_forward_chaining, ForwardChainingResult
from .inference_engine import InferenceEngine

__all__ = ["BackwardChainingSolver", "solve", "run_forward_chaining", "ForwardChainingResult", "InferenceEngine"]
from .backward_chaining import BackwardChainingSolver, standardize_apart, solve
from .forward_chaining import Derivation, ForwardMetrics, ForwardResult, run_forward_chaining

__all__ = [
    "BackwardChainingSolver",
    "standardize_apart",
    "solve",
    "Derivation",
    "ForwardMetrics",
    "ForwardResult",
    "run_forward_chaining",
]
