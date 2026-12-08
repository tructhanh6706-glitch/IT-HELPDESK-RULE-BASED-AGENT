"""In-memory Knowledge Base with vocabulary, unique ground facts and Horn rules."""
from __future__ import annotations
from .predicate import Predicate
from .rule import Rule
from .term import Variable
from .vocabulary import Vocabulary


class KnowledgeBase:
    def __init__(self, vocabulary: Vocabulary):
        self.vocabulary = vocabulary
        self._facts: list[Predicate] = []
        self._fact_set: set[Predicate] = set()
        self._rules: list[Rule] = []
        self._rule_ids: set[str] = set()
        self._revision = 0

    @property
    def facts(self) -> list[Predicate]:
        return list(self._facts)

    @property
    def rules(self) -> list[Rule]:
        return list(self._rules)

    @property
    def revision(self) -> int:
        """Monotonic revision, incremented only when the KB actually changes."""
        return self._revision

    def _check_predicate(self, predicate: Predicate) -> None:
        if not self.vocabulary.contains(predicate.name):
            raise ValueError(f"UNKNOWN_PREDICATE: {predicate.name}")
        expected = self.vocabulary.arity_of(predicate.name)
        if predicate.arity != expected:
            raise ValueError(f"ARITY_MISMATCH: {predicate.name} expects {expected}, got {predicate.arity}.")

    def add_fact(self, fact: Predicate) -> bool:
        """Add a ground fact; return False for a duplicate without changing revision."""
        self._check_predicate(fact)
        if not fact.is_ground:
            raise ValueError("INVALID_FACT: facts must be ground (no variables).")
        if fact in self._fact_set:
            return False
        self._fact_set.add(fact)
        self._facts.append(fact)
        self._revision += 1
        return True

    def add_rule(self, rule: Rule) -> bool:
        for predicate in [*rule.body, rule.head]:
            self._check_predicate(predicate)
        body_variables = {
            term.name for atom in rule.body for term in atom.args if isinstance(term, Variable)
        }
        head_variables = {
            term.name for term in rule.head.args if isinstance(term, Variable)
        }
        unsafe = sorted(head_variables - body_variables)
        if unsafe:
            raise ValueError(f"UNSAFE_RULE: head variables absent from body: {', '.join(unsafe)}")
        if rule.rule_id and rule.rule_id in self._rule_ids:
            raise ValueError(f"DUPLICATE_RULE_ID: {rule.rule_id}")
        if rule.rule_id:
            self._rule_ids.add(rule.rule_id)
        self._rules.append(rule)
        self._revision += 1
        return True

    def facts_for(self, predicate_name: str) -> list[Predicate]:
        return [fact for fact in self._facts if fact.name == predicate_name]

    def rules_for_head(self, predicate_name: str) -> list[Rule]:
        return [rule for rule in self._rules if rule.head.name == predicate_name]
