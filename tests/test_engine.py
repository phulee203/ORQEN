import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from scripts import engine, router

class EngineTests(unittest.TestCase):
    def test_native_and_panel_agree(self):
        goals = [
            'Fix typo "helo" with "hello" in README.md',
            'Sửa lỗi trong app.py và thêm test trong test_app.py',
            'Phân tích frontend và kiểm tra API',
            'Fix authentication in auth.py',
            'Add frontend in ui.ts then implement backend in api.py',
        ]
        for goal in goals:
            for payload in ({}, {"write":True}, {"write":True,"agentLimit":1},
                            {"delegationAllowed":False}, {"budget":{"maxTurns":1}},
                            {"budget":{"tokenLimit":500}}):
                with self.subTest(goal=goal,payload=payload):
                    before=copy.deepcopy(payload)
                    panel=router.route(goal,payload)
                    native=engine.native(goal,payload)
                    self.assertEqual(native["workers"],panel["parallel"])
                    self.assertEqual(native["risk"],panel["route"]["risk"])
                    self.assertEqual([t["owner"] for t in native["plan"]],
                                     [t["owner"] for t in panel["plan"]])
                    self.assertEqual(native["planner_limit"],
                        router.planning_limit(panel,panel["route"],payload.get("budget",{}).get("maxTurns",0) or None))
                    self.assertEqual(payload,before)

    def test_cap_preserves_tasks(self):
        goal="Phân tích frontend và kiểm tra API"
        many=engine.decide(goal,{})
        single=engine.decide(goal,{"delegationAllowed":False})
        self.assertEqual(single["parallel"],1)
        self.assertEqual([t["brief"] for t in many["plan"]],[t["brief"] for t in single["plan"]])
        self.assertEqual(engine.planning_limit(single,single["route"],None),0)

    def test_simple_has_no_planning(self):
        result=engine.native("Fix typo in README.md",{})
        self.assertEqual(result["workers"],1)
        self.assertEqual(result["planner_limit"],0)
        self.assertEqual(result["model"],"inherit")

    def test_rejects_invalid_capabilities(self):
        for payload in [{"agentLimit":0},{"agentLimit":True},{"delegationAllowed":"yes"}]:
            with self.assertRaises(ValueError):
                engine.decide("Task",payload)

    def test_cli_is_json_and_readonly_by_default(self):
        cli=Path(__file__).resolve().parents[1]/"scripts/native_route.py"
        result=subprocess.run([sys.executable,str(cli),"--goal","Fix typo in README.md"],
                              capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
        data=json.loads(result.stdout)
        self.assertFalse(data["write"])
        self.assertEqual(data["execution"],"current-chat")


    def test_context_is_opt_in_and_bounded(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"calc.py").write_text("def total(values):\n    return sum(values)\n")
            cli=Path(__file__).resolve().parents[1]/"scripts/native_route.py"
            args=[sys.executable,str(cli),"--goal","Explain total in calc.py"]
            plain=subprocess.run(args,capture_output=True,text=True,timeout=15)
            focused=subprocess.run(args+["--workspace",str(root)],capture_output=True,text=True,timeout=15)
            a,b=json.loads(plain.stdout),json.loads(focused.stdout)
            self.assertNotIn("context",a["plan"][0])
            self.assertIn("return sum(values)",b["plan"][0]["context"]["source"])
            self.assertLessEqual(sum(len(t.get("context",{}).get("source","")) for t in b["plan"]),4800)

    def test_budget_validation_shared(self):
        for budget in ({"maxTurns":True},{"tokenLimit":-1},{"maxTurns":"4"}):
            for adapter in (engine.native,router.route):
                with self.assertRaises(ValueError):
                    adapter("Task",{"budget":budget})

    def test_compact_plan_does_not_repeat_goal(self):
        goal="Explain subtotal"
        result=engine.native(goal,{})
        self.assertEqual(json.dumps(result).count(goal),1)


    def test_modern_skill_location_is_shared(self):
        import tempfile
        from unittest.mock import patch
        from scripts import auto_planner
        with tempfile.TemporaryDirectory() as folder:
            home=Path(folder)
            skill=home/".agents/skills/perf"
            skill.mkdir(parents=True)
            (skill/"SKILL.md").write_text("---\nname: perf\nswarm-auto: slow query\n---\nInspect the query.")
            with patch.object(Path,"home",return_value=home):
                self.assertEqual(auto_planner.select("Investigate slow query")[0],"perf")
                self.assertEqual(engine.native("Investigate slow query",{})["plan"][0]["skill"],"perf")

    def test_native_decision_makes_no_process_calls(self):
        from unittest.mock import patch
        with patch("subprocess.Popen",side_effect=AssertionError("Unexpected process")):
            engine.native("Explain frontend and check API",{})

if __name__=="__main__":
    unittest.main()
