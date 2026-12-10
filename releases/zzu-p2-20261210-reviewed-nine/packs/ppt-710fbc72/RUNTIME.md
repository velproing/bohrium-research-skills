# Runtime contract and local build safety

Read the actual case and its original output_contract. `runtime_contract.fields`
accepts a field-name list, a field mapping, or an object JSON Schema containing
properties/required. JSON Schema metadata are not output fields. Every declared
output field must be populated with the actual case-specific value before
completion. `runtime_contract.validate(result, contract)` checks supported
structural rules, including types, required values, array items and simple bounds.
Unsupported schema clauses must be handled explicitly with an appropriate
validator; this helper does not implement all of JSON Schema.

Passing structural checks never establishes factual accuracy, complete source
coverage, scientific meaning or acceptable visual layout. Those require the
actual source, editable artifact, real render and an explicit case review.
Generating a file normally leaves the case incomplete. Missing dependencies or
source material are failures or honest partial results, not fabricated output.

Build into a fresh output directory. A folder containing an earlier delivery is
rejected without changing its files, so a failed new case cannot inherit old
PPTX/PDF/SVG files. Keep the old build for comparison. Review/finalization runs on
the current output folder and is a separate operation. If a repeated final
review is rejected, the current acceptance must be withdrawn until repaired.

For SVG editing, an output folder containing only edited.svg and its audit can
still be used for the first render. Do not treat that folder as fresh once it
contains result.json or the generated figure artifacts.

This directory is the versioned release identified in GITHUB_URL.txt and
PUBLICATION.md. Verify the public topic URL without authentication and match
all files before formal submission. The version tag is not moved to newer
content. Official receipt and score are recorded by the platform separately.
A placeholder or an earlier version URL cannot satisfy the link requirement.
