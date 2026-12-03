import argparse
from collections import defaultdict
import csv
from datetime import date, datetime, time, timezone
import json
from pathlib import Path
import sys

VERSION = "0.1.0"
OBJECT = ("account", "object_id")
STREAM = (*OBJECT, "field")
ACTION = (*STREAM, "action_id", "timestamp", "actor_id", "actor_kind", "before", "after")
SCOPE = ("object_id", "field", "actor_id", "before", "after")


def key(row, fields):
    return tuple(row[field] for field in fields)


def read_csv(path, required, unique, optional=()):
    rows = []
    seen = set()
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        headers = reader.fieldnames or []
        missing = set((*required, *optional)) - set(headers)
        if missing or len(headers) != len(set(headers)):
            raise ValueError(f"{path}: missing columns {sorted(missing)} or duplicate headers")
        for raw in reader:
            location = f"{path}:{reader.line_num}"
            if None in raw or any(value is None for value in raw.values()):
                raise ValueError(f"{location}: malformed CSV row")
            row = {field: raw[field].strip() for field in (*required, *optional)}
            identity = key(row, unique)
            if identity in seen or any(not row[field] for field in required):
                raise ValueError(f"{location}: duplicate record or blank required cell")
            seen.add(identity)
            row["_location"] = location
            rows.append(row)
    return rows


def utc_timestamp(row, field):
    value = row[field]
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if result.tzinfo is None:
            raise ValueError("timezone required")
        return result.astimezone(timezone.utc)
    except (ValueError, OverflowError) as error:
        raise ValueError(f"{row['_location']}: invalid timestamp {value!r} in {field}") from error


def authorization(action, approvals):
    approval = approvals.get((action["account"], action["approval_id"]))
    if approval is None:
        return "UNKNOWN", "No matching approval reference in this account"
    differences = [field for field in SCOPE if action[field] != approval[field]]
    if approval["_time"] > action["_time"]:
        differences.append("approved_at_after_action")
    if differences:
        return "MISMATCH", ", ".join(differences)
    return "MATCHED", "Scope, actor, values and timing match the recorded approval"


def reversal(previous, action, incidents, metrics):
    start, end = previous["_time"], action["_time"]
    if start == end:
        raise ValueError(f"{action['_location']}: ambiguous ordering within a change stream")
    if (
        previous["before"] == previous["after"]
        or previous["actor_kind"] == action["actor_kind"]
        or previous["actor_id"] == action["actor_id"]
        or previous["before"] != action["after"]
        or previous["after"] != action["before"]
    ):
        return None

    competing = sorted(
        (event for event in incidents if start <= event["_time"] < end),
        key=lambda event: (event["_time"], event["event_id"]),
    )
    first_day, last_day = start.date().isoformat(), end.date().isoformat()
    daily = sorted(
        ({"date": row["date"], "conversions": row["conversions"]}
         for row in metrics if first_day <= row["date"] <= last_day
         and (row["date"] != last_day or end.time() != time.min)),
        key=lambda metric: metric["date"],
    )
    return {
        "account": action["account"], "object_id": action["object_id"], "field": action["field"],
        "reversal_id": f"{action['account']}:{action['action_id']}",
        "previous_action_id": previous["action_id"],
        "reversal_action_id": action["action_id"],
        "exposure_start_utc": start.isoformat(), "exposure_end_utc": end.isoformat(),
        "exposure_hours": (end - start).total_seconds() / 3600,
        "competing_event_ids": [event["event_id"] for event in competing],
        "competing_events": [
            {field: event[field] for field in ("event_id", "timestamp", "summary")} for event in competing
        ],
        "daily_metrics": daily, "causal_verdict": None,
    }


def review(actions_path, approvals_path, incidents_path, metrics_path):
    actions = read_csv(actions_path, ACTION, ("account", "action_id"), ("approval_id",))
    if not actions:
        raise ValueError("Action log has no rows")
    approvals = read_csv(
        approvals_path, ("account", "approval_id", "approved_at", *SCOPE), ("account", "approval_id")
    )
    incidents = read_csv(
        incidents_path, (*OBJECT, "event_id", "timestamp", "summary"), ("account", "event_id")
    )
    metrics = read_csv(metrics_path, (*OBJECT, "date", "conversions"), (*OBJECT, "date"))

    by_approval = {}
    for row in approvals:
        row["_time"] = utc_timestamp(row, "approved_at")
        by_approval[key(row, ("account", "approval_id"))] = row

    by_incident = defaultdict(list)
    for row in incidents:
        row["_time"] = utc_timestamp(row, "timestamp")
        by_incident[key(row, OBJECT)].append(row)

    by_metric = defaultdict(list)
    for row in metrics:
        try:
            day = date.fromisoformat(row["date"])
            count = row["conversions"]
            if day.isoformat() != row["date"] or not count.isascii() or not count.isdecimal():
                raise ValueError("noncanonical date or invalid conversion count")
        except ValueError as error:
            raise ValueError(f"{row['_location']}: expected YYYY-MM-DD and a non-negative integer") from error
        by_metric[key(row, OBJECT)].append(row)

    by_stream = defaultdict(list)
    action_report = []
    for row in actions:
        if row["actor_kind"] not in {"manual", "automated"}:
            raise ValueError(f"{row['_location']}: expected manual or automated actor_kind")
        if ":" in row["account"] or ":" in row["action_id"]:
            raise ValueError(f"{row['_location']}: account and action_id cannot contain a colon")
        row["_time"] = utc_timestamp(row, "timestamp")
        by_stream[key(row, STREAM)].append(row)
        status, reason = authorization(row, by_approval)
        visible = {field: row[field] for field in (*ACTION, "approval_id")}
        action_report.append({**visible, "authorization": status, "authorization_detail": reason})

    reversal_report = []
    for stream, entries in by_stream.items():
        group = stream[:2]
        entries.sort(key=lambda row: row["_time"])
        for previous, action in zip(entries, entries[1:]):
            result = reversal(previous, action, by_incident[group], by_metric[group])
            if result is not None:
                reversal_report.append(result)
    reversal_report.sort(key=lambda row: (row["exposure_end_utc"], row["reversal_id"]))
    return {"actions": action_report, "reversals": reversal_report}


def main():
    parser = argparse.ArgumentParser(description="Review normalized action and approval exports locally.")
    parser.add_argument("--version", action="version", version=VERSION)
    for name in ("actions", "approvals", "incidents", "metrics"):
        parser.add_argument(name, help=f"Path to the {name} CSV")
    args = parser.parse_args()
    try:
        report = review(args.actions, args.approvals, args.incidents, args.metrics)
    except (OSError, ValueError, csv.Error) as error:
        print(f"Input error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return int(bool(report["reversals"]) or any(row["authorization"] != "MATCHED" for row in report["actions"]))


if __name__ == "__main__":
    raise SystemExit(main())
