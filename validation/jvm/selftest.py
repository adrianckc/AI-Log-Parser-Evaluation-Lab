"""Negative controls for the comparator and reference checker, no external inputs."""
import copy
import json
from pathlib import Path
import sys
import unittest
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from run import differences, checked, Failure, index_rows, digest, stable
from check import verify, verify_platforms, read_report
from run import default_out

ORACLE = json.loads((ROOT/"expected.json").read_bytes())
ROWS = {(e["case"], e["id"]):e for e in ORACLE["rows"]}


def values(e):
    return copy.deepcopy({k:e[k] for k in ("groups","parsed")})


class Controls(unittest.TestCase):
    def test_same_error_both_engines(self):
        e = ROWS["AUTH","TEST01"]
        wrong = values(e)
        wrong["groups"].reverse()
        self.assertEqual(len(differences(e,wrong,wrong)),2)

    def test_string_instead_of_int(self):
        e = ROWS["PROXY","TEST01"]
        wrong = values(e)
        wrong["parsed"]["bytes_out"] = "42"
        self.assertIn("java.parsed != oracle",differences(e,values(e),wrong))

    def test_bool_instead_of_zero(self):
        e = ROWS["PROXY","TEST03"]
        wrong = values(e)
        wrong["parsed"]["bytes_out"] = False
        self.assertIn("python.parsed != oracle",differences(e,wrong,values(e)))

    def test_case_lost_in_raw(self):
        e = ROWS["DNS","TEST01"]
        wrong = values(e)
        wrong["groups"][0] = wrong["groups"][0].lower()
        self.assertIn("groups engine disagreement",differences(e,wrong,values(e)))

    def test_invalid_ip_accepted(self):
        e = ROWS["AUTH","TEST05"]
        wrong = values(e)
        wrong["parsed"] = dict(zip(ORACLE["fields"]["AUTH"],e["groups"],strict=True))
        self.assertIn("java.parsed != oracle",differences(e,values(e),wrong))

    def test_wrong_rejection_stage(self):
        e = ROWS["PROXY","TEST05"]
        wrong = dict(groups=None,parsed=None)
        self.assertIn("java.groups != oracle",differences(e,values(e),wrong))

    def test_missing_id(self):
        with self.assertRaises(Failure):
            index_rows([],{"rows":[]})

    def test_hash_mismatch(self):
        with self.assertRaises(Failure):
            checked(ROOT/"expected.json","0"*64)

    def test_ambiguous_reports(self):
        with TemporaryDirectory() as td:
            report = Path(td)/"report.json"
            for content in ('{"status":"FAIL","status":"PASS"}',
                            '{"x":{"operational_approval":true,"operational_approval":false}}',
                            '{"x":NaN}', '{"x":Infinity}'):
                with self.subTest(content=content):
                    report.write_text(content, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        read_report(report)

    def test_missing_environment(self):
        report = read_report(ROOT/"evidence/linux-py312.json")
        for env in ({}, None, dict(report["environment"], jvm={}),
                    dict(report["environment"], hkt="2026-12-29T23:50:25Z")):
            with self.subTest(env=env), self.assertRaises(ValueError):
                verify(dict(report, environment=env))

    def test_cross_platform_pair(self):
        linux = {"environment":{"os":"Linux"}, "commit":"one"}
        win = {"environment":{"os":"Windows"}, "commit":"one"}
        verify_platforms([linux, win])
        with self.assertRaises(ValueError):
            verify_platforms([dict(linux, payload_sha256="rc1"), dict(win, payload_sha256="rc2")])
        for envs in ([linux, linux], [win], [win, win], [linux, win, linux],
                     [linux, dict(win, commit="other")], [linux, dict(win, commit=None)]):
            with self.subTest(envs=envs), self.assertRaises(ValueError):
                verify_platforms(envs)

    def test_default_output_stays_outside_source(self):
        with TemporaryDirectory() as td:
            folder = Path(td).resolve()
            repo = folder/"checkout"
            self.assertEqual(default_out(repo, repo/"kit").parent, folder)
            self.assertEqual(default_out(repo, folder/"kit").parent, folder/"kit")

    def test_recomputed_bad_evidence(self):
        report = json.loads((ROOT/"evidence/linux-py312.json").read_bytes())
        verify(report)
        report["payload"]["observations"].pop()
        report["payload_sha256"] = digest(stable(report["payload"]).encode())
        with self.assertRaises(ValueError):
            verify(report)


if __name__ == "__main__":
    unittest.main(verbosity=2)
