"""Verify print-webhook-delivery-journal through the installed command."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path


class CommandTests(unittest.TestCase):
    """Compare command results with independently specified cases."""

    def test_examples(self):
        """Check valid outputs and diagnostic failures through JSON and process status."""
        cases = [('retry same event', {'event': {'id': 'job-6', 'title': 'Печать готова'}, 'failures': 1, 'max_attempts': 3, 'delay': 5, 'ticks': [0, 3, 5]}, {'status': 'delivered', 'journal': [{'event': 'job-6', 'tick': 0, 'http': 503, 'valid_signature': True}, {'event': 'job-6', 'tick': 5, 'http': 200, 'valid_signature': True}], 'received': ['job-6'], 'utf8_body': '{"id":"job-6","title":"Печать готова"}'}, None), ('terminal failure', {'event': {'id': 'job-6', 'title': 'Печать готова'}, 'failures': 9, 'max_attempts': 2, 'delay': 5, 'ticks': [0, 5, 10]}, {'status': 'failed', 'journal': [{'event': 'job-6', 'tick': 0, 'http': 503, 'valid_signature': True}, {'event': 'job-6', 'tick': 5, 'http': 503, 'valid_signature': True}], 'received': [], 'utf8_body': '{"id":"job-6","title":"Печать готова"}'}, None), ('signature binds bytes', {'event': {'id': 'job-6', 'title': 'Печать готова'}, 'failures': 1, 'max_attempts': 3, 'delay': 5, 'ticks': [0, 3, 5], 'simulate_modified_body': True}, {'status': 'failed', 'journal': [{'event': 'job-6', 'tick': 0, 'http': 401, 'valid_signature': False}], 'received': [], 'utf8_body': '{"id":"job-6","title":"Печать готова"}'}, None)]
        with tempfile.TemporaryDirectory() as work:
            scenario = Path(work) / "scenario.json"
            for name, payload, expected, diagnostic in cases:
                with self.subTest(case=name):
                    scenario.write_text(json.dumps(payload), encoding="utf-8")
                    result = subprocess.run(["print-webhook-delivery-journal", scenario], capture_output=True,
                                            text=True, timeout=8)
                    if diagnostic is None:
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(json.loads(result.stdout), expected)
                    else:
                        self.assertEqual(result.returncode, 2)
                        self.assertEqual(result.stdout, "")
                        self.assertIn(diagnostic, result.stderr)
