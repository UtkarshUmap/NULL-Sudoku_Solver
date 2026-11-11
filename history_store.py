"""Local persistence for Sudoku solve attempts."""

import json
from datetime import datetime
from pathlib import Path

MAX_HISTORY_ENTRIES = 200
HISTORY_FILE = Path.home() / ".sudoku_studio" / "solve_history.json"


def load_history(path=HISTORY_FILE):
    """Load newest-first solve records; treat a missing or malformed file as empty."""
    try:
        with path.open("r", encoding="utf-8") as history_file:
            records = json.load(history_file)
    except (FileNotFoundError, json.JSONDecodeError):
        return []

    if not isinstance(records, list):
        return []
    return [record for record in records if isinstance(record, dict)]


def add_history_entry(puzzle, result, elapsed_seconds, solution=None, path=HISTORY_FILE, steps=None):
    """Persist one solve attempt and return its record."""
    record = {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "result": result,
        "elapsed_seconds": round(max(0.0, elapsed_seconds), 4),
        "puzzle": [row[:] for row in puzzle],
        "solution": [row[:] for row in solution] if solution is not None else None,
        "steps": list(steps or []),
    }

    records = load_history(path)
    records.insert(0, record)
    records = records[:MAX_HISTORY_ENTRIES]

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    with temporary_path.open("w", encoding="utf-8") as history_file:
        json.dump(records, history_file, indent=2)
    temporary_path.replace(path)
    return record


def clear_history(path=HISTORY_FILE):
    """Remove all saved solve records."""
    try:
        path.unlink()
    except FileNotFoundError:
        pass
