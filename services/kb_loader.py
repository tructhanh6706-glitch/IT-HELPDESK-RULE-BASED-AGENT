"""Load Truc's Phase-2 vocabulary/facts/rules into the shared model."""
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
