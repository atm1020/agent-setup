#!/usr/bin/env python3
"""Read explicit session logs locally; report recorded usage, never transcripts.

Usage reports cover Pi. --context also covers Claude Code and Copilot CLI."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

FIELDS = ("input", "output", "cacheRead", "cacheWrite", "totalTokens")


def instant(value):
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000, timezone.utc)
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("timestamps must include a timezone")
    return result


def report(path, since=None, seen=None):
    seen = set() if seen is None else seen
    result = {"file": str(path), "session": None, "name": None,
              "usage_records": 0, "assistant_responses": 0,
              "tokens": dict.fromkeys(FIELDS, 0), "recorded_cost_usd": 0,
              "cost_records": 0, "cost_records_marked_provider": 0,
              "incoming_hc_messages": 0, "incoming_hc_characters": 0,
              "models": [], "warnings": []}
    models = set()
    with Path(path).open() as stream:
        for number, line in enumerate(stream, 1):
            try:
                entry = json.loads(line)
            except ValueError:
                result["warnings"].append(f"Skipped invalid JSON at line {number}; totals may be incomplete")
                continue
            if entry.get("type") == "session":
                result["session"] = entry.get("id")
                if entry.get("parentSession"):
                    result["warnings"].append("Forked session: copied history may appear; use --since for a fresh measurement window")
                continue
            if entry.get("type") == "session_info":
                result["name"] = entry.get("name")
                continue
            message = entry.get("message", {})
            if since:
                try:
                    stamp = instant(entry.get("timestamp") or message.get("timestamp"))
                except (ValueError, TypeError, AttributeError):
                    result["warnings"].append(f"Skipped undated entry at line {number}")
                    continue
                if stamp < since:
                    continue
            # Only actual incoming Core envelopes, not commands or quoted shell logs.
            if message.get("role") == "user":
                content = message.get("content", "")
                if isinstance(content, list):
                    content = "\n".join(b.get("text", "") for b in content if b.get("type") == "text")
                if isinstance(content, str) and content.lstrip().startswith("<hc "):
                    result["incoming_hc_messages"] += 1
                    result["incoming_hc_characters"] += len(content)
            if entry.get("type") == "message" and message.get("role") == "assistant":
                owner = message
            elif entry.get("type") in ("usage", "compaction", "branch_summary"):
                owner = entry
            else:
                continue
            usage = owner.get("usage")
            if not isinstance(usage, dict):
                continue
            # Forks can repeat entries. Attribute shared usage to the first supplied file.
            key = (entry.get("id"), entry.get("timestamp"), json.dumps(usage, sort_keys=True))
            if entry.get("id") and key in seen:
                result["warnings"].append(f"Skipped duplicated usage at line {number}")
                continue
            if entry.get("id"):
                seen.add(key)
            result["usage_records"] += 1
            result["assistant_responses"] += int(owner is message)
            for field in FIELDS:
                if field in usage:
                    result["tokens"][field] += usage[field]
                elif field == "totalTokens":
                    result["tokens"][field] += sum(usage.get(f, 0) for f in FIELDS[:-1])
            # Reasoning may already be included in output; never add it again.
            cost = usage.get("cost", {})
            if isinstance(cost, dict) and isinstance(cost.get("total"), (int, float)):
                result["cost_records"] += 1
                result["recorded_cost_usd"] += cost["total"]
                result["cost_records_marked_provider"] += int(cost.get("totalFromProvider") is True)
            models.add((owner.get("provider", "unattributed"), owner.get("model", "unattributed")))
    if result["session"] is None:
        raise ValueError(f"{path}: no Pi session header; unsupported or incomplete session file")
    result["models"] = [dict(provider=p, model=m) for p, m in sorted(models)]
    return result


def context_event(entry):
    """(session id, "compacted" or token count or None) for one Pi, Claude Code or Copilot entry."""
    kind = entry.get("type")
    if kind == "session":
        return entry.get("id"), None
    if kind == "session.start":  # Copilot CLI
        return (entry.get("data") or {}).get("sessionId"), None
    if kind == "compaction":
        return None, "compacted"
    if kind == "session.compaction_complete":
        done = (entry.get("data") or {}).get("success") and not entry.get("agentId")
        return None, "compacted" if done else None
    if kind == "session.usage_record":
        usage = (entry.get("data") or {}).get("usage") or {}
        if entry.get("agentId") or usage.get("initiator") == "sub-agent":
            return None, None
        # Copilot's inputTokens already includes cached tokens.
        return None, (usage.get("inputTokens") or 0) + (usage.get("outputTokens") or 0)
    if "sessionId" in entry:  # Claude Code
        session = entry["sessionId"]
        if entry.get("isSidechain"):
            return session, None
        if kind == "system" and entry.get("subtype") == "compact_boundary":
            return session, "compacted"
        message = entry.get("message")
        usage = message.get("usage") if kind == "assistant" and isinstance(message, dict) else None
        if not isinstance(usage, dict):
            return session, None
        return session, sum(usage.get(f) or 0 for f in (
            "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"))
    message = entry.get("message")
    if kind != "message" or not isinstance(message, dict):
        return None, None
    usage = message.get("usage")
    if (message.get("role") != "assistant" or not isinstance(usage, dict)
            or message.get("stopReason") in ("aborted", "error")):
        return None, None
    return None, usage.get("totalTokens") or sum(usage.get(f) or 0 for f in FIELDS[:-1])


def context(path):
    """Size of the latest recorded context, using the same rules as Pi's own counter."""
    result = {"file": str(path), "session": None, "context_tokens": None,
              "compactions": 0, "note": "no response recorded yet"}
    with Path(path).open() as stream:
        for line in stream:
            try:
                session, event = context_event(json.loads(line))
            except ValueError:
                continue  # a live session may end in a partial line
            result["session"] = session or result["session"]
            if event == "compacted":
                result["compactions"] += 1
                result["context_tokens"] = None
                result["note"] = "compacted, no response since"
            elif event:
                result["context_tokens"], result["note"] = event, "at the latest response"
    if result["session"] is None:
        raise ValueError(f"{path}: not a Pi, Claude Code or Copilot CLI session file")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sessions", nargs="+", type=Path, help="explicit session JSONL files")
    parser.add_argument("--since", type=instant, help="inclusive ISO timestamp with timezone, e.g. 2026-12-24T12:00:00Z")
    parser.add_argument("--json", action="store_true", help="machine-readable report")
    parser.add_argument("--context", action="store_true", help="print only each session's current context size")
    args = parser.parse_args()
    if args.context and args.since:
        parser.error("--context reports the current size; it cannot be combined with --since")
    if args.context:
        try:
            sizes = [context(p.expanduser().resolve()) for p in args.sessions]
        except (OSError, ValueError, TypeError) as error:
            parser.exit(1, f"Unable to read context: {error}\n")
        if args.json:
            print(json.dumps({"sessions": sizes}, indent=2))
        else:
            for row in sizes:
                size = "unknown" if row["context_tokens"] is None else row["context_tokens"]
                print(f'context_tokens={size} compactions={row["compactions"]} ({row["note"]})')
        return
    seen = set()
    rows = []
    try:
        for path in dict.fromkeys(p.expanduser().resolve() for p in args.sessions):
            rows.append(report(path, args.since, seen))
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"Unable to read usage: {error}\n")
    notes = [
        "Recorded session usage, including saved branches and auxiliary usage; not unique context size or an invoice.",
        "Cached tokens are separate from uncached input. Recorded USD costs may be estimates; subscription billing differs.",
        "Incoming hc characters are message volume, NOT tokens or attributable communication cost. Other transport formats are not counted.",
        "Missing/unrecorded calls are not measurable here. Claude Code sessions are not supported.",
        "Shared usage entries are attributed to the first supplied file; use a fixed --since window for comparisons.",
    ]
    if args.json:
        print(json.dumps({"sessions": rows, "notes": notes}, indent=2))
    else:
        print("Session | Responses | Input | Output | Cache read | Cache write | Recorded USD* | HC inbound chars")
        for row in rows:
            t = row["tokens"]
            cost = f'{row["recorded_cost_usd"]:.4f}' if row["cost_records"] else "unknown"
            print(f'{row["name"] or row["session"] or Path(row["file"]).name} | '
                  f'{row["assistant_responses"]} | {t["input"]} | {t["output"]} | '
                  f'{t["cacheRead"]} | {t["cacheWrite"]} | {cost} | {row["incoming_hc_characters"]}')
            for warning in row["warnings"]:
                print(f'  WARNING: {warning}')
        print("\n" + "\n".join("* " + note for note in notes))


if __name__ == "__main__":
    main()
