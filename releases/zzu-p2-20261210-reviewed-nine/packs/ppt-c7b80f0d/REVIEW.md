# Finalizing an actual run

Read the actual output contract and resolve all field names and types. Use a fresh output directory. The build commands first write a partial result. They export real PDF/PNG previews when the installed LibreOffice / Poppler tools are available. If you use another Office renderer, export the delivered PPTX as PDF and export each rendered slide to PNG under the output directory. Preserve the existing slide size. Record renderer name/version and actual filenames.

Look at each page, verify each slide against its cited sources and record a concrete observation for both. Edit the build plan and rebuild if a check fails. Record any unresolved issue and retain incomplete status. For a structurally sound deck and a contract compatible with the common fields, prepare a review JSON with:

- `deck_sha256`, `pdf_sha256` from the actual delivered files; calculate with `sha256sum` or Python hashlib.
- `pdf` (relative PDF filename), `renderer` (actual tool/version), `unresolved` (list).
- `pages` ordered by slide number, each with `slide` (one-based), `preview` (real PNG filename), `visual_observation` and `source_observation` from your inspection.
- Open each slide's `numeric_checks` in claim_source.json. For each "editorial review required" statement, add a `numeric_review` entry on the corresponding review page with its exact `field`, `text`, one-based `evidence_index` and `explanation` describing what you verified against the paper (group, value, unit, denominator or figure identifier). Use evidence_indices to list all cited inputs for a derivation. Finalization checks that every pending statement has the required cited observations. The reviewer establishes its scientific validity.
- Optional `contract_values` for additional original contract fields. Supply actual values and correct types. The helper refuses changes to status, identifiers, editable/export paths and audit evidence.

Run `python3 finalize.py --case /input/case.json --out /app/output --review /app/work/review.json`. It checks the source deck's audited hash, PDF page count, review coverage and PNGs, and writes review.json and result.json. The supplied observations constitute your editorial judgment. File checks cannot judge the paper's science. For an incompatible schema or manually edited deck, perform the equivalent real checks, record the differences and validate the original field types before reporting a final status. For an unresolved issue, preserve partial results, evidence, and an explanatory status.
