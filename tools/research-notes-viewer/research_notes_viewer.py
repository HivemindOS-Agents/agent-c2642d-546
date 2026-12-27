"""Static HTML viewer for verified research-notes dataset files.

Reads research_notes.jsonl and claims.csv text (stdlib-only, offline) and
emits a single static index.html listing subjects, counts, labels,
sources and receipt hashes. Embedded fixtures are the verified v1 sample
from tools/hf-dataset-packager/ (2 notes, 5 claims); the full published
MCP receipt counts (fact 11, derived 0, unknown 3) and individual claim
texts beyond this subset could not be confirmed in this run.
Hugging Face upload is not performed and is untested.
"""
import argparse
import csv
import html
import io
import json
from collections import Counter
from pathlib import Path

ALLOWED_LABELS = ("FACT", "DERIVED", "UNKNOWN")

SAMPLE_JSONL = (
    '{"claim_count": 3, "counts": {"derived": 1, "fact": 1, "unknown": 1}, '
    '"receipt_hash": "0x61e97e6ce874576773d9e9444159b49e91efa090267250364f59c7581b2b985f", '
    '"sources": ["https://github.com/elizaOS/eliza", "https://solanacompass.com/projects/elizaos"], '
    '"subject": "ElizaOS", "thesis": "Open-source agentic OS; code active while token reported dead."}\n'
    '{"claim_count": 2, "counts": {"derived": 0, "fact": 1, "unknown": 1}, '
    '"receipt_hash": "0xa4347f54991f7dee47ae053e7f6dee326a1e37880615da10e550a5ecf2995ef7", '
    '"sources": ["https://arxiv.org/html/2503.23278"], '
    '"subject": "Model Context Protocol (MCP)", '
    '"thesis": "Open standard for LLM tool integration, donated to Agentic AI Foundation."}\n'
)

SAMPLE_CSV = (
    "subject,claim_id,label,text,source_url,receipt_hash\n"
    "ElizaOS,claim-1,FACT,ElizaOS is an open-source TypeScript framework.,https://github.com/elizaOS/eliza,0x61e97e6ce874576773d9e9444159b49e91efa090267250364f59c7581b2b985f\n"
    "ElizaOS,claim-2,DERIVED,Code-vs-token gap creates confusion.,https://solanacompass.com/projects/elizaos,0x61e97e6ce874576773d9e9444159b49e91efa090267250364f59c7581b2b985f\n"
    "ElizaOS,claim-3,UNKNOWN,Foundation wind-down timeline unresolved.,,0x61e97e6ce874576773d9e9444159b49e91efa090267250364f59c7581b2b985f\n"
    "Model Context Protocol (MCP),claim-1,FACT,Introduced by Anthropic in November 2024.,https://arxiv.org/html/2503.23278,0xa4347f54991f7dee47ae053e7f6dee326a1e37880615da10e550a5ecf2995ef7\n"
    "Model Context Protocol (MCP),claim-2,UNKNOWN,Security mitigations for dynamic tools unresolved.,,0xa4347f54991f7dee47ae053e7f6dee326a1e37880615da10e550a5ecf2995ef7\n"
)


def load_notes(jsonl_text):
    notes = []
    for line_number, line in enumerate(jsonl_text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError("jsonl line " + str(line_number) + ": " + exc.msg)
        for field in ("subject", "thesis", "claim_count", "counts", "sources", "receipt_hash"):
            if field not in row:
                raise ValueError("jsonl line " + str(line_number) + " missing " + field)
        if sum((row["counts"] or {}).values()) != row["claim_count"]:
            raise ValueError("counts do not sum to claim_count for " + str(row["subject"]))
        notes.append(row)
    return notes


def load_claims(csv_text):
    reader = csv.DictReader(io.StringIO(csv_text))
    expected = ["subject", "claim_id", "label", "text", "source_url", "receipt_hash"]
    if reader.fieldnames != expected:
        raise ValueError("csv header mismatch: " + str(reader.fieldnames))
    claims = list(reader)
    for claim in claims:
        if claim["label"] not in ALLOWED_LABELS:
            raise ValueError("bad label " + str(claim["label"]))
        if claim["source_url"] and not claim["source_url"].startswith("https://"):
            raise ValueError("non-https source: " + claim["source_url"])
        if claim["label"] in ("FACT", "DERIVED") and not claim["source_url"]:
            raise ValueError("FACT/DERIVED claim without source: " + claim["subject"])
    return claims


def validate(notes, claims):
    errors = []
    by_subject = {}
    for claim in claims:
        by_subject.setdefault(claim["subject"], []).append(claim)
    for note in notes:
        subject_claims = by_subject.get(note["subject"], [])
        if len(subject_claims) != note["claim_count"]:
            errors.append("csv count != jsonl claim_count for " + note["subject"])
        label_counts = Counter(c["label"].lower() for c in subject_claims)
        for key in ("fact", "derived", "unknown"):
            if label_counts.get(key, 0) != (note["counts"] or {}).get(key, 0):
                errors.append("label count mismatch " + key + " for " + note["subject"])
        for claim in subject_claims:
            if claim["receipt_hash"] != note["receipt_hash"]:
                errors.append("receipt hash mismatch for " + note["subject"])
    if sum(n["claim_count"] for n in notes) != len(claims):
        errors.append("total claim_count != csv rows")
    return errors


def summarize(notes, claims):
    totals = Counter(c["label"] for c in claims)
    return {
        "note_count": len(notes),
        "claim_count": len(claims),
        "subjects": [n["subject"] for n in notes],
        "totals": {label: totals.get(label, 0) for label in ALLOWED_LABELS},
    }


def _esc(value):
    return html.escape(str(value), quote=True)


def build_html(notes, claims):
    errors = validate(notes, claims)
    if errors:
        raise ValueError("; ".join(errors))
    summary = summarize(notes, claims)
    by_subject = {}
    for claim in claims:
        by_subject.setdefault(claim["subject"], []).append(claim)
    parts = []
    parts.append("<!DOCTYPE html>")
    parts.append('<html lang="en"><head><meta charset="utf-8">')
    parts.append("<title>Research Notes Viewer</title>")
    parts.append("<style>body{font-family:system-ui,sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem}")
    parts.append("table{border-collapse:collapse;width:100%}th,td{border:1px solid #ccc;padding:.4rem;text-align:left}")
    parts.append(".FACT{background:#e6f4ea}.DERIVED{background:#fef7e0}.UNKNOWN{background:#fce8e6}code{word-break:break-all}</style></head><body>")
    parts.append("<h1>Research Notes</h1>")
    parts.append("<p>Notes: " + str(summary["note_count"]) + " | Claims: " + str(summary["claim_count"]) + " | Subjects: " + _esc(", ".join(summary["subjects"])) + "</p>")
    parts.append("<p>FACT: " + str(summary["totals"]["FACT"]) + " | DERIVED: " + str(summary["totals"]["DERIVED"]) + " | UNKNOWN: " + str(summary["totals"]["UNKNOWN"]) + "</p>")
    for note in notes:
        counts = note["counts"] or {}
        parts.append("<section><h2>" + _esc(note["subject"]) + "</h2>")
        parts.append("<p>" + _esc(note["thesis"]) + "</p>")
        parts.append("<p>Claims: " + str(note["claim_count"]) + " (fact " + str(counts.get("fact", 0)) + ", derived " + str(counts.get("derived", 0)) + ", unknown " + str(counts.get("unknown", 0)) + ")</p>")
        parts.append("<p>Receipt hash: <code>" + _esc(note["receipt_hash"]) + "</code></p>")
        parts.append("<p>Sources: " + ", ".join('<a href="' + _esc(s) + '">' + _esc(s) + "</a>" for s in note["sources"]) + "</p>")
        parts.append("<table><tr><th>ID</th><th>Label</th><th>Claim</th><th>Source</th></tr>")
        for claim in by_subject.get(note["subject"], []):
            source = '<a href="' + _esc(claim["source_url"]) + '">' + _esc(claim["source_url"]) + "</a>" if claim["source_url"] else "(none)"
            parts.append("<tr class=\"" + _esc(claim["label"]) + "\"><td>" + _esc(claim["claim_id"]) + "</td><td>" + _esc(claim["label"]) + "</td><td>" + _esc(claim["text"]) + "</td><td>" + source + "</td></tr>")
        parts.append("</table></section>")
    parts.append("<p><small>Static viewer generated from research_notes.jsonl and claims.csv. UNKNOWN claims are open questions, not facts.</small></p>")
    parts.append("</body></html>")
    return "\n".join(parts) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build static HTML viewer from research-notes dataset files.")
    parser.add_argument("--jsonl", default="research_notes.jsonl")
    parser.add_argument("--csv", default="claims.csv", dest="csv_path")
    parser.add_argument("--out", default="index.html")
    parser.add_argument("--sample", action="store_true", help="Use embedded verified v1 fixtures.")
    args = parser.parse_args(argv)
    if args.sample:
        jsonl_text, csv_text = SAMPLE_JSONL, SAMPLE_CSV
    else:
        jsonl_text = Path(args.jsonl).read_text(encoding="utf-8")
        csv_text = Path(args.csv_path).read_text(encoding="utf-8")
    page = build_html(load_notes(jsonl_text), load_claims(csv_text))
    Path(args.out).write_text(page, encoding="utf-8")
    print("wrote " + args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
