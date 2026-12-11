"""P06 CLI entry point for loading a KB, updating facts and running FC/BC."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from core.vocabulary import Vocabulary
from parser.parser import MiniHornParser
from services.knowledge_base_service import load_knowledge_base, load_input_payload
from services.query_service import QueryService
from services.ticket_triage_service import TicketTriageService
from interface.display import play_inference_replay


def build_parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(description="P06 IT Helpdesk Rule-Based Agent")
    cli.add_argument("--root", type=Path, default=ROOT,
                     help="Project root containing data/ and schemas/.")
    cli.add_argument("--input", type=Path, help="Optional combined input JSON (input.schema.json).")
    cli.add_argument("--queries-file", type=Path, default=None,
                     help="Queries JSON file; defaults to data/queries/basic_queries.json.")
    cli.add_argument("--query", help="Run one expression, for example Recommend(PC10, ?action).")
    cli.add_argument("--query-id", default="Q-CLI", help="ID for --query.")
    cli.add_argument("--triage", nargs=2, metavar=("TICKET_ID", "DEVICE_ID"),
                     help="Triage a ticket using the given ticket and device IDs.")
    cli.add_argument("--symptom", action="append", default=[], metavar="FACT",
                     help="Ground Observation fact, repeatable; e.g. NoInternet(PC01).")
    cli.add_argument("--strategy", choices=["forward", "backward"],
                     help="Override each query's strategy.")
    cli.add_argument("--add-fact", action="append", default=[],
                     help="Add a ground fact before querying; may be repeated.")
    cli.add_argument("--max-depth", type=int, default=80)
    cli.add_argument("--max-steps", type=int, default=20000)
    cli.add_argument("--max-time-ms", type=float, default=5000,
                     help="Maximum inference wall time per query, in milliseconds.")
    cli.add_argument("--output", type=Path, help="Write JSON result(s) to this path.")
    cli.add_argument("--pretty", action="store_true", help="Indent JSON output.")
    cli.add_argument("--replay", action="store_true",
                     help="Interactively replay inference trace after query execution.")
    cli.add_argument("--replay-delay", type=float, default=0.7,
                     help="Seconds between replay steps (default: 0.7).")
    return cli


def run_cli(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = args.root.resolve()
    try:
        vocab_path = root / "data" / "knowledge_base" / "predicates.json"
        vocabulary = Vocabulary.from_json(vocab_path)
        parser = MiniHornParser(vocabulary.as_dict())

        if args.input:
            kb, queries = load_input_payload(
                args.input, vocabulary, root / "schemas" / "input.schema.json"
            )
        else:
            kb = load_knowledge_base(root)
            if args.triage:
                queries = []
            else:
                queries_path = args.queries_file or (root / "data" / "queries" / "basic_queries.json")
                query_payload = json.loads(queries_path.read_text(encoding="utf-8"))
                queries = [{
                    "id": item["id"],
                    "predicate": parser.parse_query(item["expression"]),
                    "strategy": item.get("strategy", "backward"),
                } for item in query_payload.get("queries", [])]

        update_log = []
        service = QueryService(
            kb, max_depth=args.max_depth, max_steps=args.max_steps,
            max_time_ms=args.max_time_ms,
        )
        for expression in args.add_fact:
            update_log.append({"expression": expression, **service.add_fact(parser.parse_fact(expression))})

        if args.triage:
            if args.query or args.strategy or args.replay:
                raise ValueError("--triage cannot be combined with --query, --strategy or --replay.")
            ticket_id, device_id = args.triage
            predicate_payload = json.loads(vocab_path.read_text(encoding="utf-8"))
            observation_predicates = {
                item["name"] for item in predicate_payload.get("predicates", [])
                if item.get("category") == "Observation"
            }
            triage = TicketTriageService(
                kb, observation_predicates, max_depth=args.max_depth,
                max_steps=args.max_steps, max_time_ms=args.max_time_ms,
            )
            symptom_facts = [parser.parse_fact(value) for value in args.symptom]
            payload = triage.triage(ticket_id, device_id, symptom_facts)
            rendered = json.dumps(payload, ensure_ascii=False, indent=2 if args.pretty else None)
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(rendered + "\n", encoding="utf-8")
            else:
                print(rendered)
            if update_log:
                print(json.dumps({"kb_updates": update_log}, ensure_ascii=False), file=sys.stderr)
            return 0

        if args.symptom:
            raise ValueError("--symptom can only be used with --triage.")
        if args.query:
            queries = [{"id": args.query_id, "predicate": parser.parse_query(args.query),
                        "strategy": args.strategy or "backward"}]
        if not queries:
            raise ValueError("NO_QUERIES: input contains no query and --query was not supplied.")

        results = []
        for item in queries:
            strategy = args.strategy or item.get("strategy", "backward")
            results.append(service.execute_query(item["predicate"], strategy, item["id"]))
        if args.replay:
            if args.replay_delay <= 0:
                raise ValueError("--replay-delay must be positive.")
            for result in results:
                play_inference_replay(result, args.replay_delay)
        payload = results[0] if len(results) == 1 else {"results": results}
        rendered = json.dumps(payload, ensure_ascii=False, indent=2 if args.pretty else None)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered + "\n", encoding="utf-8")
        else:
            print(rendered)
        if update_log:
            print(json.dumps({"kb_updates": update_log}, ensure_ascii=False), file=sys.stderr)
        return 0
    except Exception as exc:
        print(f"P06_ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(run_cli())
