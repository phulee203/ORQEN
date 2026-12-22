import tempfile
import subprocess
from pathlib import Path
import unittest
from unittest.mock import patch
from scripts import auto_context, engine

class AutoContextTests(unittest.TestCase):
    def test_two_relevant_skills_without_duplicates(self):
        selected=auto_context.skills("Fix bug and write regression tests")
        names=[row[0].split("/")[-1] for row in selected]
        self.assertEqual(len(names),len(set(names)))
        self.assertIn("testing-best-practices",names)
        self.assertIn("debugger",names)
        self.assertLessEqual(len(names),2)

    def test_unrelated_text_has_no_skill(self):
        self.assertEqual(auto_context.skills("Summarize the project"),[])

    def test_context_is_bounded_and_explicitly_incomplete(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"a.py").write_text("def total(values):\n    return sum(values)\n")
            packet=auto_context.context(root,"Explain total in a.py")
            self.assertIn("return sum",packet["fragments"][0]["source"])
            self.assertTrue(packet["incomplete"])
            self.assertIn("related tests",packet["expand"])

    def test_no_budget_does_not_read(self):
        with patch.object(auto_context.auto_planner,"focus",side_effect=AssertionError("Read")):
            self.assertEqual(auto_context.context(Path("."),"Task",0)["fragments"],[])

    def test_fallback_deduplicates_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"a.py").write_text("VALUE = 1\n")
            result=auto_context.context(root,"Inspect a.py and a.py")
            self.assertEqual(len(result["fragments"]),1)

    def test_shared_scope_uses_one_writer(self):
        options=dict(parallel=2,plan=[dict(owner="agent-1",scope=["a.py"],brief="a",deps=[]),
                           dict(owner="agent-2",scope=["a.py"],brief="b",deps=[])],
                     route={},budget={},write=True)
        with patch.object(engine,"_initial_plan",return_value=options):
            result=engine.decide("Task",{})
        self.assertEqual(result["parallel"],1)
        self.assertEqual(len(result["plan"]),2)


    def test_specific_frontend_signals_rank_above_generic_fix(self):
        names=[name.split("/")[-1] for name, _ in auto_context.skills("Fix CSS layout and responsive frontend")]
        self.assertEqual(names[0],"frontend-design")

    def test_tiny_context_budget_does_not_truncate_code(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"a.py").write_text("def total(values):\n    return sum(values)\n")
            self.assertEqual(auto_context.context(root,"Explain total in a.py",5)["fragments"],[])

    def test_function_context_uses_packet_budget_for_supported_languages(self):
        body="".join("    total += 1\n" for _ in range(180))
        js_body="".join("  total += 1;\n" for _ in range(180))
        samples={
            "app.py":"def total():\n    total = 0\n"+body+"    return total\n\ndef unrelated():\n    return 99\n",
            "app.js":"export function total() {\n  let total = 0;\n"+js_body+"  return total;\n}\nfunction unrelated() { return 99; }\n",
            "app.jsx":"export function total() {\n  let total = 0;\n"+js_body+"  return <span>{total}</span>;\n}\nfunction unrelated() { return 99; }\n",
            "app.ts":"export function total(): number {\n  let total = 0;\n"+js_body+"  return total;\n}\nfunction unrelated(): number { return 99; }\n",
            "app.tsx":"export function total(): JSX.Element {\n  let total = 0;\n"+js_body+"  return <span>{total}</span>;\n}\nfunction unrelated(): number { return 99; }\n",
        }
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for name,source in samples.items():
                self.assertGreater(len(source),2400,name)
                self.assertLess(len(source),4800,name)
                (root/name).write_text(source)
                packet=auto_context.context(root,f"Explain total in {name}")
                self.assertEqual(len(packet["fragments"]),1,name)
                self.assertIn("return",packet["fragments"][0]["source"],name)
                self.assertNotIn("unrelated",packet["fragments"][0]["source"],name)

    def test_over_budget_function_context_does_not_read_the_file_twice(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            source="def total():\n    total = 0\n"+"    total += 1\n"*400+"    return total\n"
            (root/"large.py").write_text(source)
            reader=auto_context.auto_planner.edits.read_text
            calls=[]
            def counted(path,info):
                if path.name=="large.py":
                    calls.append(path.name)
                return reader(path,info)
            with patch.object(auto_context.auto_planner.edits,"read_text",side_effect=counted):
                packet=auto_context.context(root,"Explain total in large.py")
            self.assertEqual(packet["fragments"],[])
            self.assertEqual(calls,["large.py"])

    def test_write_context_uses_small_git_delta_and_marks_expansion(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            file=root/"a.py"
            source="def total():\n    total = 0\n"+"    total += 1\n"*180+"    return total\n"
            file.write_text(source)
            for command in (["git","init","-q"],
                            ["git","config","user.name","ORQEN Test"],
                            ["git","config","user.email","orqen-test@example.invalid"],
                            ["git","add","a.py"],
                            ["git","commit","-qm","baseline"]):
                subprocess.run(command,cwd=root,check=True,capture_output=True)
            file.write_text(source.replace("    total += 1\n","    total += 2\n",1))
            packet=auto_context.context(root,"Fix function total in a.py")
            item=packet["fragments"][0]
            self.assertEqual(item["kind"],"delta")
            self.assertIn("+    total += 2",item["source"])
            self.assertLess(len(item["source"]),1000)
            self.assertIn("full function if the focused diff is insufficient",packet["expand"])

    def test_read_only_context_does_not_request_a_delta(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"a.py").write_text("def total():\n    return 1\n")
            with patch.object(auto_context,"_git_delta",side_effect=AssertionError("Read-only request")):
                packet=auto_context.context(root,"Explain function total in a.py")
            self.assertNotIn("kind",packet["fragments"][0])

    def test_edit_delta_does_not_replace_context_for_another_function(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            file=root/"a.py"
            source=("def total():\n    total = 0\n"+"    total += 1\n"*180+
                    "    return total\n\ndef other():\n    return 1\n")
            file.write_text(source)
            for command in (["git","init","-q"],
                            ["git","config","user.name","ORQEN Test"],
                            ["git","config","user.email","orqen-test@example.invalid"],
                            ["git","add","a.py"],
                            ["git","commit","-qm","baseline"]):
                subprocess.run(command,cwd=root,check=True,capture_output=True)
            file.write_text(source.replace("    return 1\n","    return 2\n"))
            packet=auto_context.context(root,"Fix function total in a.py")
            item=packet["fragments"][0]
            self.assertNotIn("kind",item)
            self.assertIn("    total += 1",item["source"])
            self.assertNotIn("+    return 2",item["source"])

    def test_snapshot_budget_covers_all_fragments(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for name in ("a.py","b.py","c.py"):
                (root/name).write_text("#" + "x"*1890)
            result=auto_context.context(root,"Inspect a.py b.py c.py")
            self.assertLessEqual(sum(len(item["source"]) for item in result["fragments"]),4800)
            self.assertEqual(len(result["fragments"]),2)


    def test_native_deduplicates_identical_source_packets(self):
        import io
        import json
        import hashlib
        from contextlib import redirect_stdout
        from scripts import native_route
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"a.py").write_text("def total(values):\n    return sum(values)\n")
            result={"plan":[{"brief":"Explain total in a.py","owner":"agent-1"},
                           {"brief":"Explain total in a.py","owner":"agent-1"}]}
            stream=io.StringIO()
            with patch.object(native_route.engine,"native",return_value=result):
                with patch("sys.argv",["native_route","--goal","task","--workspace",str(root)]):
                    with redirect_stdout(stream):
                        native_route.main()
            rows=json.loads(stream.getvalue())["plan"]
            self.assertIn("context",rows[0])
            self.assertNotIn("context",rows[1])
            self.assertEqual(rows[1]["contextRefs"][0]["task"],0)
            self.assertEqual(rows[1]["contextRefs"][0]["contentId"],
                             hashlib.sha256(rows[0]["context"]["source"].encode()).hexdigest())

    def test_context_deduplicates_identical_content_only_for_same_owner(self):
        import io
        import json
        from contextlib import redirect_stdout
        from scripts import native_route
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            source="def total():\n    return 1\n"
            (root/"a.py").write_text(source)
            (root/"b.py").write_text(source)
            result={"plan":[
                {"brief":"Explain total in a.py","owner":"agent-1"},
                {"brief":"Explain total in b.py","owner":"agent-1"},
                {"brief":"Explain total in b.py","owner":"agent-2"},
            ]}
            stream=io.StringIO()
            with patch.object(native_route.engine,"native",return_value=result):
                with patch("sys.argv",["native_route","--goal","task","--workspace",str(root)]):
                    with redirect_stdout(stream):
                        native_route.main()
            rows=json.loads(stream.getvalue())["plan"]
            self.assertNotIn("context",rows[1])
            self.assertEqual(rows[1]["contextRefs"][0]["task"],0)
            self.assertEqual(rows[1]["contextRefs"][0]["contentId"],rows[0]["context"]["contentId"])
            self.assertIn("context",rows[2])

    def test_changed_content_for_same_owner_is_sent_again(self):
        import io
        import json
        from contextlib import redirect_stdout
        from scripts import native_route
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            packets=[
                dict(fragments=[dict(location="a.py:1-2",source="def total(): return 1")],incomplete=True,expand=[]),
                dict(fragments=[dict(location="a.py:1-2",source="def total(): return 2")],incomplete=True,expand=[]),
            ]
            result={"plan":[{"brief":"Fix total in a.py","owner":"agent-1"},
                           {"brief":"Fix total in a.py","owner":"agent-1"}]}
            stream=io.StringIO()
            with patch.object(native_route.engine,"native",return_value=result):
                with patch.object(native_route.engine.auto_context,"context",side_effect=packets):
                    with patch("sys.argv",["native_route","--goal","task","--workspace",str(root)]):
                        with redirect_stdout(stream):
                            native_route.main()
            rows=json.loads(stream.getvalue())["plan"]
            self.assertIn("context",rows[0])
            self.assertIn("context",rows[1])
            self.assertNotIn("contextRefs",rows[1])
            self.assertNotEqual(rows[0]["context"]["contentId"],rows[1]["context"]["contentId"])

    def test_javascript_and_typescript_context_is_function_scoped(self):
        from scripts import auto_planner
        samples={
            "app.js":"export function total(values) { return values.reduce((a,b)=>a+b,0); }\nfunction unrelated(){ return 99; }\n",
            "app.jsx":"export function total(){ return <span>ok</span>; }\nfunction unrelated(){ return 99; }\n",
            "app.ts":"export function total(values: number[]): number { return values.length; }\nfunction unrelated(): number { return 99; }\n",
            "app.tsx":"export function total(): JSX.Element { return <span>ok</span>; }\nfunction unrelated(): number { return 99; }\n",
        }
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for name,source in samples.items():
                (root/name).write_text(source)
                packet=auto_context.context(root,f"Explain total in {name}")
                self.assertEqual(len(packet["fragments"]),1,name)
                self.assertIn("function total",packet["fragments"][0]["source"],name)
                self.assertNotIn("unrelated",packet["fragments"][0]["source"],name)

    def test_long_skill_is_not_cut_into_partial_instructions(self):
        from types import SimpleNamespace
        from scripts import auto_planner
        job=SimpleNamespace(workspace=Path("."),prompt="")
        task={"id":"T1","brief":"Task"}
        with patch.object(auto_context,"skills",return_value=[("custom","x"*2000)]):
            with patch.object(auto_context,"context",return_value={"fragments":[]}):
                auto_planner.enrich(job,task,{"route":{},"goal":"Task"})
        self.assertIn("complete instructions",job.prompt)
        self.assertNotIn("x"*100,job.prompt)


    def test_implementation_and_matching_tests_share_agent(self):
        result=engine.decide("Fix app.py and update test_app.py",{"write":True})
        self.assertEqual(result["parallel"],1)
        if len(result["plan"])>1:
            self.assertEqual(result["plan"][1]["deps"],[1])
        self.assertTrue(result["autoReview"])


    def test_test_filename_selects_testing_skill(self):
        selected=auto_context.skills("Update test_app.py")
        self.assertEqual(selected[0][0].split("/")[-1],"testing-best-practices")

if __name__=="__main__":
    unittest.main()
