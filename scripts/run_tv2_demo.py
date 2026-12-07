"""Reproducible console demo for the TV2 parser, unification, and FC modules."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.predicate import Predicate
from core.term import Constant, Variable
from core.unification import unify
from inference.forward_chaining import run_forward_chaining
from parser.parser import MiniHornParser
from services.kb_loader import load_knowledge_base


def main() -> None:
    kb = load_knowledge_base(ROOT)
    parser = MiniHornParser(kb.vocabulary.as_dict())

    parsed = parser.parse_rule(
        "NoInternet(?d) & WifiAssociated(?d) & GatewayUnreachable(?d) "
        "=> SuspectGatewayIssue(?d)"
    )
    print(f"Parser: {len(parsed.body)} premises -> {parsed.head.name}")

    theta = unify(
        Predicate("Device", (Variable("?device"),)),
        Predicate("Device", (Constant("PC01"),)),
    )
    print(f"Unification: {theta.to_strings() if theta is not None else 'failure'}")

    result = run_forward_chaining(kb)
    query = parser.parse_query("Recommend(PC01, RestartRouter)")
    print(f"Forward chaining: {query} -> {'PROVED' if result.proves(query) else 'UNKNOWN'}")
    print(
        "Closure: "
        f"{len(kb.facts)} initial + {result.metrics.derived_facts} derived = "
        f"{len(result.facts)} facts; "
        f"{sum(map(len, result.provenance.values()))} proof paths"
    )


if __name__ == "__main__":
    main()
