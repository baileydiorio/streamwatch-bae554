# StreamWatch evaluation tools

The `reports/` folder contains ten synthetic inputs. The `eval/` folder contains the calculator reference, response checker, export auditor, and their tests. Run the two test scripts from the repository root using Python.

Full chat exports, selected-answer files, score files, and detailed audit outputs are retained privately. Complete audit reproduction requires your private source-export ZIP:

```powershell
python eval/desktop/eval/audit_exports.py C:/path/to/private/source_exports.zip
```

The root README contains the project report and its limitations. Model configuration and peer-testing details remain to be supplied.
