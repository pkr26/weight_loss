"""Controls for archive shapes that are absent from the witnessed crates."""
from io import BytesIO
from pathlib import Path
import runpy
import tarfile
import tempfile
import unittest


collector = runpy.run_path(Path(__file__).with_name("crate-notices.py"))


class ArchiveNoticeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.cache = Path(temporary.name)

    def crate(self, license_file, members):
        manifest = (
            '[package]\nname = "fixture"\nversion = "1.2.3+build.4"\n'
            f'license = "MIT/Apache-2.0"\nlicense-file = "{license_file}"\n'
        ).encode()
        path = self.cache / "fixture-1.2.3+build.4.crate"
        with tarfile.open(path, "w:gz") as archive:
            for name, data in [("fixture-1.2.3+build.4/Cargo.toml", manifest), *members]:
                entry = tarfile.TarInfo(name)
                if data is None:
                    entry.type = tarfile.SYMTYPE
                    entry.linkname = "some-other-file"
                    archive.addfile(entry)
                else:
                    entry.size = len(data)
                    archive.addfile(entry, BytesIO(data))
        return collector["Package"]("fixture", "1.2.3+build.4", collector["digest"](path.read_bytes()))

    def test_preserves_legacy_and_nested_notices_and_explicit_path(self):
        package = self.crate("legal/custom.txt", [
            ("fixture-1.2.3+build.4/legal/custom.txt", b"explicit"),
            ("fixture-1.2.3+build.4/third_party/upstream/COPYING", b"nested"),
            ("fixture-1.2.3+build.4/licenses/custom.txt", b"license directory"),
            ("fixture-1.2.3+build.4/src/license.rs", b"source file"),
        ])
        report, blobs = collector["inspect_archive"](self.cache, package)
        self.assertEqual(report["license_expression"], "MIT/Apache-2.0")
        self.assertEqual(report["license_file_status"], "regular")
        self.assertIn("%2Bbuild.4", report["archive_url"])
        self.assertEqual({row["path"] for row in report["notice_candidates"]}, {
            "legal/custom.txt", "third_party/upstream/COPYING", "licenses/custom.txt",
        })
        self.assertEqual(set(blobs.values()), {b"explicit", b"nested", b"license directory"})

    def test_preserves_unsafe_declaration_as_unresolved(self):
        package = self.crate("../LICENSE", [])
        report, blobs = collector["inspect_archive"](self.cache, package)
        self.assertEqual(report["license_file"], "../LICENSE")
        self.assertEqual(report["license_file_status"], "invalid_path")
        self.assertFalse(blobs)

    def test_does_not_read_symlink_notice(self):
        package = self.crate("LICENSE", [("fixture-1.2.3+build.4/LICENSE", None)])
        report, blobs = collector["inspect_archive"](self.cache, package)
        self.assertEqual(report["license_file_status"], "not_regular")
        self.assertEqual(report["notice_candidates"], [{"path": "LICENSE", "declared": True, "regular": False}])
        self.assertFalse(blobs)

    def test_rejects_member_outside_crate(self):
        package = self.crate("LICENSE", [("fixture-1.2.3+build.4/../LICENSE", b"unexpected")])
        with self.assertRaisesRegex(ValueError, "Unexpected crate member path"):
            collector["inspect_archive"](self.cache, package)

    def test_rejects_changed_digest_before_tar_parsing(self):
        package = self.crate("LICENSE", [])
        (self.cache / package.archive_name).write_bytes(b"this is no longer a valid archive")
        with self.assertRaisesRegex(ValueError, "Cargo.lock checksum mismatch"):
            collector["inspect_archive"](self.cache, package)


if __name__ == "__main__":
    unittest.main()
