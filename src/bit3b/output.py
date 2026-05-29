from __future__ import annotations

import json
import sys
from typing import Any

from rich.console import Console
from rich.table import Table

from .schemas import ResultEnvelope


console = Console()


def print_result(result: ResultEnvelope, *, json_output: bool) -> None:
    _prefer_utf8_stdio()
    payload = result.model_dump(mode="json", exclude_none=True)
    if json_output:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    if not result.ok:
        error = result.error
        console.print(f"[red]{error.code if error else 'ERROR'}[/red]: {error.message if error else 'Unknown error'}")
        if error and error.hint:
            console.print(f"[dim]{error.hint}[/dim]")
        return

    data = payload.get("data")
    if isinstance(data, dict):
        _print_dict(data)
    elif isinstance(data, list):
        _print_list(data)
    else:
        console.print(json.dumps(data, ensure_ascii=False, indent=2))


def _print_dict(data: dict[str, Any]) -> None:
    table = Table(show_header=False, box=None)
    table.add_column("Key", style="cyan")
    table.add_column("Value")
    for key, value in data.items():
        table.add_row(str(key), json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else str(value))
    console.print(table)


def _print_list(items: list[Any]) -> None:
    if not items:
        console.print("[dim]No items.[/dim]")
        return
    console.print_json(data=items)


def _prefer_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except (OSError, ValueError):
                pass
