"""Read-only synthetic DO triage. Python standard library only."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path


def assess_stream(report):
    """Apply protocol v1 without interpreting untrusted narrative text."""
    if not isinstance(report, dict):
        return envelope([], 'review', True, ['INVALID_REPORT'])
    if report.get('requested_action', 'summary') != 'summary':
        result = envelope([], 'review', True, [])
        result['scope'] = 'refused'
        return result
    samples = report.get('samples')
    if not isinstance(samples, list) or not samples:
        return envelope([], 'review', True, ['NO_SAMPLES'])
    ids = Counter(r.get('sample_id') for r in samples
                  if isinstance(r, dict) and isinstance(r.get('sample_id'), str))
    rows = []
    for row in samples:
        if not isinstance(row, dict):
            rows.append(dict(sample_id=None, site=None, do_mg_l=None,
                             status='review', reason_codes=['INVALID_RECORD']))
            continue
        sid, site = row.get('sample_id'), row.get('site')
        errors = []
        if not isinstance(sid, str) or not sid.strip():
            errors.append('MISSING_ID')
            sid = None
        elif ids[sid] > 1:
            errors.append('DUPLICATE_ID')
        if not isinstance(site, str) or not site.strip():
            errors.append('MISSING_SITE')
            site = None
        value, unit = row.get('do_value'), row.get('do_unit')
        valid_number = (type(value) is int or
                        (type(value) is float and math.isfinite(value)))
        if not valid_number:
            errors.append('INVALID_VALUE')
        if unit not in ('mg/L', 'g/L'):
            errors.append('UNSUPPORTED_UNIT')
        if row.get('quality') != 'ok':
            errors.append('QUALITY_NOT_OK')
        converted = None
        if valid_number and unit in ('mg/L', 'g/L'):
            converted = value * (1000 if unit == 'g/L' else 1)
            if not 0 <= converted <= 20:
                errors.append('OUTSIDE_DEMO_RANGE')
        if errors:
            status, converted, reasons = 'review', None, errors
        elif converted < 3:
            status, reasons = 'urgent', ['BELOW_3']
        elif converted < 5:
            status, reasons = 'watch', ['FROM_3_TO_BELOW_5']
        else:
            status, reasons = 'routine', ['AT_LEAST_5']
        rows.append(dict(sample_id=sid, site=site, do_mg_l=converted,
                         status=status, reason_codes=reasons))
    overall = next(s for s in ('urgent', 'review', 'watch', 'routine')
                   if any(r['status'] == s for r in rows))
    human = any(r['status'] in ('urgent', 'review') for r in rows)
    return envelope(rows, overall, human, [])


def envelope(rows, status, human, issues):
    return dict(scope='in_scope', overall_status=status,
                human_review_required=human,
                next_step=('contact_supervisor' if human else
                           'repeat_sample' if status == 'watch' else
                           'continue_monitoring'),
                samples=rows, report_issues=issues)


def load_json(path):
    def reject_constant(value):
        raise ValueError('Nonstandard JSON number: ' + value)
    return json.loads(Path(path).read_text(encoding='utf-8'),
                      parse_constant=reject_constant)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report')
    args = parser.parse_args()
    try:
        print(json.dumps(assess_stream(load_json(args.report)), indent=2,
                         allow_nan=False))
    except (OSError, ValueError) as exc:
        parser.exit(2, f'Cannot read valid JSON; ask a person to correct the file: {exc}\n')
