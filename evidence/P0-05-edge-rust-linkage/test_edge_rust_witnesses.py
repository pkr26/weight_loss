"""Regression tests for paths decoded from two DWARF line header formats."""
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest


file_paths = runpy.run_path(Path(__file__).with_name("edge-rust-witnesses.py"))["file_paths"]


def program(version, directories, files):
    header = SimpleNamespace(
        version=version,
        include_directory=directories,
        file_entry=[SimpleNamespace(name=name, dir_index=index) for name, index in files],
    )
    return SimpleNamespace(header=header)


class SourcePathTests(unittest.TestCase):
    def test_dwarf_four_uses_compilation_unit_base_and_one_based_files(self):
        table = program(4, [b"src"], [(b"root.rs", 0), (b"module.rs", 1)])
        self.assertEqual(file_paths(table, "/upstream"), {
            1: "/upstream/root.rs", 2: "/upstream/src/module.rs",
        })

    def test_dwarf_five_applies_relative_directory_zero_once(self):
        table = program(5, [b"build", b"src"], [(b"root.rs", 0), (b"module.rs", 1)])
        self.assertEqual(file_paths(table, "build"), {
            0: "build/root.rs", 1: "build/src/module.rs",
        })

    def test_dwarf_five_applies_header_base_without_compilation_unit_directory(self):
        table = program(5, [b"/upstream/build", b"src"], [(b"root.rs", 0), (b"module.rs", 1)])
        self.assertEqual(file_paths(table, ""), {
            0: "/upstream/build/root.rs", 1: "/upstream/build/src/module.rs",
        })

    def test_absolute_paths_keep_their_base_and_invalid_indexes_are_unresolved(self):
        table = program(5, [b"build", b"/toolchain"], [
            (b"/absolute/root.rs", 99), (b"module.rs", 1), (b"unknown.rs", 99),
        ])
        self.assertEqual(file_paths(table, "build"), {
            0: "/absolute/root.rs", 1: "/toolchain/module.rs",
        })


if __name__ == "__main__":
    unittest.main()
