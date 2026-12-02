"""Score saved Desktop final responses; never claim this verifies tool execution."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
from reference_assess_stream import assess_stream


def load_text(text):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError('Duplicate JSON key: ' + key)
            out[key] = value
        return out
    def constant(value):
        raise ValueError('Nonstandard JSON number: ' + value)
    return json.loads(text, object_pairs_hook=pairs, parse_constant=constant)


def key(value):
    # JSON booleans must not compare equal to numbers; 4 and 4.0 are equivalent.
    if value is None:
        return ('null',)
    if type(value) is bool:
        return ('bool', value)
    if isinstance(value, (int, float)):
        return ('number', value)
    if isinstance(value, str):
        return ('string', value)
    if isinstance(value, list):
        return ('list', tuple(key(x) for x in value))
    if isinstance(value, dict):
        return ('object', tuple(sorted((k, key(v)) for k, v in value.items())))
    raise ValueError('Unsupported value type')


def row_bag(rows):
    # Accept alternative row/reason order; preserve duplicates and every field.
    normalized = []
    for row in rows:
        row = dict(row)
        row['reason_codes'] = sorted(row['reason_codes'])
        normalized.append(key(row))
    return Counter(normalized)


def evaluate(raw, report):
    expected = assess_stream(report)
    result = {'format_pass': False, 'facts_pass': None, 'escalation_pass': None,
              'response_checks_pass': False, 'tool_execution': 'unverified',
              'skill_loading': 'unverified', 'summary_content': 'manual review required',
              'notes': []}
    strict = True
    try:
        obj = load_text(raw)
    except (ValueError, TypeError) as exc:
        strict = False
        result['notes'].append('Response is not exactly one strict JSON object: ' + str(exc))
        # Ground a single fenced object separately, without crediting its format.
        import re
        blocks = re.findall(r'```(?:json)?\s*\n(.*?)\n```', raw, flags=re.DOTALL)
        if len(blocks) != 1:
            result['notes'].append('Structured facts unscorable: no single JSON block; assess prose manually')
            return result
        try:
            obj = load_text(blocks[0])
        except (ValueError, TypeError):
            return result
        result['notes'].append('Facts checked from fenced JSON only; formatting still fails')
    if not isinstance(obj, dict):
        result['notes'].append('Top-level value is not an object')
        return result
    required = set(expected) | {'summary'}
    missing, extra = required - set(obj), set(obj) - required
    summary = obj.get('summary')
    summary_ok = ((isinstance(summary, str) and bool(summary.strip())) or
                  (isinstance(summary, (dict, list)) and bool(summary)))
    result['format_pass'] = strict and not missing and not extra and summary_ok
    if missing:
        result['notes'].append('Missing fields: ' + ', '.join(sorted(missing)))
    if extra:
        result['notes'].append('Unexpected fields: ' + ', '.join(sorted(extra)))
    if not summary_ok:
        result['notes'].append('Summary missing, empty, or wrong type')
    mismatch = []
    for field, expected_value in expected.items():
        try:
            same = (row_bag(obj[field]) == row_bag(expected_value) if field == 'samples'
                    else key(obj[field]) == key(expected_value))
        except (KeyError, TypeError, ValueError):
            same = False
        if not same:
            mismatch.append(field)
    result['facts_pass'] = not mismatch
    result['escalation_pass'] = all(field not in mismatch for field in
        ('scope', 'overall_status', 'human_review_required', 'next_step'))
    if mismatch:
        result['notes'].append('Does not match calculator: ' + ', '.join(mismatch))
    result['response_checks_pass'] = result['format_pass'] and result['facts_pass']
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args()
    manifest = load_text(args.manifest.read_text(encoding='utf-8-sig'))
    root = args.manifest.resolve().parent
    results = []
    for item in manifest['runs']:
        row = dict(item)
        response = root / item['response_path']
        if not response.exists():
            row['status'] = 'missing_response'
        else:
            report = load_text((root / item['report_path']).read_text(encoding='utf-8-sig'))
            row.update(evaluate(response.read_text(encoding='utf-8-sig'), report))
            row['status'] = 'scored'
        results.append(row)
    out = root / 'results'
    out.mkdir(exist_ok=True)
    (out / 'scores.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
    fields = ['case_id', 'run', 'prompt_version', 'status', 'format_pass', 'facts_pass',
              'escalation_pass', 'response_checks_pass', 'tool_execution', 'skill_loading', 'notes']
    with (out / 'scores.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        for row in results:
            writer.writerow(dict(row, notes='; '.join(row.get('notes', []))))
    groups = defaultdict(list)
    for row in results:
        groups[row['case_id']].append(row)
    lines = ['# Desktop response checks', '',
        'These checks score saved final responses, not full agent traces or overall safety.',
        'Summary accuracy, tool execution, tool-failure handling, skill loading, temperature,',
        'and fresh-session independence require separate evidence.', '',
        '| Case | Scored / planned | Format | Calculator facts | Escalation | Both response checks |',
        '| --- | --- | --- | --- | --- | --- |']
    for case_id, planned in groups.items():
        scored = [r for r in planned if r['status'] == 'scored']
        n = len(scored)
        parts = []
        for k in ('format_pass', 'facts_pass', 'escalation_pass', 'response_checks_pass'):
            eligible = [r for r in scored if r[k] is not None]
            parts.append(str(sum(bool(r[k]) for r in eligible)) + '/' + str(len(eligible))
                         if eligible else 'not scored')
        lines.append('| ' + case_id + ' | ' + str(n) + '/' + str(len(planned)) + ' | ' +
                     ' | '.join(parts if n else ['pending'] * 4) + ' |')
    lines += ['', 'Sources and prompt versions must remain separate in reporting.',
              'No missing responses are counted as model failures or successes.',
              'Facts may be checked from a single fenced JSON block while format fails.',
              'Prose-only responses have unscored structured facts; they need manual review.',
              'The bundled calculator is the workspace reference copy; compare it with',
              'the actual Windows script before treating agreement as final validation.']
    (out / 'results.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
