# Synthetic example

Create a synthetic source deck and target template in a new directory, enumerate both and adapt one page.

```sh
python3 demo.py /tmp/adapt-example
python3 run.py inspect /tmp/adapt-example/starting.pptx /tmp/adapt-example/template.pptx /tmp/adapt-example/inventory.json
python3 run.py adapt --case /tmp/adapt-example/case.json --plan /tmp/adapt-example/plan.json --out /tmp/adapt-example/out
```

The example output contains editable text, the original note and a transfer ledger with a source slide/shape, target slot and persisted value for both mapped shapes. Examples describe synthetic data only.

The plan contains `source`, `template` relative to the directory containing case.json and an ordered `slides` array. Each entry has `source_slide` (one-based), `master` and `layout` (zero-based target indices), `evidence` (actual source locators) and `assign`. Each assignment has a source `shape` ID and a target placeholder `idx`, or a documented `skip` reason. Meaningful omissions keep the audit incomplete. The inventory enumerates all masters and shape IDs; slot types and shape extents should be checked visually.

Tables transfer as editable PowerPoint tables, ordinary categorical charts as native charts, and photos retain their original bytes and proportions. Recheck axis styling, sort order, data formatting and contrasts on the rendered page. Unusual, merged, cropped or annotated elements may need a native-preservation operation.
