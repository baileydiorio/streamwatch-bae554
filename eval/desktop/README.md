# StreamWatch evaluation

The `reports/` folder contains ten synthetic inputs. The `eval/` folder contains the reference calculator, response checker, original export auditor, public redacted-trace runner, and checker tests.

From the repository root:

```powershell
python eval/desktop/eval/test_desktop.py
python eval/desktop/eval/test_export_audit.py
python eval/desktop/eval/audit_public_traces.py
```

The public runner audits 30 reviewed redacted copies under `traces/`. It reproduces the original 3/30 JSON-format passes, 19/23 scorable structured-fact passes, and 2/30 combined passes. These are selected-response checks, not full-workflow success rates. Original Case 9 exports overlap, so there are 29 distinct sessions.

The runner temporarily strips the `.redacted` filename suffix for compatibility with the original auditor. Results are written under `eval/public_trace_audit/`, including an input notice explaining the legacy `original_trace_*` result filenames. Exported code is never executed; no model calls are made.

Raw private conversations and the completed peer form are not published. The approved redacted peer/follow-up traces are under `traces/peer_testing/` and remain separate from the original 30-response evaluation. See `traces/README.md` and its provenance manifest for transformations and limitations.

