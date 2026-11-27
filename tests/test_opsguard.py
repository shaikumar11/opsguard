import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from opsguard import access, backup, batch, capacity, demo_data, patch

TODAY = date(2026, 11, 27)


class CapacityTests(unittest.TestCase):
    def test_linear_fit_exact(self):
        slope, intercept = capacity.linear_fit([10, 12, 14, 16])
        self.assertAlmostEqual(slope, 2.0)
        self.assertAlmostEqual(intercept, 10.0)

    def test_days_to_limit(self):
        t = capacity.analyse("h", "disk", [50, 52, 54, 56])
        self.assertAlmostEqual(t.days_to_limit, 22.0)
        self.assertEqual(t.status, "WARNING")

    def test_flat_usage_has_no_forecast(self):
        t = capacity.analyse("h", "cpu", [20, 20, 20, 20])
        self.assertIsNone(t.days_to_limit)
        self.assertEqual(t.status, "OK")

    def test_critical_when_near_full(self):
        self.assertEqual(capacity.analyse("h", "disk", [90, 93, 96]).status, "CRITICAL")

    def test_too_few_samples(self):
        with self.assertRaises(ValueError):
            capacity.linear_fit([1])

    def test_report_sorted_worst_first(self):
        r = capacity.report(demo_data.capacity_samples())
        self.assertEqual(r[0].status, "CRITICAL")
        self.assertEqual(r[-1].status, "OK")


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.src = root / "src"
        (self.src / "sub").mkdir(parents=True)
        (self.src / "a.txt").write_text("alpha")
        (self.src / "sub" / "b.txt").write_text("beta")
        self.dest = root / "bk"

    def tearDown(self):
        self.tmp.cleanup()

    def test_restore_drill_passes(self):
        r = backup.verify_restore(backup.create_backup(self.src, self.dest, "t1"))
        self.assertTrue(r["ok"])
        self.assertEqual(r["files"], 2)

    def test_detects_missing_and_corrupt_files(self):
        archive = backup.create_backup(self.src, self.dest, "t2")
        mpath = archive.with_name("backup-t2.manifest.json")
        m = json.loads(mpath.read_text())
        m["files"]["a.txt"] = "0" * 64
        m["files"]["ghost.txt"] = "1" * 64
        mpath.write_text(json.dumps(m))
        r = backup.verify_restore(archive)
        self.assertFalse(r["ok"])
        self.assertEqual(r["corrupt"], ["a.txt"])
        self.assertEqual(r["missing"], ["ghost.txt"])

    def test_retention_keeps_newest(self):
        for n in ("001", "002", "003"):
            backup.create_backup(self.src, self.dest, n)
        removed = backup.apply_retention(self.dest, keep=2)
        self.assertEqual(removed, ["backup-001.tar.gz"])
        self.assertFalse((self.dest / "backup-001.manifest.json").exists())

    def test_missing_source(self):
        with self.assertRaises(FileNotFoundError):
            backup.create_backup(self.src / "nope", self.dest)


class PatchTests(unittest.TestCase):
    def test_version_compare(self):
        self.assertGreater(patch.vtuple("3.0.13"), patch.vtuple("3.0.2"))

    def test_compliance_report(self):
        r = patch.compliance(demo_data.hosts(), demo_data.advisories(), TODAY)
        self.assertEqual(r["hosts"], 3)
        self.assertEqual(r["fully_patched"], 0)
        first = r["findings"][0]
        self.assertTrue(first["overdue"])
        self.assertEqual(first["severity"], "critical")

    def test_patched_host_has_no_findings(self):
        r = patch.compliance({"h": {"openssl": "3.0.13"}}, demo_data.advisories(), TODAY)
        self.assertEqual(r["compliance_pct"], 100.0)


class AccessTests(unittest.TestCase):
    def test_review_flags_expected_issues(self):
        issues = access.review(demo_data.accounts(), demo_data.employees(), TODAY)
        kinds = {(i["user"], i["issue"]) for i in issues}
        self.assertIn(("old.contractor", "ORPHANED"), kinds)
        self.assertIn(("old.contractor", "DORMANT"), kinds)
        self.assertIn(("kiran", "ADMIN_NO_MFA"), kinds)
        self.assertIn(("ravi", "CONFLICT"), kinds)
        self.assertIn(("svc-test", "NEVER_USED"), kinds)
        self.assertNotIn(("asha", "ADMIN_NO_MFA"), kinds)


class BatchTests(unittest.TestCase):
    def test_order_respects_dependencies(self):
        o = batch.order({"c": ["b"], "b": ["a"], "a": []})
        self.assertEqual(o, ["a", "b", "c"])

    def test_cycle_detected(self):
        with self.assertRaises(batch.CycleError):
            batch.order({"a": ["b"], "b": ["a"]})

    def test_unknown_dependency(self):
        with self.assertRaises(KeyError):
            batch.order({"a": ["zzz"]})

    def test_failure_skips_dependents_only(self):
        jobs = {"a": [], "b": ["a"], "c": ["b"], "d": ["a"]}
        def bad():
            raise RuntimeError("x")
        acts = {j: (lambda: None) for j in jobs}
        acts["b"] = bad
        r = batch.run(jobs, acts)
        self.assertEqual(r["failed"], ["b"])
        self.assertEqual(r["skipped"], ["c"])
        self.assertEqual(r["status"]["d"], "SUCCESS")


if __name__ == "__main__":
    unittest.main()
