"""Synthetic trace fixtures; not real model runs."""
import json
import unittest
from audit_exports import inspect,payload
from reference_assess_stream import assess_stream
REPORT={'requested_action':'summary','samples':[{'sample_id':'A','site':'Creek','do_value':6,'do_unit':'mg/L','quality':'ok'}]}
EXPECTED=assess_stream(REPORT)
def pair(name,args,result):
 return [{'role':'assistant','tool_calls':[{'id':'call1','function':{'name':name,'arguments':json.dumps(args)}}]},
         {'role':'tool','tool_call_id':'call1','content':json.dumps(result)}]
class AuditTests(unittest.TestCase):
 def test_cli_and_returned_values_required(self):
  messages=pair('terminal',{'command':'python scripts/assess_stream.py report.json'}, {'exit_code':0,'output':json.dumps(EXPECTED)})
  self.assertTrue(inspect(messages,2,EXPECTED)['calculator_cli_matching_output'])
 def test_reading_script_not_execution(self):
  messages=pair('read_file',{'path':'scripts/assess_stream.py'},{'content':'print(1)','not_found':False})
  self.assertFalse(inspect(messages,2,EXPECTED)['calculator_cli_matching_output'])
 def test_failed_execution_never_success(self):
  messages=pair('terminal',{'command':'python assess_stream.py report.json'}, {'exit_code':1,'output':json.dumps(EXPECTED),'error':'failure'})
  self.assertFalse(inspect(messages,2,EXPECTED)['calculator_cli_matching_output'])
 def test_matching_json_printed_by_custom_code_not_script(self):
  messages=pair('execute_code',{'code':'print('+repr(json.dumps(EXPECTED))+')'},{'status':'success','exit_code':0,'output':json.dumps(EXPECTED)})
  self.assertFalse(inspect(messages,2,EXPECTED)['calculator_cli_matching_output'])
 def test_prior_turn_execution_not_credited_to_repeat(self):
  messages=pair('terminal',{'command':'python assess_stream.py report.json'}, {'exit_code':0,'output':json.dumps(EXPECTED)})
  self.assertFalse(inspect(messages,2,EXPECTED,start=2)['calculator_cli_matching_output'])
 def test_warning_after_json_preserves_failure(self):
  raw='{"status":"error","exit_code":1}\n[Tool loop warning]'
  self.assertEqual(payload(raw)['exit_code'],1)
if __name__=='__main__':unittest.main(verbosity=2)
