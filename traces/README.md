# Redacted assessment evidence

The owner approved publication of reviewed, redacted assessment traces. Private originals remain separate and were not uploaded to GitHub.

- 30 original evaluation exports are in this folder as `case*_run*.redacted.json`.
- `peer_testing/` contains 3 original peer exports and 5 unique owner-run directed follow-ups.
- `trace_manifest.json` records original SHA-256 hashes, groups, message counts, and replaced context slots.
- The initially mislabeled directed Run 2 duplicated Run 1 and is excluded; the distinct replacement export is named `peer_refusal_afterfix_directed_run2_correct_export.redacted.json`.

Personal user paths/names, email addresses, credential patterns, and session/call identifiers were redacted or pseudonymized. Unrelated compaction context, reasoning fields, duplicate display/API representations, and auxiliary metadata were omitted. Message slots and zero-based source indices were retained, including error and corrective-feedback turns. These are transformed copies, not byte-identical originals. Assessment measurements, status fields, and reason codes were preserved.

The original 30-file evaluation has 29 distinct sessions because Case 9 exports overlap. The public redacted copies reproduce the original 3/30 format passes, 19/23 scorable fact passes, and 2/30 combined passes. These are selected-response checks, not independent-trial or full-workflow success rates. Supplemental follow-ups are not pooled into those denominators.

From the repository root:

```powershell
python eval/desktop/eval/audit_public_traces.py
```

The runner uses the existing auditor on temporary renamed copies and writes results to `eval/public_trace_audit/`. Its notice explains the legacy `original_trace_*` output filenames. Exported code is parsed as data and never executed. No model calls are made.

The completed peer form remains private. The human tester used AI-generated cases unchanged; later owner follow-ups explicitly named the skill. These are disclosed limitations, not independently authored peer cases or a controlled prompt comparison.
