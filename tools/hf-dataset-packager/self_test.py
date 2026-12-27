"""Standalone self-test: imports the tool and checks emitted dataset files."""
import csv
import hashlib
import io
import json
from pathlib import Path

import build_dataset
import hf_dataset_packager as tool

RECEIPTS = build_dataset.RECEIPTS


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def run():
    outputs = tool.package(RECEIPTS)
    check(set(outputs) == {"research_notes.jsonl", "claims.csv", "README.md", "manifest.json"}, "unexpected output files")
    rows = [json.loads(line) for line in outputs["research_notes.jsonl"].splitlines() if line.strip()]
    check(len(rows) == 2, "expected 2 jsonl rows")
    check(rows[0]["subject"] == "ElizaOS", "first subject mismatch")
    check(rows[0]["counts"] == {"fact": 1, "derived": 1, "unknown": 1}, "ElizaOS counts mismatch")
    check(rows[1]["counts"] == {"fact": 1, "derived": 0, "unknown": 1}, "MCP counts mismatch")
    check(rows[0]["receipt_hash"].startswith("0x61e9"), "receipt hash not preserved")
    check(rows[1]["receipt_hash"] == build_dataset.PUBLISHED_MCP_HASH, "published MCP hash mismatch")
    check(build_dataset.PUBLISHED_MCP_COUNTS == {"fact": 11, "derived": 0, "unknown": 3}, "published MCP counts changed")
    reader = csv.DictReader(io.StringIO(outputs["claims.csv"]))
    claims = list(reader)
    check(reader.fieldnames == ["subject", "claim_id", "label", "text", "source_url", "receipt_hash"], "csv header mismatch")
    check(len(claims) == 5, "expected 5 claim rows")
    check(claims[0]["label"] == "FACT" and claims[0]["source_url"], "first claim mismatch")
    check(claims[2]["label"] == "UNKNOWN" and claims[2]["source_url"] == "", "unknown claim should allow empty source")
    for claim in claims:
        check(claim["label"] in ("FACT", "DERIVED", "UNKNOWN"), "bad label " + claim["label"])
        if claim["source_url"]:
            check(claim["source_url"].startswith("https://"), "source is not https")
    card = outputs["README.md"]
    check("Research Notes Dataset" in card and "ElizaOS" in card and "MCP" in card, "dataset card missing subjects")
    check("Untested" in card, "dataset card must state untested limits")
    check("manifest.json" in card, "dataset card missing manifest mention")
    again = tool.package(RECEIPTS)
    check(again == outputs, "packaging is not deterministic")
    hashed = tool.normalize_receipt({"subject": "NoHash", "claims": []})
    check(hashed["receipt_hash"].startswith("sha256:"), "hash fallback missing")
    # Manifest: totals, subjects and per-file hashes.
    manifest = json.loads(outputs["manifest.json"])
    check(manifest["dataset"] == "research-notes-v1", "manifest dataset name mismatch")
    check(manifest["note_count"] == 2 and manifest["claim_count"] == 5, "manifest totals mismatch")
    check(manifest["totals"] == {"fact": 2, "derived": 1, "unknown": 2}, "manifest label totals mismatch")
    check([s["subject"] for s in manifest["subjects"]] == ["ElizaOS", "Model Context Protocol (MCP)"], "manifest subjects mismatch")
    check(set(manifest["files"]) == {"research_notes.jsonl", "claims.csv", "README.md"}, "manifest file set mismatch")
    for name, digest in manifest["files"].items():
        check(hashlib.sha256(outputs[name].encode("utf-8")).hexdigest() == digest, "manifest hash mismatch for " + name)
    # verify_dataset: good input passes, corrupted inputs fail.
    check(tool.verify_dataset(outputs["research_notes.jsonl"], outputs["claims.csv"]) == [], "verify_dataset should pass on good output")
    broken_csv = outputs["claims.csv"].replace("FACT", "GUESS", 1)
    check(tool.verify_dataset(outputs["research_notes.jsonl"], broken_csv), "verify_dataset should reject bad label")
    broken_csv2 = outputs["claims.csv"].replace("https://", "http://", 1)
    check(tool.verify_dataset(outputs["research_notes.jsonl"], broken_csv2), "verify_dataset should reject non-https source")
    broken_jsonl = outputs["research_notes.jsonl"].replace('"fact": 1', '"fact": 9', 1)
    check(tool.verify_dataset(broken_jsonl, outputs["claims.csv"]), "verify_dataset should reject count sum mismatch")
    check(tool.verify_dataset("{not json}\n", outputs["claims.csv"]), "verify_dataset should reject invalid JSON")
    check(tool.verify_dataset(outputs["research_notes.jsonl"], "wrong,header\n"), "verify_dataset should reject bad header")
    # On-disk v1 dataset files in this folder must match the builder output.
    disk_rows = [json.loads(line) for line in Path("research_notes.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    check(disk_rows == rows, "research_notes.jsonl on disk differs from builder output")
    disk_claims = list(csv.DictReader(io.StringIO(Path("claims.csv").read_text(encoding="utf-8"))))
    check(disk_claims == claims, "claims.csv on disk differs from builder output")
    check(sum(r["claim_count"] for r in disk_rows) == len(disk_claims), "jsonl claim_count total != csv rows")
    for row in disk_rows:
        check(sum(row["counts"].values()) == row["claim_count"], "counts do not sum to claim_count")
        check(row["sources"] and all(s.startswith("https://") for s in row["sources"]), "jsonl sources missing/not https")
    check(tool.verify_dataset(Path("research_notes.jsonl").read_text(encoding="utf-8"), Path("claims.csv").read_text(encoding="utf-8")) == [], "on-disk dataset should verify clean")
    built = build_dataset.build()
    check(set(built) == {"research_notes.jsonl", "claims.csv", "README.md", "manifest.json"}, "build_dataset output set mismatch")
    check("Untested" in built["README.md"] and "Hugging Face upload is untested" in built["README.md"], "dataset card missing untested/HF note")
    check(build_dataset.PUBLISHED_MCP_HASH in built["README.md"], "dataset card missing published MCP hash")
    check(tool.verify_dataset(built["research_notes.jsonl"], built["claims.csv"]) == [], "build_dataset output should verify clean")
    built_manifest = json.loads(built["manifest.json"])
    check(built_manifest["claim_count"] == 5 and built_manifest["totals"] == {"fact": 2, "derived": 1, "unknown": 2}, "built manifest mismatch")
    print("self-test: all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
