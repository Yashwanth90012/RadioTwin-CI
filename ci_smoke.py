"""Fail closed on missing core tests, skips, errors or assertion failures."""
import sys
import unittest
from pathlib import Path

REQUIRED = {"test_core.Smoke.test_"+name for name in (
    "free_space","interference","overlap","causality","missing","state","isolation","regression"
)} | {"test_console.Console.test_unknown_is_not_pass","test_release.Release.test_gate_exit",
      "test_release.Release.test_identifiers","test_demo.Demo.test_original_geometry"}
if Path("demo-output").is_dir():
    REQUIRED.add("test_demo.Demo.test_demo_evidence")
REQUIRED.update("test_guard.Guard.test_"+k for k in
                ("routes","capacity","wake_and_causality","loss_direction"))
REQUIRED.update("test_discovery.Discovery.test_"+k for k in
                ("reduction_and_replay","deterministic_search","all_events"))
REQUIRED.update("test_audit.Audit.test_"+k for k in
                ("controls","integrity","replay","insufficient","invalid","limits"))
if Path("demo-output").is_dir():
    REQUIRED.update("test_measured.Measured.test_"+k for k in ("meters","order","accounting"))
    REQUIRED.update("test_bridge.Bridge.test_"+k for k in ("domains","training","units","tamper"))
if Path("rc-output/aggregate").exists():
    REQUIRED.add("test_bridge.Bridge.test_scores")
if Path("measured-output/study/manifest.json").is_file():
    REQUIRED.add("test_measured.Measured.test_evidence")


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


def main():
    if not __debug__:
        raise RuntimeError("CI requires Python assertions")
    tests = list(cases(unittest.defaultTestLoader.discover("tests")))
    core = [t for t in tests if t.id() in REQUIRED]
    missing = REQUIRED - {t.id() for t in core}
    if missing or len(core) != len(REQUIRED):
        raise RuntimeError(f"Required tests missing or duplicated: {sorted(missing)}")
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(tests))
    if (not result.wasSuccessful() or result.testsRun != len(tests)
            or any(t in core for t,_ in result.skipped + result.expectedFailures)):
        sys.exit(1)


if __name__ == "__main__":
    main()
