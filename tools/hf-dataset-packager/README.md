# hf-dataset-packager

opportunity: none

Stdlib-only Python that packages research receipt JSONs into dataset files ready for a Hugging Face dataset (upload itself is a separate owner/publish step).

## Use

```sh
python hf_dataset_packager.py receipts.json --out out/
python hf_dataset_packager.py receipt1.json receipt2.json --out out/
```

Each input is one receipt object, or a JSON list of receipts. Outputs:

- `out/research_notes.jsonl` — one row per receipt: subject, thesis, claim counts, source URLs, receipt hash.
- `out/claims.csv` — one row per claim: subject, claim_id, label (`FACT`/`DERIVED`/`UNKNOWN`), text, source URL, receipt hash.
- `out/README.md` — dataset-card text (files, use, untested limits).

Programmatic use: `from hf_dataset_packager import package` then `package(receipts)` returns a dict of filename to content.

Self-test (no arguments, offline, fixtures embedded in `self_test.py`):

```sh
python self_test.py
```

## Untested / limits

- Real repository receipt files were not present in the isolated run; the self-test uses two embedded fixture receipts modelled on the ElizaOS and MCP receipts, so the real schema (field names, hash scheme) is unconfirmed.
- Receipt-hash handling: an existing `hash`/`receipt_hash` is preserved; otherwise a `sha256:` digest of canonical JSON is computed, which will not match any external hash scheme.
- Claim/source field aliases are best-effort. No Hugging Face upload, network, or publishing is performed.
