import json
import unittest
from scripts.session_cost import summarize

def event(i, c, o):
    return json.dumps(dict(type='event_msg',payload=dict(type='token_count',info=dict(
        total_token_usage=dict(input_tokens=i,cached_input_tokens=c,output_tokens=o)))))

class SessionCostTests(unittest.TestCase):
    def test_cumulative_duplicates_and_warning(self):
        result=summarize([event(100,50,10),event(100,50,10),event(200,100,60)],200)
        self.assertEqual(result['new_input_plus_output'],160)
        self.assertEqual(result['budget_status'],'warning')
        self.assertEqual(summarize([event(200,100,100)],200)['budget_status'],'exceeded')

    def test_missing_invalid_and_reset_fail_unknown(self):
        for lines in ([],['{'],[event(5,6,0)],[event(100,50,10),event(1,0,0)]):
            with self.subTest(lines=lines):
                self.assertIsNone(summarize(lines)['new_input_plus_output'])

    def test_reasoning_is_not_added_twice(self):
        value=json.loads(event(100,80,20))
        value['payload']['info']['total_token_usage']['reasoning_output_tokens']=15
        self.assertEqual(summarize([json.dumps(value)])['new_input_plus_output'],40)
