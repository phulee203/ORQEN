import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch
from scripts import console


class ConsoleBrandTests(unittest.TestCase):
    def test_help_description_uses_orqen(self):
        self.assertIn("Run ORQEN's local control panel", console.__doc__)

    def test_doctor_error_and_home_label_use_orqen(self):
        output = io.StringIO()
        with patch.object(console.codex_client, "executable", return_value=None):
            with redirect_stdout(output):
                status = console.doctor(Path.cwd())

        self.assertEqual(status, 1)
        self.assertIn("ORQEN home", output.getvalue())
        self.assertEqual(
            output.getvalue().splitlines()[-1],
            "Không tìm thấy Codex CLI. Kiểm tra PATH rồi mở lại ORQEN.",
        )

    def test_launch_accepts_orqen_ready_prefix(self):
        process = Mock()
        process.stdout.readline.return_value = b"ORQEN ready \xc2\xb7 ready\n"
        output = io.StringIO()
        with patch.object(console.sys, "argv", ["console.py", "--launch"]):
            with patch.object(console.subprocess, "Popen", return_value=process):
                with redirect_stdout(output):
                    status = console.launch()

        self.assertEqual(status, 0)
        self.assertTrue(output.getvalue().startswith("ORQEN ready "))


if __name__ == "__main__":
    unittest.main()
