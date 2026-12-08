from jsonschema import Draft202012Validator
from pathlib import Path
from parser.parser import MiniHornParser
from inference.backward_chaining import BackwardChainingSolver


def validator(project_root):
    schema = __import__("json").loads((project_root / "schemas/output.schema.json").read_text(encoding="utf-8"))
    return Draft202012Validator(schema)


def make_parser(kb):
    return MiniHornParser(kb.vocabulary.as_dict())


def test_kb_loads_full_phase2_data(kb):
    assert len(kb.facts) == 62
    assert len(kb.rules) == 20
    assert len(kb.vocabulary) >= 10


def test_backward_chaining_proves_ground_query(kb, project_root):
    parser = make_parser(kb)
    query = parser.parse_query("SuspectGatewayIssue(PC01)")
    result = BackwardChainingSolver(kb).solve(query, "TC-BC-GROUND")
    assert result["status"] == "PROVED"
    assert result["answers"][0]["substitution"] == {}
    assert "R01" in result["answers"][0]["used_rules"]
    assert not list(validator(project_root).iter_errors(result))


def test_backward_chaining_returns_two_unique_recommendations(kb, project_root):
    parser = make_parser(kb)
    query = parser.parse_query("Recommend(PC10, ?action)")
    result = BackwardChainingSolver(kb).solve(query, "TC-BC-MULTI")
    values = {item["substitution"]["?action"] for item in result["answers"]}
    assert result["status"] == "PROVED"
    assert values == {"RestartRouter", "CheckDNSSettings"}
    assert len(result["answers"]) == 2
    assert result["answers"][0]["used_rules"] == ["R01", "R02", "R03"]
    assert not list(validator(project_root).iter_errors(result))


def test_backward_chaining_returns_unknown_for_unproved_query(kb, project_root):
    parser = make_parser(kb)
    query = parser.parse_query("SuspectGatewayIssue(PC999)")
    result = BackwardChainingSolver(kb).solve(query, "TC-BC-UNKNOWN")
    assert result["status"] == "UNKNOWN"
    assert result["answers"] == []
    assert not list(validator(project_root).iter_errors(result))


def test_search_bound_returns_timeout_not_unknown(kb, project_root):
    parser = make_parser(kb)
    query = parser.parse_query("SuspectGatewayIssue(PC01)")
    result = BackwardChainingSolver(kb, max_steps=1).solve(query, "TC-BC-BOUND")
    assert result["status"] == "TIMEOUT"
    assert result["answers"] == []
    assert "error" in result
    assert not list(validator(project_root).iter_errors(result))


def test_variable_queries_return_all_grounded_unique_answers(kb, project_root):
    parser = make_parser(kb)
    solver = BackwardChainingSolver(kb)
    device_result = solver.solve(parser.parse_query("SuspectGatewayIssue(?device)"), "TC-BC-DEVICES")
    devices = {item["substitution"]["?device"] for item in device_result["answers"]}
    assert devices == {"PC01", "PC07", "PC08", "PC09", "PC10"}
    ticket_result = solver.solve(parser.parse_query("Flag(?ticket, NetworkTeam)"), "TC-BC-TICKETS")
    tickets = [item["substitution"]["?ticket"] for item in ticket_result["answers"]]
    assert len(tickets) == len(set(tickets)) == 7
    assert not list(validator(project_root).iter_errors(device_result))
    assert not list(validator(project_root).iter_errors(ticket_result))
