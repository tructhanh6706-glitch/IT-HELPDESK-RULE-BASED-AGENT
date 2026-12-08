from core.term import Variable, Constant
from core.predicate import Predicate
from core.unification import unify, unify_all
from core.substitution import Substitution


def test_unify_variable_to_constant_and_normalize_mapping():
    theta = unify(Variable("?x"), Constant("PC01"))
    assert theta is not None
    assert theta.to_strings() == {"?x": "PC01"}


def test_unify_variable_variable_and_then_constant():
    theta = unify(Variable("?x"), Variable("?y"))
    assert theta is not None
    composed = theta.compose(unify(theta.apply(Variable("?y")), Constant("PC02")))
    assert composed.apply(Variable("?x")) == Constant("PC02")
    assert composed.apply(Variable("?y")) == Constant("PC02")


def test_unify_predicates_checks_name_and_arity():
    assert unify(Predicate("P", (Constant("A"),)), Predicate("Q", (Constant("A"),))) is None
    assert unify(Predicate("P", (Constant("A"),)), Predicate("P", (Constant("A"), Constant("B")))) is None


def test_unify_predicate_returns_mgu_for_multiple_variables():
    left = Predicate("Pair", (Variable("?x"), Variable("?y")))
    right = Predicate("Pair", (Constant("A"), Variable("?x")))
    theta = unify(left, right)
    assert theta is not None
    assert theta.apply(Variable("?x")) == Constant("A")
    assert theta.apply(Variable("?y")) == Constant("A")


def test_unify_all_composes_a_sequence_of_constraints():
    result = unify_all([
        (Variable("?x"), Variable("?y")),
        (Variable("?y"), Constant("PC03")),
    ])
    assert result is not None
    assert result.to_strings() == {"?x": "PC03", "?y": "PC03"}


def test_substitution_composition_is_transitive_and_idempotent():
    first = Substitution({"?x": Variable("?y")})
    second = Substitution({"?y": Constant("DNS01")})
    result = first.compose(second)
    assert result.apply(Variable("?x")) == Constant("DNS01")
    assert result.apply(Variable("?y")) == Constant("DNS01")
