"""Human-readable formatting for CLI query results."""
from __future__ import annotations

import json
import os
import select
import sys
import time
from contextlib import contextmanager


def format_query_result(result: dict) -> str:
    lines = [f"Status: {result.get('status', 'UNKNOWN')}"]
    for answer in result.get("answers", []):
        substitution = answer.get("substitution", {})
        rendered = ", ".join(f"{key} = {value}" for key, value in sorted(substitution.items()))
        lines.append("Answer: " + (rendered or "proved"))
    return "\n".join(lines)


@contextmanager
def _key_reader():
    """Yield a non-blocking single-key reader and restore terminal state."""
    if os.name == "nt":
        import msvcrt

        def read_key():
            if not msvcrt.kbhit():
                return None
            key = msvcrt.getwch()
            if key in {"\x00", "\xe0"} and msvcrt.kbhit():
                msvcrt.getwch()
                return None
            return key

        yield read_key
        return

    import termios
    import tty

    if not sys.stdin.isatty():
        yield None
        return
    descriptor = sys.stdin.fileno()
    previous = termios.tcgetattr(descriptor)
    try:
        tty.setraw(descriptor)

        def read_key():
            ready, _, _ = select.select([sys.stdin], [], [], 0)
            return sys.stdin.read(1) if ready else None

        yield read_key
    finally:
        termios.tcsetattr(descriptor, termios.TCSADRAIN, previous)


def _render_replay_frame(result: dict, events: list[dict], index: int, playing: bool) -> None:
    os.system("cls" if os.name == "nt" else "clear")
    print("IT HELPDESK — INFERENCE REPLAY")
    print(f"Query: {result.get('query', '(unknown)')}    Strategy: {result.get('strategy', '?')}")
    print(f"Result: {result.get('status', 'UNKNOWN')}    Step: {index + 1}/{len(events)}")
    print("─" * 72)
    print(json.dumps(events[index], ensure_ascii=False, indent=2))
    print("─" * 72)
    print("Controls: [n] next  [b] previous  [space] play/pause  [q] exit")
    print("Playback: " + ("playing" if playing else "paused"), flush=True)


def play_inference_replay(result: dict, delay_seconds: float = 0.7) -> None:
    """Interactively step through the inference trace in a terminal."""
    events = result.get("trace") or []
    if not events:
        print(f"No inference trace is available for query {result.get('query', '(unknown)')}.")
        return
    if delay_seconds <= 0:
        raise ValueError("Replay delay must be positive.")
    if not sys.stdin.isatty():
        print(f"Replay for {result.get('query', '(unknown)')}: {len(events)} events")
        for number, event in enumerate(events, 1):
            print(f"\n[{number}/{len(events)}] {json.dumps(event, ensure_ascii=False)}")
        return

    index = 0
    playing = False
    next_frame_at = 0.0
    with _key_reader() as read_key:
        _render_replay_frame(result, events, index, playing)
        while True:
            key = read_key()
            if key:
                key = key.lower()
                if key == "q":
                    break
                if key == "n":
                    index = min(index + 1, len(events) - 1)
                    playing = False
                elif key == "b":
                    index = max(index - 1, 0)
                    playing = False
                elif key == " ":
                    playing = not playing
                    next_frame_at = time.monotonic() + delay_seconds
                _render_replay_frame(result, events, index, playing)

            if playing and time.monotonic() >= next_frame_at:
                if index + 1 >= len(events):
                    playing = False
                else:
                    index += 1
                    next_frame_at = time.monotonic() + delay_seconds
                _render_replay_frame(result, events, index, playing)
            time.sleep(0.04)
