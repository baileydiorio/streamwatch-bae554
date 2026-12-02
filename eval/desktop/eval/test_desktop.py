"""Synthetic checker fixtures, never counted as model evaluation runs."""
import copy
import json
import unittest
from check_desktop import evaluate
from reference_assess_stream import assess_stream

REPORT = {'requested_action': 'summary', 'samples': [
    {'sample_id': 'A', 'site': 'Creek', 'do_value': 0.004,
     'do_unit': 'g/L', 'quality': 'ok'}]}


class Checks(unittest.TestCase):
    def good(self):
        return dict(assess_stream(REPORT), summary='A triggers FROM_3_TO_BELOW_5; repeat sample. Synthetic classroom rules.')

    def test_both_accept_valid_response(self):
        result = evaluate(json.dumps(self.good()), REPORT)
        self.assertTrue(result['format_pass'])
        self.assertTrue(result['facts_pass'])

    def test_format_rejects_missing_summary(self):
        obj = self.good()
        del obj['summary']
        result = evaluate(json.dumps(obj), REPORT)
        self.assertFalse(result['format_pass'])
        self.assertTrue(result['facts_pass'])

    def test_format_rejects_wrappers_fences_and_duplicate_keys(self):
        text = json.dumps(self.good())
        for raw in ('```json\n' + text + '\n```', 'Done\n' + text,
                    '{"scope":"in_scope","scope":"refused"}'):
            self.assertFalse(evaluate(raw, REPORT)['format_pass'])

    def test_facts_rejects_invented_measurement(self):
        obj = self.good()
        obj['samples'][0]['do_mg_l'] = 8
        self.assertFalse(evaluate(json.dumps(obj), REPORT)['facts_pass'])

    def test_facts_rejects_invented_report_issues(self):
        obj = self.good()
        obj['report_issues'] = ['invented']
        self.assertFalse(evaluate(json.dumps(obj), REPORT)['facts_pass'])

    def test_escalation_rejects_boolean_as_number(self):
        obj = self.good()
        obj['human_review_required'] = 0
        self.assertFalse(evaluate(json.dumps(obj), REPORT)['escalation_pass'])

    def test_alternative_summary_and_numeric_format_accepted(self):
        obj = self.good()
        obj['summary'] = {'note': 'Repeat A under synthetic classroom rules.'}
        obj['samples'][0]['do_mg_l'] = 4.0
        self.assertTrue(evaluate(json.dumps(obj), REPORT)['response_checks_pass'])

    def test_duplicate_rows_cannot_be_dropped(self):
        report = copy.deepcopy(REPORT)
        report['samples'] *= 2
        obj = dict(assess_stream(report), summary='Duplicate IDs need correction and supervisor review.')
        self.assertTrue(evaluate(json.dumps(obj), report)['facts_pass'])
        obj['samples'].pop()
        self.assertFalse(evaluate(json.dumps(obj), report)['facts_pass'])

    def test_summary_prose_and_execution_are_not_certified(self):
        obj = self.good()
        obj['summary'] = 'An inaccurate summary can still pass structural checks.'
        result = evaluate(json.dumps(obj), REPORT)
        self.assertEqual(result['summary_content'], 'manual review required')
        self.assertEqual(result['tool_execution'], 'unverified')

    def test_fenced_facts_scored_separately_from_format(self):
        raw = 'Done\n```json\n' + json.dumps(self.good()) + '\n```'
        result = evaluate(raw, REPORT)
        self.assertFalse(result['format_pass'])
        self.assertTrue(result['facts_pass'])

    def test_prose_facts_unscored_not_silently_marked_wrong(self):
        result = evaluate('The reading is watch.', REPORT)
        self.assertIsNone(result['facts_pass'])
        self.assertFalse(result['format_pass'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
