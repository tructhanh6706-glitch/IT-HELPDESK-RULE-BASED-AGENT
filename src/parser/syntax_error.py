"""Structured Mini-Horn syntax and validation errors."""


class ParseError(ValueError):
    def __init__(self, code: str, message: str, position: int | None = None):
        self.code = code
        self.position = position
        suffix = f" (position {position})" if position is not None else ""
        super().__init__(f"{code}: {message}{suffix}")
