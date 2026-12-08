"""Stable text formatting for inference trace events."""
from __future__ import annotations


def format_trace(events: list[dict]) -> str:
    return "\n".join(
        f"{index:04d} {event.get('event', 'event')}: "
        + ", ".join(f"{key}={value}" for key, value in sorted(event.items()) if key != "event")
        for index, event in enumerate(events, start=1)
    )
