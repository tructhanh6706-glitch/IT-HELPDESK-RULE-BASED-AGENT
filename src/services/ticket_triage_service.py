"""Rule-based ticket triage with proof-backed recommendations."""
from __future__ import annotations

from core.knowledge_base import KnowledgeBase
from core.predicate import Predicate
from core.term import Constant, Variable
from explanation.proof_tree import format_predicate
from services.query_service import QueryService


class TicketTriageService:
    """Classify a ticket and explain every result using existing KB rules."""

    def __init__(self, knowledge_base: KnowledgeBase,
                 observation_predicates: set[str], max_depth: int = 80,
                 max_steps: int = 20000, max_time_ms: float = 5000):
        self.kb = knowledge_base
        self.observation_predicates = observation_predicates
        self.query_service = QueryService(
            knowledge_base, max_depth=max_depth, max_steps=max_steps,
            max_time_ms=max_time_ms,
        )

    def triage(self, ticket_id: str, device_id: str,
               observations: list[Predicate], strategy: str = "backward") -> dict:
        """Add ticket context and observations, then infer teams/actions/hypotheses."""
        if not ticket_id or not device_id:
            raise ValueError("INVALID_TICKET: ticket_id and device_id must be non-empty.")
        normalized_strategy = strategy.strip().lower()
        if normalized_strategy not in {"forward", "backward", "fc", "bc", "forward_chaining", "backward_chaining"}:
            raise ValueError("INVALID_STRATEGY: choose 'forward' or 'backward'.")
        accepted_observations: list[Predicate] = []
        for observation in observations:
            if observation.name not in self.observation_predicates:
                raise ValueError(
                    f"INVALID_OBSERVATION: {observation.name} is not an Observation predicate."
                )
            if not observation.is_ground:
                raise ValueError("INVALID_OBSERVATION: observations must be ground facts.")
            if not any(isinstance(term, Constant) and term.value == device_id
                       for term in observation.args):
                raise ValueError(
                    f"INVALID_OBSERVATION: {observation.name} must refer to device {device_id}."
                )
            accepted_observations.append(observation)

        ticket_fact = Predicate("Ticket", (Constant(ticket_id), Constant(device_id)))
        self.kb.add_fact(ticket_fact)
        for observation in accepted_observations:
            self.kb.add_fact(observation)

        diagnoses = [
            name for name in self.kb.vocabulary.as_dict()
            if self.kb.vocabulary.arity_of(name) == 1
            and (name.startswith("Suspect") or name.startswith("NeedMore"))
        ]
        questions = [
            ("assignments", Predicate("Flag", (Constant(ticket_id), Variable("?team")))),
            ("recommendations", Predicate("Recommend", (Constant(device_id), Variable("?action")))),
        ]
        results: dict[str, list[dict]] = {}
        all_query_results: list[dict] = []
        for result_key, query in questions:
            result = self.query_service.execute_query(query, normalized_strategy, f"TRIAGE-{result_key.upper()}")
            all_query_results.append(result)
            results[result_key] = [
                {
                    "value": answer["substitution"].get(
                        "?team" if result_key == "assignments" else "?action"
                    ),
                    "proof_tree": answer["proof_tree"],
                    "used_facts": answer["used_facts"],
                    "used_rules": answer["used_rules"],
                }
                for answer in result.get("answers", [])
            ]

        diagnosis_results: list[dict] = []
        for name in diagnoses:
            query = Predicate(name, (Constant(device_id),))
            result = self.query_service.execute_query(query, normalized_strategy, f"TRIAGE-{name.upper()}")
            all_query_results.append(result)
            for answer in result.get("answers", []):
                diagnosis_results.append({
                    "predicate": name,
                    "hypothesis": name.startswith("Suspect"),
                    "proof_tree": answer["proof_tree"],
                    "used_facts": answer["used_facts"],
                    "used_rules": answer["used_rules"],
                })

        timed_out = any(item["status"] in {"TIMEOUT", "OUT_OF_MEMORY"} for item in all_query_results)
        needs_information = any(item["predicate"] == "NeedMoreGatewayData" for item in diagnosis_results)
        if timed_out:
            status = "INCOMPLETE"
        elif needs_information:
            status = "NEEDS_INFORMATION"
        elif results["assignments"] or results["recommendations"] or diagnosis_results:
            status = "TRIAGED"
        else:
            status = "UNCLASSIFIED"

        return {
            "schema_version": "1.0",
            "ticket_id": ticket_id,
            "device_id": device_id,
            "status": status,
            "observations": [format_predicate(item) for item in accepted_observations],
            "strategy": normalized_strategy,
            "diagnoses": diagnosis_results,
            "assignments": results["assignments"],
            "recommendations": results["recommendations"],
            "execution": [
                {"query_id": item["query_id"], "status": item["status"],
                 "execution": item["execution"]}
                for item in all_query_results
            ],
            "query_results": all_query_results,
        }
