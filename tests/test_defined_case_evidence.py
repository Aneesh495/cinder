"""Generated differential evidence fails closed on failed subprocesses."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import run_defined_cases as campaign


class DefinedCaseEvidenceTests(unittest.TestCase):
    def run_campaign(self, interpreter_code=0, reference_build=0, reference_result=17):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'summary.json'
            def run(command, **_kwargs):
                if '--interpret' in command:
                    return subprocess.CompletedProcess(command, interpreter_code, 'interpret main => 17\n', '')
                if command[0] == 'cc':
                    return subprocess.CompletedProcess(command, reference_build, '', '')
                return subprocess.CompletedProcess(command, reference_result)
            with patch.object(sys, 'argv', ['run_defined_cases.py', '/fake/compiler', '--count', '1', '--jobs', '1', '--output', str(output)]), \
                 patch.object(campaign, 'make_case', return_value=('int main(void){return 17;}\n',17)), \
                 patch.object(campaign.subprocess, 'run', side_effect=run), contextlib.redirect_stdout(io.StringIO()):
                status = campaign.main()
            return status, json.loads(output.read_text())

    def test_reference_build_failure_does_not_count_as_agreement(self):
        status, result = self.run_campaign(reference_build=1)
        self.assertEqual(status,1)
        self.assertEqual(result['status'],'fail')
        self.assertEqual(result['reference_attempts'],1)
        self.assertEqual(result['reference_runs'],0)
        self.assertEqual(result['reference_mismatches'],1)

    def test_interpreter_failure_cannot_be_rescued_by_stdout(self):
        status, result = self.run_campaign(interpreter_code=1)
        self.assertEqual(status,1)
        self.assertEqual(result['interpreter_runs'],0)
        self.assertEqual(result['interpreter_mismatches'],1)

    def test_successfully_observed_reference_mismatch_is_rejected(self):
        status, result = self.run_campaign(reference_result=18)
        self.assertEqual(status,1)
        self.assertEqual(result['reference_runs'],1)
        self.assertEqual(result['reference_mismatches'],1)

    def test_actual_success_preserved(self):
        status, result = self.run_campaign()
        self.assertEqual(status,0)
        self.assertEqual(result['reference_attempts'],1)
        self.assertEqual(result['reference_runs'],1)
        self.assertEqual(result['status'],'pass')

if __name__=='__main__':
    unittest.main()
