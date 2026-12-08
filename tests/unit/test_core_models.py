from core.term import Variable, Constant
from core.predicate import Predicate
from core.rule import Rule
from core.substitution import Substitution
from core.unification import unify
from inference.backward_chaining import standardize_apart


def test_predicate_structural_equality_and_hash():
    p1 = Predicate("NoInternet", (Constant("PC01"),))
    p2 = Predicate("NoInternet", (Constant("PC01"),))
    assert p1 == p2
    assert len({p1, p2}) == 1


def test_substitution_apply_and_composition():
    first = Substitution({"?x": Variable("?y")})
    second = Substitution({"?y": Constant("PC01")})
    composed = first.compose(second)
    assert composed.apply(Variable("?x")) == Constant("PC01")
    assert composed.apply(Predicate("NoInternet", (Variable("?x"),))).args == (Constant("PC01"),)


def test_unification_variable_constant_and_mismatch():
    result = unify(Variable("?x"), Constant("PC01"))
    assert result is not None and result.apply(Variable("?x")) == Constant("PC01")
    assert unify(Constant("PC01"), Constant("PC02")) is None


def test_standardize_apart_produces_fresh_variables_without_mutating_original():
    original = Rule([Predicate("NoInternet", (Variable("?d"),))],
                    Predicate("SuspectGatewayIssue", (Variable("?d"),)), "R01")
    fresh1, _ = standardize_apart(original, 1)
    fresh2, _ = standardize_apart(original, 2)
    collision_safe, _ = standardize_apart(original, 1, {"?__p06_1_0_d"})
    assert fresh1.body[0].args[0] != fresh2.body[0].args[0]
    assert collision_safe.body[0].args[0] != Variable("?__p06_1_0_d")
    assert original.body[0].args[0] == Variable("?d")


def test_unification_of_predicates_checks_name_and_arity():
    left = Predicate("Ticket", (Variable("?ticket"), Constant("PC01")))
    right = Predicate("Ticket", (Constant("T1"), Constant("PC01")))
    result = unify(left, right)
    assert result is not None
    assert result.apply(Variable("?ticket")) == Constant("T1")
    assert unify(left, Predicate("NoInternet", (Constant("PC01"),))) is None
    assert unify(left, Predicate("Ticket", (Constant("T1"),))) is None


def test_unification_of_same_variable_succeeds():
    assert unify(Variable("?x"), Variable("?x")) is not None


# Merged regression coverage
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
