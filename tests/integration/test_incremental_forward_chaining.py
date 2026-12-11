"""Regression coverage for semi-naive incremental forward chaining."""
from pathlib import Path

from inference.forward_chaining import run_forward_chaining
from inference.inference_engine import InferenceEngine
from parser.parser import MiniHornParser
from services.knowledge_base_service import load_knowledge_base

ROOT = Path(__file__).resolve().parents[2]


def test_incremental_fc_joins_new_delta_and_reuses_updated_closure():
    # Do not mutate the session-scoped shared fixture used by other tests.
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())
    engine = InferenceEngine(kb)

    # Materialize the initial closure and retain its facts for comparison.
    initial_query = parser.parse_query("Flag(T1, NetworkTeam)")
    initial_result = engine.run(initial_query, "forward", "Q-INC-INITIAL")
    assert initial_result["status"] == "PROVED"
    initial_closure = engine._fc_cache
    assert initial_closure is not None
    initial_closure_facts = set(initial_closure.facts)
    initial_fact_count = len(initial_closure_facts)

    # Add one fact whose rules must join it with facts already in the closure.
    assert engine.add_fact(parser.parse_fact("DNSLookupFailed(PC06)")) is True

    # The new delta must be indexed with the retained closure before rule joins.
    target_query = parser.parse_query("Recommend(PC06, CheckDNSSettings)")
    incremental_result = engine.run(target_query, "forward", "Q-INC-AFTER-UPDATE")
    assert incremental_result["status"] == "PROVED"
    metrics = incremental_result["execution"]["metrics"]
    assert metrics["incremental"] is True
    assert metrics["cache_hit"] is False
    assert metrics["reused_facts"] == initial_fact_count
    assert metrics["derived_facts"] == 4

    incremental_closure = engine._fc_cache
    assert incremental_closure is not None
    assert initial_closure_facts.issubset(set(incremental_closure.facts))
    expected_new_derived_facts = {
        parser.parse_fact("SuspectDNSIssue(PC06)"),
        parser.parse_fact("RequireDNSCheck(PC06)"),
        parser.parse_fact("Recommend(PC06, CheckDNSSettings)"),
        parser.parse_fact("Flag(T6, NetworkTeam)"),
    }
    assert expected_new_derived_facts.issubset(set(incremental_closure.facts))

    # Compare incremental materialization with a fresh full closure of the KB.
    full_closure = run_forward_chaining(kb)
    assert set(incremental_closure.facts) == set(full_closure.facts)
    for fact in expected_new_derived_facts:
        assert incremental_closure.provenance_for(fact)

    # A query without another KB update must reuse the expanded closure.
    cached_result = engine.run(target_query, "forward", "Q-INC-CACHE-HIT")
    assert cached_result["status"] == "PROVED"
    cached_metrics = cached_result["execution"]["metrics"]
    assert cached_metrics["incremental"] is True
    assert cached_metrics["cache_hit"] is True
    assert cached_metrics["derived_facts"] == 0
