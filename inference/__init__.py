"""Inference strategies and shared dispatch facade."""
from .backward_chaining import BackwardChainingSolver, solve
from .forward_chaining import run_forward_chaining, ForwardChainingResult
from .inference_engine import InferenceEngine

__all__ = ["BackwardChainingSolver", "solve", "run_forward_chaining", "ForwardChainingResult", "InferenceEngine"]
