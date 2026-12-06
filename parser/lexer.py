"""Tokenizer for the documented P06 mini-Horn grammar."""
from __future__ import annotations
from dataclasses import dataclass
import json


@dataclass(frozen=True, slots=True)
class Token:
    kind: str
    value: str
    position: int


class ParseError(ValueError):
    def __init__(self, code: str, message: str, position: int | None = None):
        self.code = code
        self.position = position
        suffix = f" (position {position})" if position is not None else ""
        super().__init__(f"{code}: {message}{suffix}")


def tokenize(source: str) -> list[Token]:
    if not isinstance(source, str) or not source.strip():
        raise ParseError("EMPTY_EXPRESSION", "Expression must be a non-empty string.", 0)
    tokens: list[Token] = []
    i = 0
    while i < len(source):
        ch = source[i]
        if ch.isspace():
            i += 1
            continue
        if source.startswith("=>", i):
            tokens.append(Token("IMPLIES", "=>", i)); i += 2; continue
        singles = {"(": "LPAREN", ")": "RPAREN", ",": "COMMA", "&": "AND"}
        if ch in singles:
            tokens.append(Token(singles[ch], ch, i)); i += 1; continue
        if ch == '?':
            start = i
            i += 1
            if i >= len(source) or not (source[i].isalpha() or source[i] == "_"):
                raise ParseError("INVALID_TERM", "Variable must be '?' followed by an identifier.", start)
            begin = i
            i += 1
            while i < len(source) and (source[i].isalnum() or source[i] == "_"):
                i += 1
            tokens.append(Token("VARIABLE", "?" + source[begin:i], start))
            continue
        if ch == '"':
            start = i
            i += 1
            escaped = False
            while i < len(source):
                current = source[i]
                if escaped:
                    escaped = False
                elif current == "\\":
                    escaped = True
                elif current == '"':
                    i += 1
                    break
                i += 1
            else:
                raise ParseError("UNTERMINATED_STRING", "Quoted constant is not closed.", start)
            raw = source[start:i]
            try:
                value = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ParseError("INVALID_STRING", "Quoted constant must use JSON escaping.", start) from exc
            tokens.append(Token("STRING", value, start))
            continue
        if ch.isalpha() or ch == "_":
            start = i
            i += 1
            while i < len(source) and (source[i].isalnum() or source[i] == "_"):
                i += 1
            tokens.append(Token("IDENT", source[start:i], start))
            continue
        raise ParseError("UNEXPECTED_TOKEN", f"Unexpected character {ch!r}.", i)
    tokens.append(Token("EOF", "", len(source)))
    return tokens
