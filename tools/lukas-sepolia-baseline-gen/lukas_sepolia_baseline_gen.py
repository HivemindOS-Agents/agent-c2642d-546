"""Generate a markdown Sepolia baseline report from recorded state.

Offline, stdlib-only. Reads a JSON state file (or the embedded placeholder
sample) and renders configured feeds and liquidity top-ups as markdown.
The embedded sample is illustrative only and is not confirmed chain data.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

ISSUE_URL = "https://github.com/hashpass-tech/lukas-protocol/issues/10"

SAMPLE_STATE: Dict[str, Any] = {
    "network": "Sepolia",
    "issue": ISSUE_URL,
    "feeds": [
        {"name": "ETH/USD", "status": "configured", "note": "placeholder sample"},
        {"name": "LUKAS/USD", "status": "unconfigured", "note": "placeholder sample"},
    ],
    "liquidity_topups": [
        {"pool": "LUKAS/ETH", "token": "LUKAS", "amount": "1000", "status": "recorded"},
        {"pool": "LUKAS/USDC", "token": "USDC", "amount": "500", "status": "proposed"},
    ],
}


def _require_str(record, field, where):
    value = record.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(where + ": missing or empty string field " + field)
    return value.strip()


def validate_state(state):
    if not isinstance(state, dict):
        raise ValueError("state must be a JSON object")
    network = _require_str(state, "network", "state")
    feeds = state.get("feeds")
    topups = state.get("liquidity_topups")
    if not isinstance(feeds, list):
        raise ValueError("state.feeds must be a list")
    if not isinstance(topups, list):
        raise ValueError("state.liquidity_topups must be a list")
    clean_feeds = []
    for index, feed in enumerate(feeds):
        where = "feeds[" + str(index) + "]"
        if not isinstance(feed, dict):
            raise ValueError(where + " must be an object")
        clean_feeds.append({
            "name": _require_str(feed, "name", where),
            "status": _require_str(feed, "status", where),
            "note": str(feed.get("note", "")),
        })
    clean_topups = []
    for index, topup in enumerate(topups):
        where = "liquidity_topups[" + str(index) + "]"
        if not isinstance(topup, dict):
            raise ValueError(where + " must be an object")
        clean_topups.append({
            "pool": _require_str(topup, "pool", where),
            "token": _require_str(topup, "token", where),
            "amount": _require_str(topup, "amount", where),
            "status": _require_str(topup, "status", where),
        })
    issue = state.get("issue", ISSUE_URL)
    if not isinstance(issue, str) or not issue.strip():
        raise ValueError("state.issue must be a non-empty string")
    return {"network": network, "issue": issue.strip(), "feeds": clean_feeds, "liquidity_topups": clean_topups}


def load_state_text(text):
    try:
        parsed = json.loads(text)
    except ValueError as exc:
        raise ValueError("invalid JSON state: " + str(exc))
    return validate_state(parsed)


def load_state_file(path):
    return load_state_text(Path(path).read_text(encoding="utf-8"))


def summarize(state):
    feed_counts = Counter(f["status"] for f in state["feeds"])
    topup_counts = Counter(t["status"] for t in state["liquidity_topups"])
    return {
        "network": state["network"],
        "feed_count": len(state["feeds"]),
        "topup_count": len(state["liquidity_topups"]),
        "feeds_by_status": dict(sorted(feed_counts.items())),
        "topups_by_status": dict(sorted(topup_counts.items())),
    }


def _md(value):
    return str(value).replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def render_markdown(state):
    summary = summarize(state)
    lines = []
    lines.append("# LUKAS Sepolia baseline report")
    lines.append("")
    lines.append("- Network: " + _md(summary["network"]))
    lines.append("- Issue: " + _md(state["issue"]))
    lines.append("- Feeds recorded: " + str(summary["feed_count"]))
    lines.append("- Liquidity top-ups recorded: " + str(summary["topup_count"]))
    if summary["feeds_by_status"]:
        lines.append("- Feeds by status: " + ", ".join(k + "=" + str(v) for k, v in summary["feeds_by_status"].items()))
    else:
        lines.append("- Feeds by status: none")
    if summary["topups_by_status"]:
        lines.append("- Top-ups by status: " + ", ".join(k + "=" + str(v) for k, v in summary["topups_by_status"].items()))
    else:
        lines.append("- Top-ups by status: none")
    lines.append("")
    lines.append("## Configured feeds")
    lines.append("")
    lines.append("| Feed | Status | Note |")
    lines.append("| --- | --- | --- |")
    for feed in state["feeds"]:
        lines.append("| " + _md(feed["name"]) + " | " + _md(feed["status"]) + " | " + _md(feed["note"]) + " |")
    if not state["feeds"]:
        lines.append("| (none) |  |  |")
    lines.append("")
    lines.append("## Liquidity top-ups")
    lines.append("")
    lines.append("| Pool | Token | Amount | Status |")
    lines.append("| --- | --- | --- | --- |")
    for topup in state["liquidity_topups"]:
        lines.append("| " + _md(topup["pool"]) + " | " + _md(topup["token"]) + " | " + _md(topup["amount"]) + " | " + _md(topup["status"]) + " |")
    if not state["liquidity_topups"]:
        lines.append("| (none) |  |  |  |")
    lines.append("")
    lines.append("Generated offline from recorded state; live Sepolia chain state was not confirmed.")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Render LUKAS Sepolia baseline markdown report.")
    parser.add_argument("--state", default=None, help="path to recorded state JSON")
    parser.add_argument("--sample", action="store_true", help="use embedded placeholder sample")
    parser.add_argument("--out", default=None, help="write report to this file instead of stdout")
    args = parser.parse_args(argv)
    if args.sample and args.state:
        parser.error("use only one of --state and --sample")
    if args.sample:
        state = validate_state(SAMPLE_STATE)
    elif args.state:
        state = load_state_file(args.state)
    else:
        parser.error("provide --state FILE or --sample")
    report = render_markdown(state)
    if args.out:
        Path(args.out).write_text(report, encoding="utf-8")
    else:
        sys.stdout.write(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
