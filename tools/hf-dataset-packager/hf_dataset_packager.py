"""Package research receipt JSONs into HF-dataset-ready files."""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path

ALLOWED_LABELS = ("FACT", "DERIVED", "UNKNOWN")

LABEL_ALIASES = {"fact": "FACT", "derived": "DERIVED", "unknown": "UNKNOWN"}

DATASET_NAME = "research-notes-v1"


def _label(raw):
    value = str(raw or "UNKNOWN").strip().upper()
    if value in ALLOWED_LABELS:
        return value
    return LABEL_ALIASES.get(value.lower(), "UNKNOWN")


def _text(value):
    if isinstance(value, str):
        return value.strip()
    if value is None:
        return ""
    return str(value).strip()


def _source_url(source):
    if isinstance(source, str):
        return source.strip()
    if isinstance(source, dict):
        for key in ("url", "href", "link"):
            if source.get(key):
                return str(source[key]).strip()
    return ""


def _sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_claim(claim, index):
    if isinstance(claim, str):
        claim = {"text": claim}
    if not isinstance(claim, dict):
        claim = {"text": str(claim)}
    text = _text(claim.get("text") or claim.get("claim") or claim.get("statement"))
    label = _label(claim.get("label") or claim.get("kind") or claim.get("type"))
    source = claim.get("source")
    return {"id": f"claim-{index + 1}", "label": label, "text": text, "source_url": _source_url(source)}


def normalize_receipt(receipt):
    if not isinstance(receipt, dict):
        raise ValueError("receipt must be a JSON object")
    subject = _text(receipt.get("subject") or receipt.get("title") or receipt.get("topic") or "untitled")
    thesis = _text(receipt.get("thesis") or receipt.get("summary") or receipt.get("content"))
    raw_claims = receipt.get("claims") or []
    claims = [normalize_claim(c, i) for i, c in enumerate(raw_claims)]
    counts = dict(Counter((c["label"].lower() for c in claims)))
    for key in ("fact", "derived", "unknown"):
        counts.setdefault(key, 0)
    sources = []
    for source in receipt.get("sources") or []:
        url = _source_url(source)
        if url:
            sources.append(url)
    receipt_hash = _text(receipt.get("hash") or receipt.get("receipt_hash") or receipt.get("receiptHash"))
    if not receipt_hash:
        canonical = json.dumps(receipt, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        receipt_hash = "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return {
        "subject": subject,
        "thesis": thesis,
        "claims": claims,
        "counts": counts,
        "sources": sources,
        "receipt_hash": receipt_hash,
    }


def build_jsonl(receipts):
    lines = []
    for receipt in receipts:
        record = {
            "subject": receipt["subject"],
            "thesis": receipt["thesis"],
            "claim_count": len(receipt["claims"]),
            "counts": receipt["counts"],
            "sources": receipt["sources"],
            "receipt_hash": receipt["receipt_hash"],
        }
        lines.append(json.dumps(record, ensure_ascii=False, sort_keys=True))
    return "\n".join(lines) + ("\n" if lines else "")


def build_claims_csv(receipts):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=["subject", "claim_id", "label", "text", "source_url", "receipt_hash"])
    writer.writeheader()
    for receipt in receipts:
        for claim in receipt["claims"]:
            writer.writerow({
                "subject": receipt["subject"],
                "claim_id": claim["id"],
                "label": claim["label"],
                "text": claim["text"],
                "source_url": claim["source_url"],
                "receipt_hash": receipt["receipt_hash"],
            })
    return buffer.getvalue()


def build_dataset_card(receipts):
    total_claims = sum(len(r["claims"]) for r in receipts)
    subjects = ", ".join(r["subject"] for r in receipts) or "(none)"
    lines = [
        "# Research Notes Dataset",
        "",
        "Machine-readable packaging of research receipts: one JSONL row per note and one CSV row per claim.",
        "",
        f"- Notes: {len(receipts)}",
        f"- Claims: {total_claims}",
        f"- Subjects: {subjects}",
        "",
        "## Files",
        "",
        "- `research_notes.jsonl` - one row per receipt (subject, thesis, counts, sources, receipt hash).",
        "- `claims.csv` - one row per claim (subject, label FACT/DERIVED/UNKNOWN, text, source URL, receipt hash).",
        "- `manifest.json` - dataset name, subjects, totals, per-subject counts and SHA-256 of each generated file.",
        "",
        "## Use",
        "",
        "Load JSONL for note-level retrieval; load CSV for claim-level filtering by label. Treat UNKNOWN claims as open questions, not facts. Use manifest.json to confirm which exact files a release was built from.",
        "",
        "## Untested / limits",
        "",
        "- Field aliases are a best-effort guess; the real receipt schema was not confirmed in this isolated run.",
        "- Receipt hashes are preserved when present; otherwise a sha256 digest of canonical JSON is computed, which does not reproduce any external hash scheme.",
        "- Hugging Face upload is not performed by this tool.",
    ]
    return "\n".join(lines) + "\n"


def build_manifest(receipts, file_contents):
    subjects = []
    total_claims = 0
    totals = {"fact": 0, "derived": 0, "unknown": 0}
    for receipt in receipts:
        total_claims += len(receipt["claims"])
        for key in totals:
            totals[key] += receipt["counts"].get(key, 0)
        subjects.append({
            "subject": receipt["subject"],
            "claim_count": len(receipt["claims"]),
            "counts": receipt["counts"],
            "receipt_hash": receipt["receipt_hash"],
            "sources": receipt["sources"],
        })
    manifest = {
        "dataset": DATASET_NAME,
        "note_count": len(receipts),
        "claim_count": total_claims,
        "totals": totals,
        "subjects": subjects,
        "files": {
            name: _sha256(content)
            for name, content in sorted(file_contents.items())
        },
    }
    return json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def package(receipts):
    normalized = [normalize_receipt(r) for r in receipts]
    outputs = {
        "research_notes.jsonl": build_jsonl(normalized),
        "claims.csv": build_claims_csv(normalized),
        "README.md": build_dataset_card(normalized),
    }
    outputs["manifest.json"] = build_manifest(normalized, outputs)
    return outputs


def verify_dataset(jsonl_text, csv_text):
    errors = []
    rows = []
    for line_number, line in enumerate(jsonl_text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            errors.append(f"jsonl line {line_number}: invalid JSON: {exc.msg}")
    reader = csv.DictReader(io.StringIO(csv_text))
    expected_header = ["subject", "claim_id", "label", "text", "source_url", "receipt_hash"]
    if reader.fieldnames != expected_header:
        errors.append(f"csv header mismatch: {reader.fieldnames}")
    claims = list(reader)
    for row in rows:
        for field in ("subject", "thesis", "claim_count", "counts", "sources", "receipt_hash"):
            if field not in row:
                errors.append(f"jsonl row missing {field}: {row}")
        counts = row.get("counts") or {}
        if sum(counts.values()) != row.get("claim_count"):
            errors.append(f"counts do not sum to claim_count for {row.get('subject')}")
        for source in row.get("sources") or []:
            if not source.startswith("https://"):
                errors.append(f"non-https source for {row.get('subject')}: {source}")
    by_subject = {}
    for claim in claims:
        by_subject.setdefault(claim["subject"], []).append(claim)
        if claim["label"] not in ALLOWED_LABELS:
            errors.append(f"bad label {claim['label']} for {claim['subject']}")
        if claim["label"] in ("FACT", "DERIVED") and not claim["source_url"]:
            errors.append(f"{claim['label']} claim without source: {claim['subject']} {claim['claim_id']}")
        if claim["source_url"] and not claim["source_url"].startswith("https://"):
            errors.append(f"non-https claim source: {claim['source_url']}")
    for row in rows:
        subject_claims = by_subject.get(row.get("subject"), [])
        if len(subject_claims) != row.get("claim_count"):
            errors.append(f"csv row count != jsonl claim_count for {row.get('subject')}")
        for claim in subject_claims:
            if claim["receipt_hash"] != row.get("receipt_hash"):
                errors.append(f"receipt hash mismatch for {row.get('subject')} {claim['claim_id']}")
        label_counts = dict(Counter((c["label"].lower() for c in subject_claims)))
        for key in ("fact", "derived", "unknown"):
            if label_counts.get(key, 0) != (row.get("counts") or {}).get(key, 0):
                errors.append(f"label count mismatch ({key}) for {row.get('subject')}")
    if sum(r.get("claim_count", 0) for r in rows) != len(claims):
        errors.append("total jsonl claim_count != csv rows")
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description="Package research receipt JSONs into dataset files.")
    parser.add_argument("inputs", nargs="+", help="Receipt JSON files, or a JSON list file.")
    parser.add_argument("--out", required=True, help="Output directory.")
    args = parser.parse_args(argv)
    receipts = []
    for path in args.inputs:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(data, list):
            receipts.extend(data)
        else:
            receipts.append(data)
    outputs = package(receipts)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, content in outputs.items():
        (out_dir / name).write_text(content, encoding="utf-8")
    print(f"wrote {len(outputs)} files for {len(receipts)} receipts to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
