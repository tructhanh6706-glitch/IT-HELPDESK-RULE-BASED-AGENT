"""Domain-specific errors raised while building logic model values."""


class LogicModelError(ValueError):
    """Invalid term, predicate, rule, or knowledge-base model value."""


class InvalidTermError(LogicModelError):
    """A variable or constant does not satisfy the model contract."""
