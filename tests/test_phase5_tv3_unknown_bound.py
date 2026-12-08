from pathlib import Path
from parser.parser import MiniHornParser
from inference.backward_chaining import BackwardChainingSolver
from services.kb_loader import load_knowledge_base

ROOT = Path(__file__).resolve().parents[1]


def test_absent_evidence_returns_unknown_not_false():
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    result = BackwardChainingSolver(kb).solve(parser.parse_query("DNSLookupFailed(PC999)"), "TV3-UNKNOWN")
    assert result["status"] == "UNKNOWN"
    assert result["answers"] == []
    assert "error" not in result


def test_step_bound_returns_timeout_not_unknown():
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    result = BackwardChainingSolver(kb, max_steps=1).solve(
        parser.parse_query("SuspectGatewayIssue(PC01)"), "TV3-STEP-BOUND"
    )
    assert result["status"] == "TIMEOUT"
    assert result["error"]["code"] == "SEARCH_BOUND_REACHED"
    assert result["answers"] == []


def test_depth_bound_returns_timeout_not_unknown():
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    result = BackwardChainingSolver(kb, max_depth=1).solve(
        parser.parse_query("Recommend(PC01, RestartRouter)"), "TV3-DEPTH-BOUND"
    )
    assert result["status"] == "TIMEOUT"
    assert result["error"]["code"] == "SEARCH_BOUND_REACHED"
