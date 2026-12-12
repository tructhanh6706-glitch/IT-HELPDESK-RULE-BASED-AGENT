"""Persistence contract tests for reusable facts and ticket history."""
from services.app_state_store import AppStateStore


def test_reusable_facts_persist_and_ignore_duplicates(tmp_path):
    database = tmp_path / "state" / "helpdesk.sqlite3"
    first_store = AppStateStore(database)

    assert first_store.add_fact("DNSLookupFailed(PC06)") is True
    assert first_store.add_fact("DNSLookupFailed(PC06)") is False

    reopened_store = AppStateStore(database)
    assert reopened_store.list_facts() == ["DNSLookupFailed(PC06)"]


def test_ticket_result_persists_and_can_be_loaded_after_reopen(tmp_path):
    database = tmp_path / "state" / "helpdesk.sqlite3"
    result = {
        "ticket_id": "T100",
        "device_id": "PC06",
        "strategy": "backward",
        "status": "TRIAGED",
        "observations": ["DNSLookupFailed(PC06)"],
        "assignments": [{"value": "NetworkTeam"}],
        "recommendations": [{"value": "CheckDNSSettings"}],
        "query_results": [{"query": "Recommend(PC06, CheckDNSSettings)"}],
    }
    first_store = AppStateStore(database)
    run_id = first_store.save_ticket_run(result)

    reopened_store = AppStateStore(database)
    stored = reopened_store.get_ticket_run(run_id)
    assert stored is not None
    assert stored["result"] == result
    assert stored["observations"] == result["observations"]
    assert reopened_store.list_ticket_runs()[0]["run_id"] == run_id
    assert reopened_store.ticket_run_count() == 1
