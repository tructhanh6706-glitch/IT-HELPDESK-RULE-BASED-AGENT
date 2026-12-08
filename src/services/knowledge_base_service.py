"""Load vocabulary/facts/rules from the Phase-2 JSON contracts."""
from __future__ import annotations
import json
from pathlib import Path
from core.knowledge_base import KnowledgeBase
from core.vocabulary import Vocabulary
from parser.parser import MiniHornParser


def load_knowledge_base(project_root: str | Path) -> KnowledgeBase:
    root = Path(project_root)
    kb_dir = root / "data" / "knowledge_base"
    vocabulary = Vocabulary.from_json(kb_dir / "predicates.json")
    parser = MiniHornParser(vocabulary.as_dict())
    kb = KnowledgeBase(vocabulary)

    facts_payload = json.loads((kb_dir / "facts.json").read_text(encoding="utf-8"))
    for expression in facts_payload.get("facts", []):
        kb.add_fact(parser.parse_fact(expression))

    rules_payload = json.loads((kb_dir / "rules.json").read_text(encoding="utf-8"))
    for item in rules_payload.get("rules", []):
        rule = parser.parse_rule(item["expression"], item.get("id"), item.get("category"))
        kb.add_rule(rule)
    return kb


def load_input_payload(input_path: str | Path, vocabulary: Vocabulary) -> tuple[KnowledgeBase, list[dict]]:
    """Load a single input.schema.json-compatible file (facts, rules, queries)."""
    path = Path(input_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != "1.0":
        raise ValueError("INVALID_INPUT: schema_version must be '1.0'.")
    parser = MiniHornParser(vocabulary.as_dict())
    kb = KnowledgeBase(vocabulary)
    for expression in payload.get("facts", []):
        kb.add_fact(parser.parse_fact(expression))
    for item in payload.get("rules", []):
        kb.add_rule(parser.parse_rule(item["expression"], item.get("id"), item.get("category")))
    queries = []
    for item in payload.get("queries", []):
        queries.append({
            "id": item["id"],
            "predicate": parser.parse_query(item["expression"]),
            "strategy": item.get("strategy", "backward"),
        })
    return kb, queries
