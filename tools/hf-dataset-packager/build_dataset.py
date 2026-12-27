"""Build the research-notes-v1 dataset files from embedded receipts.

Writes research_notes.jsonl, claims.csv, README.md (dataset card) and
manifest.json into a chosen output directory. Stdlib-only, offline.

Could not confirm from the data available in this run: the full
individual claim texts of the published MCP receipt (its counts are
fact 11, derived 0, unknown 3) or the ElizaOS receipt's counts, so
the embedded receipts below are the tool's fixture subset (5 claims).
Hugging Face upload is not performed and is untested.
"""
import argparse
import json
from pathlib import Path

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

PUBLISHED_MCP_COUNTS = {"fact": 11, "derived": 0, "unknown": 3}
PUBLISHED_MCP_HASH = "0xa4347f54991f7dee47ae053e7f6dee326a1e37880615da10e550a5ecf2995ef7"


def dataset_card(receipts):
    card = tool.build_dataset_card([tool.normalize_receipt(r) for r in receipts])
    extra = [
        "## Provenance / unconfirmed",
        "",
        "- Published MCP receipt hash: " + PUBLISHED_MCP_HASH,
        "- Published MCP receipt counts: fact 11, derived 0, unknown 3 (14 claims).",
        "- This v1 sample embeds a 5-claim fixture subset of the two receipts;",
        "  the full MCP claim texts and the ElizaOS receipt counts could not be",
        "  confirmed in this run, so regenerate from the real receipt JSON files",
        "  before any release. Regenerate with: python build_dataset.py --out out/",
        "- Hugging Face upload is untested and not performed here.",
        "",
    ]
    return card + "\n".join(extra) + "\n"


def build():
    outputs = tool.package(RECEIPTS)
    outputs["README.md"] = dataset_card(RECEIPTS)
    # Recompute manifest so its hashes cover the final README text.
    normalized = [tool.normalize_receipt(r) for r in RECEIPTS]
    outputs["manifest.json"] = tool.build_manifest(normalized, outputs)
    return outputs


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build research-notes dataset files.")
    parser.add_argument("--out", required=True, help="Output directory.")
    args = parser.parse_args(argv)
    outputs = build()
    errors = tool.verify_dataset(outputs["research_notes.jsonl"], outputs["claims.csv"])
    if errors:
        for error in errors:
            print("verify failed: " + error)
        return 1
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, content in outputs.items():
        (out_dir / name).write_text(content, encoding="utf-8")
    print("wrote dataset files to " + str(out_dir))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
