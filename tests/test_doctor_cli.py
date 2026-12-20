import io
from contextlib import redirect_stdout
from unittest.mock import patch
import unittest
from scripts import orqen

class DoctorTests(unittest.TestCase):
    def test_failed_probe_has_nonzero_exit(self):
        with patch("sys.argv",["orqen","doctor","--probe-sandbox"]):
            with patch.object(orqen.install,"run",return_value={}):
                with patch.object(orqen.runtime_probe,"sandbox",return_value={"status":"failed"}):
                    with redirect_stdout(io.StringIO()):
                        self.assertEqual(orqen.main(),1)

    def test_successful_probe_has_zero_exit(self):
        with patch("sys.argv",["orqen","doctor","--probe-sandbox"]):
            with patch.object(orqen.install,"run",return_value={}):
                with patch.object(orqen.runtime_probe,"sandbox",return_value={"status":"passed"}):
                    with redirect_stdout(io.StringIO()):
                        self.assertEqual(orqen.main(),0)

if __name__=="__main__":
    unittest.main()
