"""Run unittest with a structured receipt of executed behavior and fixture failures."""
from __future__ import annotations

import json
from itertools import chain
from pathlib import Path
import sys
from traceback import walk_stack, walk_tb
import unittest


class ObservedResult(unittest.TextTestResult):
    def __init__(self, stream, descriptions, verbosity):
        super().__init__(stream, descriptions, verbosity)
        self.fixture_failure = False
        self.skipped_methods = 0

    def record_fault(self, frames, test_code=None):
        for frame, _ in frames:
            module = frame.f_globals.get("__name__")
            method = frame.f_code.co_name
            if module in {"unittest.case", "unittest.async_case"} and method in {
                "_callSetUp", "_callTestMethod", "_callTearDown", "_callCleanup",
            }:
                self.fixture_failure |= method != "_callTestMethod"
                return
            if frame.f_code is test_code:
                return
        # Class/module fixtures and loader failures lack a test method frame.
        self.fixture_failure = True

    def addError(self, test, err):
        self.record_fault(walk_tb(err[2]))
        super().addError(test, err)

    def addFailure(self, test, err):
        self.record_fault(walk_tb(err[2]))
        super().addFailure(test, err)

    def addSkip(self, test, reason):
        if not isinstance(test, unittest.TestCase):
            self.fixture_failure = True
        elif not isinstance(test, unittest.case._SubTest):
            self.skipped_methods += 1
        super().addSkip(test, reason)

    def addSubTest(self, test, subtest, err):
        if err is not None:
            # Python 3.9 delivers subtest failures after the method unwinds.
            method = getattr(test, test._testMethodName)
            frames = chain(walk_stack(sys._getframe()), walk_tb(err[2]))
            self.record_fault(frames, getattr(method, "__code__", None))
        super().addSubTest(test, subtest, err)


class ObservedRunner(unittest.TextTestRunner):
    resultclass = ObservedResult


def main(argv=None):
    arguments = sys.argv[1:] if argv is None else argv
    receipt_path = Path(arguments[0])
    # Running a file would otherwise prepend its scripts directory to sys.path.
    sys.path[0] = str(Path.cwd())
    program = unittest.main(
        module=None, argv=["python -m unittest", *arguments[1:]],
        testRunner=ObservedRunner, exit=False,
    )
    result = program.result
    passed = result.wasSuccessful()
    receipt_path.write_text(json.dumps({
        "ran": result.testsRun,
        "skipped": result.skipped_methods,
        "summary": "OK" if passed else "FAILED",
        "fixture_failure": bool(program.testLoader.errors) or result.fixture_failure,
    }))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
