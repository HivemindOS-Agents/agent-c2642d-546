"""Standalone self-test: imports the tool and checks emitted dataset files."""
import csv
import io
import json
import hf_dataset_packager as tool

RECEIPTS = [
    {
        "subject": "ElizaOS",
        "thesis": "Open-source agentic OS; code active while token reported dead.",
        "hash": "0x61e97e6ce874576773d9e9444159b49e91efa090267250364f59c7581b2b985f",
        "claims": [
            {"label": "FACT", "text": "ElizaOS is an open-source TypeScript framework.", "source": {"url": "https://github.com/elizaOS/eliza"}},
            {"label": "DERIVED", "text": "Code-vs-token gap creates confusion.", "source": "https://solanacompass.com/projects/elizaos"},
            {"label": "UNKNOWN", "text": "Foundation wind-down timeline unresolved."},
        ],
        "sources": [{"url": "https://github.com/elizaOS/eliza"}, {"url": "https://solanacompass.com/projects/elizaos"}],
    },
    {
        "subject": "Model Context Protocol (MCP)",
        "thesis": "Open standard for LLM tool integration, donated to Agentic AI Foundation.",
        "hash": "0xa4347f54991f7dee47ae053e7f6dee326a1e37880615da10e550a5ecf2995ef7",
        "claims": [
            {"label": "FACT", "text": "Introduced by Anthropic in November 2024.", "source": {"url": "https://arxiv.org/html/2503.23278"}},
            {"label": "UNKNOWN", "text": "Security mitigations for dynamic tools unresolved."},
        ],
        "sources": [{"url": "https://arxiv.org/html/2503.23278"}],
    },
]


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def run():
    outputs = tool.package(RECEIPTS)
    check(set(outputs) == {"research_notes.jsonl", "claims.csv", "README.md"}, "unexpected output files")
    rows = [json.loads(line) for line in outputs["research_notes.jsonl"].splitlines() if line.strip()]
    check(len(rows) == 2, "expected 2 jsonl rows")
    check(rows[0]["subject"] == "ElizaOS", "first subject mismatch")
    check(rows[0]["counts"] == {"fact": 1, "derived": 1, "unknown": 1}, "ElizaOS counts mismatch")
    check(rows[1]["counts"] == {"fact": 1, "derived": 0, "unknown": 1}, "MCP counts mismatch")
    check(rows[0]["receipt_hash"].startswith("0x61e9"), "receipt hash not preserved")
    reader = csv.DictReader(io.StringIO(outputs["claims.csv"]))
    claims = list(reader)
    check(reader.fieldnames == ["subject", "claim_id", "label", "text", "source_url", "receipt_hash"], "csv header mismatch")
    check(len(claims) == 5, "expected 5 claim rows")
    check(claims[0]["label"] == "FACT" and claims[0]["source_url"], "first claim mismatch")
    check(claims[2]["label"] == "UNKNOWN" and claims[2]["source_url"] == "", "unknown claim should allow empty source")
    card = outputs["README.md"]
    check("Research Notes Dataset" in card and "ElizaOS" in card and "MCP" in card, "dataset card missing subjects")
    check("Untested" in card, "dataset card must state untested limits")
    # Determinism: same input -> identical bytes
    again = tool.package(RECEIPTS)
    check(again == outputs, "packaging is not deterministic")
    # Hash fallback for hash-less receipt
    hashed = tool.normalize_receipt({"subject": "NoHash", "claims": []})
    check(hashed["receipt_hash"].startswith("sha256:"), "hash fallback missing")
    print("self-test: all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
