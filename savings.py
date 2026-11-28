#!/usr/bin/env python3
"""Personal Savings Tracker — Set financial goals and track progress toward savings targets.

Architecture
------------
This module is the **service layer**: pure functions that own the data
and the rules. They raise :class:`SavingsError` on bad input or a missing
record instead of printing or exiting, so the command-line app and
the Flask web app (``app.py``) can both use them. Data is stored as
JSON in ``savings.json`` next to this file. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "savings.json")

DATA_KEYS = ['goals', 'deposits']

class SavingsError(ValueError):
    """Raised when an operation is invalid (bad input, missing record)."""


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def load_data() -> dict:
    """Load the whole store; missing/corrupt file -> empty store."""
    if not os.path.exists(DATA_FILE):
        return {k: [] for k in DATA_KEYS}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} is corrupted; starting empty.",
                  file=sys.stderr)
            return {k: [] for k in DATA_KEYS}
    if not isinstance(data, dict):
        return {k: [] for k in DATA_KEYS}
    for k in DATA_KEYS:
        data.setdefault(k, [])
    return data


def save_data(data: dict) -> None:
    """Persist the whole store as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def next_id(items: list[dict]) -> int:
    """Return the next free id for a list of records."""
    return max((r["id"] for r in items), default=0) + 1


def find(items: list[dict], record_id: int) -> dict | None:
    """Return the record with ``record_id``, or ``None``."""
    for r in items:
        if r["id"] == record_id:
            return r
    return None


def parse_date(value: str, name: str = "date") -> date:
    """Parse a ``YYYY-MM-DD`` string; raise SavingsError on bad input."""
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        raise SavingsError(f"invalid {name} {value!r}: expected YYYY-MM-DD")


def parse_float(value, name: str = "value") -> float:
    """Parse a number; raise SavingsError on bad input."""
    try:
        return float(value)
    except (TypeError, ValueError):
        raise SavingsError(f"invalid {name} {value!r}: expected a number")


def parse_int(value, name: str = "value") -> int:
    """Parse an integer; raise SavingsError on bad input."""
    try:
        return int(value)
    except (TypeError, ValueError):
        raise SavingsError(f"invalid {name} {value!r}: expected a whole number")


def _require_str(value, name: str) -> str:
    value = (value or "").strip() if isinstance(value, str) else value
    if not value or not isinstance(value, str):
        raise SavingsError(f"{name} is required.")
    return value


def _validate(field: dict, value):
    """Validate/coerce one field value; returns the stored value."""
    name, typ = field["name"], field["type"]
    if value is None or value == "":
        if field.get("required"):
            raise SavingsError(f"{field['label']} is required.")
        return field.get("default")
    if typ == "str":
        value = str(value).strip()
        if field.get("required") and not value:
            raise SavingsError(f"{field['label']} is required.")
        return value
    if typ == "float":
        value = parse_float(value, field["label"])
        if value < 0:
            raise SavingsError(f"{field['label']} cannot be negative.")
        return value
    if typ == "int":
        value = parse_int(value, field["label"])
        if value < 0:
            raise SavingsError(f"{field['label']} cannot be negative.")
        return value
    if typ == "date":
        if isinstance(value, date):
            return value.isoformat()
        return parse_date(str(value), field["label"]).isoformat()
    if typ == "select":
        value = str(value).strip()
        if value not in (field.get("choices") or []):
            raise SavingsError(f"invalid {field['label']} {value!r}: expected one of "
                        f"{chr(44).join(field['choices'])}.")
        return value
    return value


# ---------------------------------------------------------------------------
# Savings goals
# ---------------------------------------------------------------------------

FIELDS_GOAL = [{'name': 'name', 'type': 'str', 'label': 'Goal', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'target', 'type': 'float', 'label': 'Target (Rs)', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'deadline', 'type': 'date', 'label': 'Deadline', 'required': False, 'default': None, 'choices': None, 'step': None}, {'name': 'category', 'type': 'str', 'label': 'Category', 'required': False, 'default': None, 'choices': None, 'step': None}]


def add_goal(name=None, target=None, deadline=None, category=None) -> dict:
    """Create a goal, persist it and return it."""
    data = load_data()
    record = {"id": next_id(data["goals"])}
    for field in FIELDS_GOAL:
        record[field["name"]] = _validate(field, locals()[field["name"]])
    data["goals"].append(record)
    save_data(data)
    return record


def list_goals() -> list[dict]:
    """Return all savings goals."""
    return load_data()["goals"]


def get_goal(record_id: int) -> dict:
    """Return one goal or raise SavingsError."""
    record = find(load_data()["goals"], record_id)
    if record is None:
        raise SavingsError(f"No goal with id {record_id}.")
    return record


def update_goal(record_id: int, name=None, target=None, deadline=None, category=None) -> tuple[dict, list[str]]:
    """Update a goal; returns ``(record, changed_fields)``."""
    data = load_data()
    record = find(data["goals"], record_id)
    if record is None:
        raise SavingsError(f"No goal with id {record_id}.")
    changed: list[str] = []
    for field in FIELDS_GOAL:
        value = locals()[field["name"]]
        if value is not None and value != "":
            record[field["name"]] = _validate(field, value)
            changed.append(field["label"])
    if not changed:
        raise SavingsError("Nothing to change.")
    save_data(data)
    return record, changed


def delete_goal(record_id: int) -> dict:
    """Delete a goal and return it."""
    data = load_data()
    record = find(data["goals"], record_id)
    if record is None:
        raise SavingsError(f"No goal with id {record_id}.")
    data["goals"].remove(record)
    save_data(data)
    return record


def format_goal(record: dict) -> str:
    """Render one goal as a line for the command line."""
    bits = [f"{f['name']}={record.get(f['name'], '-')}" for f in FIELDS_GOAL]
    return f"[{record['id']}] " + " | ".join(bits)

# ---------------------------------------------------------------------------
# Deposits
# ---------------------------------------------------------------------------

FIELDS_DEPOSIT = [{'name': 'goal_id', 'type': 'int', 'label': 'Goal ID', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'amount', 'type': 'float', 'label': 'Amount (Rs)', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'date', 'type': 'date', 'label': 'Date', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'note', 'type': 'str', 'label': 'Note', 'required': False, 'default': None, 'choices': None, 'step': None}]


def add_deposit(goal_id=None, amount=None, date=None, note=None) -> dict:
    """Create a deposit, persist it and return it."""
    data = load_data()
    record = {"id": next_id(data["deposits"])}
    for field in FIELDS_DEPOSIT:
        record[field["name"]] = _validate(field, locals()[field["name"]])
    if find(data["goals"], record["goal_id"]) is None:
        raise SavingsError(f"No goal with id {record['goal_id']}.")
    data["deposits"].append(record)
    save_data(data)
    return record


def list_deposits() -> list[dict]:
    """Return all deposits."""
    return load_data()["deposits"]


def get_deposit(record_id: int) -> dict:
    """Return one deposit or raise SavingsError."""
    record = find(load_data()["deposits"], record_id)
    if record is None:
        raise SavingsError(f"No deposit with id {record_id}.")
    return record


def update_deposit(record_id: int, goal_id=None, amount=None, date=None, note=None) -> tuple[dict, list[str]]:
    """Update a deposit; returns ``(record, changed_fields)``."""
    data = load_data()
    record = find(data["deposits"], record_id)
    if record is None:
        raise SavingsError(f"No deposit with id {record_id}.")
    changed: list[str] = []
    for field in FIELDS_DEPOSIT:
        value = locals()[field["name"]]
        if value is not None and value != "":
            record[field["name"]] = _validate(field, value)
            changed.append(field["label"])
    if not changed:
        raise SavingsError("Nothing to change.")
    save_data(data)
    return record, changed


def delete_deposit(record_id: int) -> dict:
    """Delete a deposit and return it."""
    data = load_data()
    record = find(data["deposits"], record_id)
    if record is None:
        raise SavingsError(f"No deposit with id {record_id}.")
    data["deposits"].remove(record)
    save_data(data)
    return record


def format_deposit(record: dict) -> str:
    """Render one deposit as a line for the command line."""
    bits = [f"{f['name']}={record.get(f['name'], '-')}" for f in FIELDS_DEPOSIT]
    return f"[{record['id']}] " + " | ".join(bits)


def goal_saved(goal_id: int) -> float:
    """Total deposited toward one goal."""
    return sum(d["amount"] for d in load_data()["deposits"] if d["goal_id"] == goal_id)


def goal_progress(goal: dict) -> dict:
    """Saved amount, remaining amount and percentage for one goal."""
    saved = goal_saved(goal["id"])
    target = goal["target"] or 0
    pct = round(saved / target * 100, 1) if target else 0.0
    return {"saved": saved, "remaining": round(max(target - saved, 0), 2),
            "percent": min(pct, 100.0), "complete": saved >= target}


def index_extra(data: dict) -> dict:
    """Per-goal progress for the dashboard progress bars."""
    return {"goals_progress": [
        {"goal": g, "progress": goal_progress(g)} for g in data.get("goals", [])]}


def stats() -> list[dict]:
    """Dashboard stat cards."""
    data = load_data()
    saved = sum(d["amount"] for d in data["deposits"])
    target = sum(g["target"] for g in data["goals"])
    pct = round(saved / target * 100, 1) if target else 0.0
    return [
        {"label": "Goals", "value": len(data["goals"]), "class": ""},
        {"label": "Total saved (Rs)", "value": f"{saved:,.0f}", "class": ""},
        {"label": "Total target (Rs)", "value": f"{target:,.0f}", "class": ""},
        {"label": "Overall progress", "value": f"{pct}%", "class": "green" if pct >= 100 else ""},
    ]


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def _cmd(fn, *args, **kwargs) -> int:
    """Run a service call, printing errors instead of crashing."""
    try:
        result = fn(*args, **kwargs)
    except SavingsError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if isinstance(result, tuple):
        result = result[0]
    if isinstance(result, dict):
        print(f"OK: {result}")
    elif isinstance(result, list):
        if not result:
            print("No records found.")
        for r in result:
            print(r if isinstance(r, str) else r)
    elif result is not None:
        print(result)
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(prog="savings.py",
        description="Personal Savings Tracker — Set financial goals and track progress toward savings targets.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add-goal", help="Add a goal.")
    p.add_argument("--name", default=None, help="Goal.")
    p.add_argument("--target", type=parse_float, default=None, help="Target (Rs).")
    p.add_argument("--deadline", type=parse_date, default=None, help="Deadline.")
    p.add_argument("--category", default=None, help="Category.")
    p.set_defaults(func=lambda a: _cmd(add_goal, **{f["name"]: getattr(a, f["name"]) for f in FIELDS_GOAL}))

    p = sub.add_parser("list-goals", help="List savings goals.")
    p.set_defaults(func=lambda a: _cmd(list_goals))

    p = sub.add_parser("delete-goal", help="Delete a goal.")
    p.add_argument("id", type=int, help="Savings goal id.")
    p.set_defaults(func=lambda a: _cmd(delete_goal, a.id))

    p = sub.add_parser("edit-goal", help="Edit a goal.")
    p.add_argument("id", type=int, help="Savings goals id.")
    p.add_argument("--name", default=None, help="New goal.")
    p.add_argument("--target", type=parse_float, default=None, help="New target (rs).")
    p.add_argument("--deadline", type=parse_date, default=None, help="New deadline.")
    p.add_argument("--category", default=None, help="New category.")
    p.set_defaults(func=lambda a: _cmd(update_goal, a.id, **{f["name"]: getattr(a, f["name"]) for f in FIELDS_GOAL}))

    p = sub.add_parser("add-deposit", help="Add a deposit.")
    p.add_argument("--goal-id", type=parse_int, default=None, help="Goal ID.")
    p.add_argument("--amount", type=parse_float, default=None, help="Amount (Rs).")
    p.add_argument("--date", type=parse_date, default=None, help="Date.")
    p.add_argument("--note", default=None, help="Note.")
    p.set_defaults(func=lambda a: _cmd(add_deposit, **{f["name"]: getattr(a, f["name"]) for f in FIELDS_DEPOSIT}))

    p = sub.add_parser("list-deposits", help="List deposits.")
    p.set_defaults(func=lambda a: _cmd(list_deposits))

    p = sub.add_parser("delete-deposit", help="Delete a deposit.")
    p.add_argument("id", type=int, help="Deposit id.")
    p.set_defaults(func=lambda a: _cmd(delete_deposit, a.id))

    p = sub.add_parser("edit-deposit", help="Edit a deposit.")
    p.add_argument("id", type=int, help="Deposits id.")
    p.add_argument("--goal-id", type=parse_int, default=None, help="New goal id.")
    p.add_argument("--amount", type=parse_float, default=None, help="New amount (rs).")
    p.add_argument("--date", type=parse_date, default=None, help="New date.")
    p.add_argument("--note", default=None, help="New note.")
    p.set_defaults(func=lambda a: _cmd(update_deposit, a.id, **{f["name"]: getattr(a, f["name"]) for f in FIELDS_DEPOSIT}))

    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
