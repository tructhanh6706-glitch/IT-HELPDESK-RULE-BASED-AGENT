# Mạnh (TV2) — Đợt 3: Lexer, Parser và Validator

## Files owned

- `parser/lexer.py`: nhận diện identifier, variable, quoted string, `(`, `)`, `,`, `&`, `=>`; bỏ qua whitespace và gắn vị trí lỗi.
- `parser/parser.py`: recursive-descent parser cho `parse_fact`, `parse_query`, `parse_rule`.
- `parser/validator.py`: kiểm tra vocabulary, arity, fact ground và safe head variables.
- `tests/test_tv2_components.py`: positive/negative parser checks and all shared scenario expressions.

## Parser result

- Fact/query: `Predicate(name, args)`.
- Rule: `Rule(body: list[Predicate], head: Predicate, rule_id, category)`.
- `Predicate.args` là tuple theo core model contract.

## Error codes

`EMPTY_EXPRESSION`, `UNEXPECTED_TOKEN`, `MISSING_DELIMITER`, `INVALID_TERM`, `INVALID_PREDICATE`, `INVALID_FACT`, `INVALID_RULE_SHAPE`, `UNSAFE_RULE`, `UNKNOWN_PREDICATE`, `ARITY_MISMATCH`, `UNTERMINATED_STRING`, `INVALID_STRING`.

## Supported / rejected

Hỗ trợ facts, positive atom queries, rule body có nhiều premise nối bằng `&`, một head qua `=>`, variable `?x`, identifier constant và string constant có escape JSON. Từ chối function symbols, OR, phủ định, query conjunction và multiple heads.

## Test command

```bash
python -m unittest discover -s tests -v
```
