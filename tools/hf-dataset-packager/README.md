# hf-dataset-packager

opportunity: none

Stdlib-only Python that packages research receipt JSONs into dataset files ready for a Hugging Face dataset (upload itself is a separate owner/publish step). Version 2 adds a release manifest and a dataset verifier.

## Use

~~~
python hf_dataset_packager.py receipts.json --out out/
python hf_dataset_packager.py receipt1.json receipt2.json --out out/
python build_dataset.py --out out/
~~~

Each input is one receipt object, or a JSON list of receipts. `build_dataset.py` rebuilds the bundled ElizaOS/MCP v1 sample dataset. Outputs:

- `out/research_notes.jsonl` - one row per receipt: subject, thesis, claim counts, source URLs, receipt hash.
- `out/claims.csv` - one row per claim: subject, claim_id, label (`FACT`/`DERIVED`/`UNKNOWN`), text, source URL, receipt hash.
- `out/README.md` - dataset-card text (files, use, untested limits).
- `out/manifest.json` - dataset name, note/claim totals, per-subject counts and receipt hashes, and the SHA-256 of each other generated file, so a release can be checked byte-for-byte.

Programmatic use: `from hf_dataset_packager import package, verify_dataset` - `package(receipts)` returns a dict of filename to content; `verify_dataset(jsonl_text, csv_text)` returns a list of error strings (empty means pass: JSONL parses, counts sum to claim_count, labels are FACT/DERIVED/UNKNOWN, FACT/DERIVED claims have HTTPS sources, and CSV rows match JSONL counts and receipt hashes per subject). `build_dataset.py` refuses to write output when verification fails.

Self-test (no arguments, offline, fixtures embedded in `self_test.py`):

~~~
python self_test.py
~~~

## Untested / limits

- Real repository receipt files were not present in the isolated run; the self-test uses two embedded fixture receipts modelled on the ElizaOS and MCP receipts, so the real schema (field names, hash scheme) is unconfirmed.
- The v1 sample covers the 5-claim fixture subset only: the full published MCP receipt counts (fact 11, derived 0, unknown 3) are recorded in the dataset card, but its individual claim texts and the ElizaOS receipt counts could not be confirmed, so regenerate from real receipt JSON before any release.
- Receipt-hash handling: an existing `hash`/`receipt_hash` is preserved; otherwise a `sha256:` digest of canonical JSON is computed, which will not match any external hash scheme.
- Claim/source field aliases are best-effort. The verifier checks internal consistency only; it does not validate claims against their sources, and no Hugging Face upload, network, or publishing is performed.
