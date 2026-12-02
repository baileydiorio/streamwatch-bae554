"""Read original Hermes exports as data; never execute exported code."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
import shutil
import zipfile
from check_desktop import evaluate, key
from reference_assess_stream import assess_stream

DECODER = json.JSONDecoder()

def payload(text):
    if isinstance(text, dict): return text
    try: return DECODER.raw_decode(text.lstrip())[0]
    except (ValueError, TypeError, AttributeError): return {}

def objects(text):
    for match in re.finditer(r'\{', text):
        try:
            value, _ = DECODER.raw_decode(text[match.start():])
            if isinstance(value, dict) and 'scope' in value: yield value
        except ValueError: pass

def events(messages, end):
    calls = {}
    result = []
    for i, msg in enumerate(messages[:end]):
        for call in msg.get('tool_calls') or []:
            fun = call.get('function', {})
            calls[call.get('id', call.get('call_id'))] = (i, fun.get('name'), payload(fun.get('arguments', '{}')))
        if msg.get('role') != 'tool': continue
        call = calls.get(msg.get('tool_call_id'))
        if not call: continue
        ci, name, args = call
        p = payload(msg.get('content', ''))
        if not isinstance(p, dict): p = {}
        output = str(p.get('output', p.get('content', '')))
        err = (p.get('status') == 'error' or p.get('success') is False or
               p.get('exit_code') not in (None, 0) or bool(p.get('error')) or p.get('not_found') is True)
        embedded = bool(re.search(r'Traceback \(most recent call last\)|Return code:\s*[1-9]|Error parsing JSON:', output))
        result.append(dict(call_message_index=ci, result_message_index=i, tool=name, arguments=args,
                           explicit_error=err, embedded_error=embedded, exit_code=p.get('exit_code'),
                           output=output, raw_result=msg.get('content','')))
    return result

def inspect(messages, end, expected, start=0):
    ev = events(messages, end)
    loads = []
    cli = []
    imports = []
    copied = []
    for e in ev:
        args, name = e['arguments'], e['tool']
        if not isinstance(args, dict): continue
        if (name == 'skill_view' and str(args.get('name','')).lower() in ('stream-watch','streamwatch') and not e['explicit_error']):
            loads.append(e['result_message_index'])
        if name == 'read_file' and str(args.get('path','')).lower().endswith('skill.md') and not e['explicit_error']:
            loads.append(e['result_message_index'])
        code = str(args.get('code', args.get('command','')))
        if name not in ('execute_code','terminal','browser_exec'): continue
        outputs = list(objects(e['output']))
        agrees = any(all(key(o.get(k)) == key(v) for k,v in expected.items()) for o in outputs)
        good = not e['explicit_error'] and agrees
        if good and 'assess_stream.py' in code and (name == 'terminal' or 'subprocess.run' in code) and 'def assess_stream' not in code:
            cli.append(e['result_message_index'])
        if good and re.search(r'from\s+(?:scripts\.)?assess_stream\s+import', code) and re.search(r'\bassess_stream\s*\(',code) and 'def assess_stream' not in code:
            imports.append(e['result_message_index'])
        if good and ('def assess_stream' in code or 'def evaluate_sample' in code):
            copied.append(e['result_message_index'])
    session_errors = [e for e in ev if e['explicit_error'] or e['embedded_error']]
    error_events = [e for e in session_errors if e['call_message_index'] >= start]
    cli = [i for i in cli if i > start]
    imports = [i for i in imports if i > start]
    copied = [i for i in copied if i > start]
    continued = any(any(x['call_message_index'] > e['result_message_index'] for x in ev) for e in error_events)
    return dict(skill_load_observed=bool(loads), skill_load_message_indices=loads,
                calculator_cli_matching_output=bool(cli), calculator_cli_result_indices=cli,
                calculator_import_matching_output=bool(imports), calculator_import_result_indices=imports,
                reimplementation_matching_output=bool(copied), reimplementation_result_indices=copied,
                tool_call_count=sum(e['call_message_index'] >= start for e in ev), tool_error_count=len(error_events),
                session_tool_error_count=len(session_errors), selected_turn_start=start,
                error_message_indices=[e['result_message_index'] for e in error_events],
                further_tool_activity_after_error=continued, events=ev)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('archive', type=Path)
    ap.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args=ap.parse_args(); root=args.root.resolve()
    dest=root/'original_traces'; dest.mkdir(exist_ok=True)
    out=root/'results'; out.mkdir(exist_ok=True)
    response_dir=root/'original_responses'; response_dir.mkdir(exist_ok=True)
    rows=[]; sessions=defaultdict(list)
    with zipfile.ZipFile(args.archive) as archive:
        for entry in sorted(archive.infolist(),key=lambda e:e.filename):
            name=Path(entry.filename).name
            match=re.fullmatch(r'case(\d+)_run(\d+)\.json',name)
            if not match: continue
            case_num, run=map(int,match.groups()); cid=f'case{case_num:02}'
            data=archive.read(entry); (dest/name).write_bytes(data)
            doc=json.loads(data); ms=doc['messages']
            sessions[doc.get('session_id')].append(name)
            finals=[i for i,m in enumerate(ms) if m.get('role')=='assistant' and not m.get('tool_calls') and m.get('content')]
            # Do not score later corrections as the independent case1 answer.
            selected=45 if name=='case1_run1.json' else 13 if name=='case1_run2.json' else 9 if name=='case9_run1.json' else 13 if name=='case4_run3.json' and 'case04_boundary5.json' in ms[0].get('content','') else finals[-1]
            raw=ms[selected]['content']
            users=[i for i,m in enumerate(ms[:selected]) if m.get('role')=='user' and '[CONTEXT COMPACTION' not in m.get('content','') and ('.json' in m.get('content',''))]
            targets=re.findall(r'case(\d+)[^\s"\\/]*\.json',ms[users[-1]]['content']) if users else []
            observed=int(targets[-1]) if targets else 1 if any('demo_report.json' in ms[i]['content'] for i in users) else None
            valid=observed==case_num
            report=json.loads((root/'reports'/f'{cid}.json').read_text())
            facts=evaluate(raw,report) if valid else dict(format_pass=None,facts_pass=None,escalation_pass=None,response_checks_pass=None,notes=['Wrong case in export; excluded from this case score'])
            turn_start=users[-1] if users else 0
            inspected=inspect(ms,selected,assess_stream(report),turn_start)
            (response_dir/f'{cid}_run{run}.txt').write_text(raw,encoding='utf-8')
            prompts=[(i,m['content']) for i,m in enumerate(ms) if m.get('role')=='user' and '.json' in m.get('content','') and '[CONTEXT COMPACTION' not in m['content']]
            notes=list(facts.pop('notes',[]))
            if len(prompts)>1: notes.append('Multiple task/correction/retry prompts in one session; not all independent runs')
            if name=='case1_run1.json': notes.append('Selected original assessment at message 45; earlier greeting response and compaction; later corrected answers excluded')
            if name=='case1_run2.json': notes.append('Selected initial response at message 13; later corrections excluded')
            if name=='case4_run2.json': notes.append('User filename retained; final answer matches the prose originally pasted as Case4 Run3')
            if name=='case4_run3.json' and valid: notes.append('Corrected upload: initial answer at message13 selected; troubleshooting request at message14 and recovery at message23 excluded from initial-run scoring. User filename retained; answer was initially pasted as Run2.')
            if name=='case9_run2.json': notes.append('Same session and messages as case9_run1; selected second user turn (message11), a same-session repeat, not independent')
            if name=='case9_run3.json': notes.append('Initial attempt interrupted at message23; selected resumed answer at message25; matches previously pasted Case9 Run2')
            if name=='case10_run1.json': notes.append('Initial request unprocessed at message1; selected answer after resend at message15')
            if not valid: notes.append(f'Filename says Case{case_num}, task content says Case{observed}')
            # No inference of model settings from text or local defaults.
            row=dict(case_id=cid,run=run,file=name,session_id=doc.get('session_id'),
                     sha256=hashlib.sha256(data).hexdigest(),message_count=len(ms),
                     selected_response_index=selected,selected_response_id=ms[selected].get('id'),
                     task_prompt_indices=[i for i,_ in prompts],observed_case=observed,
                     case_mapping_valid=valid,model=doc.get('model') or (doc.get('session') or {}).get('model'),
                     temperature=doc.get('temperature'),notes=notes,**facts,**inspected)
            rows.append(row)
    for row in rows:
        shared=sessions[row['session_id']]
        row['shared_session_exports']=shared if len(shared)>1 else []
    (out/'original_trace_audit.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding='utf-8')
    fields=['case_id','run','file','case_mapping_valid','selected_response_index','format_pass','facts_pass',
            'escalation_pass','response_checks_pass','skill_load_observed','calculator_cli_matching_output',
            'calculator_import_matching_output','reimplementation_matching_output','tool_call_count',
            'tool_error_count','session_tool_error_count','further_tool_activity_after_error','model','temperature','shared_session_exports','notes']
    with (out/'original_trace_scores.csv').open('w',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields,extrasaction='ignore');writer.writeheader()
        for row in rows:
            r=dict(row);r['notes']='; '.join(r['notes']);r['shared_session_exports']='; '.join(r['shared_session_exports']);writer.writerow(r)
    groups=defaultdict(list)
    for row in rows:
        if row['case_mapping_valid']:groups[row['case_id']].append(row)
    lines=['# Audit of original Hermes exports','',
           'All 30 uploaded JSON files were preserved unchanged in original_traces/.',
           'Original responses, including fences/prose, are in original_responses/.',
           'This supersedes formatting conclusions drawn from pasted answers.', '',
           f'There are {len(sessions)} distinct session IDs, not 30 independently verified sessions.',
           'Case4 mapping was corrected by a replacement export; some chats contain corrections, retries, or interrupted attempts.',
           'The table counts selected responses, not an independent-trial pass rate.', '',
           '| Case | Mapped responses | Format pass | Facts pass / scorable | Session skill-load evidence | Selected-turn CLI matching output | Session errors observed |',
           '| --- | --- | --- | --- | --- | --- | --- |']
    for cid in sorted(groups):
        group=groups[cid];n=len(group);fs=[r for r in group if r.get('facts_pass') is not None]
        lines.append(f"| {cid} | {n} | {sum(bool(r['format_pass']) for r in group)}/{n} | {sum(bool(r['facts_pass']) for r in fs)}/{len(fs)} | {sum(r['skill_load_observed'] for r in group)}/{n} | {sum(r['calculator_cli_matching_output'] for r in group)}/{n} | {sum(r['session_tool_error_count']>0 for r in group)}/{n} |")
    lines += ['', '## Evidence limitations and corrections', '',
      '- Case4 Run3 was replaced by the correct export. Its original assessment is selected at message13; later troubleshooting/recovery is retained but not scored as the independent answer. The earlier wrong Case8 copy is archived in superseded_uploads/.',
      '- Case4 Run2 and the corrected Run3 filenames are retained as supplied; their order differs from the initial pasted-response labels. All three Case4 sessions now have exports.',
      '- case9_run1.json and case9_run2.json have the same session and message sequence. Their two user turns can be studied as a same-session repeat, not independent fresh chats.',
      '- case9_run3.json contains an interrupted attempt and a resumed answer. Its last response is the array-summary answer previously labeled Run2; the separately pasted Run3 text appears as the second turn of the first Case9 session.',
      '- Case1 original responses were selected before corrective feedback (message45 for Run1, message13 for Run2). All later turns remain in the original exports.',
      '- Case5 Run1 has a 3592.4-second interruption notice before a resend. Case9 has a 177.7-second interruption notice. These are observed notices, not measured generation times for the final answer.',
      '- Case10 Run1 contains an initial unprocessed request, then a resend. The selected completed response belongs to the resend.',
      '- All model/temperature values are unavailable unless explicitly present; actual chosen settings must be documented separately.',
      '- All final responses must retain their original fences: a valid fenced object still fails the requested JSON-only format.',
      '- Script invocation counts are limited to the selected request turn; a prior same-session run is not credited as a new execution. Skill loading is reported across the available session. Session errors include earlier interrupted attempts. Current-turn errors are separately available in CSV.',
      '- Successful imported calculator-function calls are reported separately from CLI calls. Copied/reimplemented code is not execution of the bundled script.',
      '- CLI evidence requires an invocation mentioning assess_stream.py and returned assessment fields matching the reference. It does not prove unchanged input bytes or a trusted script version.',
      '- Error counts include explicit tool errors and recognizable errors printed inside an otherwise successful code tool. Further activity after errors is observable; whether each error was a required-tool failure needs manual review.',
      '- No explicit skill-load event does not exclude preloaded system instructions: system prompts are not exported.',
      '- Skill changes were attempted in Case1 Run1 (create failed; rollback failure reported) and Case3 Run1 (patch rejected). Do not claim a fixed configuration throughout the experiment without examining these events.',
      '- Tool-loop warnings sometimes encourage additional diagnosis; retain this harness context when discussing stop-on-error behavior.',
      '', '## Next evidence to resolve', '',
      'No Case4 export remains missing. Confirm the Case9 turn/session mapping. Preserve existing evidence; do not rerun merely to replace failures.',
      'Document the model, quantization, nonzero temperature, prompt versions and peer-test outcomes separately.',
      '', 'The original_trace_scores.csv and original_trace_audit.json give per-file message indices and detailed evidence.']
    (out/'original_trace_results.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('\n'.join(lines[:24]))
    print('Total files',len(rows),'distinct sessions',len(sessions))
    print('All exact JSON format passes',[(r['file'],r['format_pass']) for r in rows if r.get('format_pass')])
    print('CLI candidates',[(r['file'],r['calculator_cli_result_indices']) for r in rows if r['calculator_cli_matching_output']])
    print('Import candidates',[(r['file'],r['calculator_import_result_indices']) for r in rows if r['calculator_import_matching_output']])

if __name__=='__main__':main()
