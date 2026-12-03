import base64
import copy
import gzip
import hashlib
import json
import lzma
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

root = Path(sys.argv[1])
evidence = root / "evidence"
scope = evidence / "P0-05-postgres-pam-lz4-notices"
module = runpy.run_path(str(scope / "verify.py"))
globals_ = module["verify_owner"].__globals__
server = json.loads((evidence / "P0-05-postgres-server-dependencies/dependencies.json").read_bytes())
index = json.loads((evidence / "P0-05-postgres-refreshed-owner-index/verification.json").read_bytes())["owners"]
raw = scope / "raw"
fallback = {"PAM": "p711vqjvd78jz7q6ryzdp5jnnnb48s6j", "LZ4": "62b24z1igfh6ws654fhsgnm3fm7j1z3c"}
accepted = []
rejected = []


def run_case(name, component, modify_raw=None, alter=None):
    owners = copy.deepcopy(index)
    elf = copy.deepcopy(server["elf"])
    coords = module["OWNERS"][component]
    if alter:
        alter(owners, elf, coords)
    with tempfile.TemporaryDirectory() as temp:
        current = Path(temp) / "raw"
        shutil.copytree(raw, current)
        if modify_raw:
            modify_raw(current)
        globals_["RAW"] = current
        try:
            module["verify_owner"](component, coords, owners, elf)
        except Exception as err:
            rejected.append((name, type(err).__name__))
        else:
            accepted.append(name)


def remove(name):
    return lambda p: (p / name).unlink()


def change_narinfo(filename, field, change):
    def modify(raw):
        p = raw / filename
        lines = gzip.decompress(p.read_bytes()).decode("ascii").splitlines()
        count = 0
        for i, line in enumerate(lines):
            if line.startswith(field + ": "):
                lines[i] = field + ": " + change(line[len(field) + 2:])
                count += 1
        assert count == 1
        p.write_bytes(gzip.compress(("\n".join(lines) + "\n").encode(), mtime=0))
    return modify


def flip_file(name):
    def modify(raw):
        p = raw / name
        data = bytearray(p.read_bytes())
        data[len(data) // 2] ^= 1
        p.write_bytes(data)
    return modify


def change_notice(raw):
    gzip_copy = raw / "notices/PAM/libpamc/License.gz"
    content = gzip.decompress(gzip_copy.read_bytes())
    gzip_copy.write_bytes(gzip.compress(content + b"\nSynthetic alter\n", mtime=0))


def runpath(elf, coords):
    return next(x for x in elf["runpath"] if x["scanner_owner"]["id"] == coords[0])


run_case("omitted PAM signed source object", "PAM", remove("zhd9pj32qc8ayji7fk52jixmir385jqj.nar.xz"))
run_case("omitted LZ4 signed patch object", "LZ4", remove("0ywypnhhnlr3pmchp50pqvqq6qi7wf78.nar.xz"))
run_case("omitted upstream PAM source archive", "PAM", remove("693c4f75b10b25e09f70fe0b22f41bdcf9a48968.tar.gz"))
run_case("PAM normalized source archive corrupted", "PAM", flip_file("693c4f75b10b25e09f70fe0b22f41bdcf9a48968.tar.gz"))
run_case("LZ4 signed compressed patch corrupted", "LZ4", flip_file("0ywypnhhnlr3pmchp50pqvqq6qi7wf78.nar.xz"))
run_case("PAM output signed NarSize altered", "PAM",
         change_narinfo(fallback["PAM"] + ".narinfo.gz", "NarSize", lambda value: str(int(value) + 1)))
run_case("LZ4 source signed references altered", "LZ4",
         change_narinfo("xng82y87ix0dp9hzv64wjf44nff4ah4i.narinfo.gz", "References",
                        lambda value: "00000000000000000000000000000000-synthetic"))
run_case("PAM libpamc retained notice altered", "PAM", change_notice)
run_case("missing LZ4 DT_NEEDED", "LZ4", alter=lambda owners, elf, coords: elf["needed"].remove(coords[1]))
run_case("misassigned indexed runpath store path", "PAM",
         alter=lambda owners, elf, coords: runpath(elf, coords).update(store_path="/nix/store/synthetic"))
run_case("false candidate package output", "LZ4",
         alter=lambda owners, elf, coords: owners[coords[0]]["observed_outputs"][0].update(output="out"))
run_case("false indexed registered NAR hash", "PAM",
         alter=lambda owners, elf, coords: owners[coords[0]].update(registered_nar_hash="sha256:" + 64 * "0"))
run_case("raw ELF search directory contradicts derived store owner path", "PAM",
         alter=lambda owners, elf, coords: runpath(elf, coords).update(directory="/nix/store/synthetic/lib"))
run_case("forged scanner owner name with unchanged ID", "LZ4",
         alter=lambda owners, elf, coords: runpath(elf, coords)["scanner_owner"].update(name="synthetic-other-package"))
run_case("wrong indexed record ID under trusted-looking map key", "PAM",
         alter=lambda owners, elf, coords: owners[coords[0]].update(id="0000000000000000"))
run_case("wrong scanner version on selected LZ4 directory", "LZ4",
         alter=lambda owners, elf, coords: runpath(elf, coords)["scanner_owner"].update(version="0.0"))
def equivalent_recompression(raw):
    p = raw / "ebb370ca83af193212df4dcbadcc5d87bc0de2f0.tar.gz"
    frozen = p.read_bytes()
    same_tar = gzip.decompress(frozen)
    repacked = gzip.compress(same_tar, compresslevel=1, mtime=0)
    assert repacked != frozen and gzip.decompress(repacked) == same_tar
    p.write_bytes(repacked)
run_case("equivalent source tar with changed locked gzip bytes", "LZ4", equivalent_recompression)

def alter_prior_receipt(name, relative, modify):
    with tempfile.TemporaryDirectory() as scratch:
        scratch = Path(scratch)
        for path in (module["SERVER_RECEIPT"], module["OWNER_RECEIPT"]):
            target = scratch / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((evidence / path).read_bytes())
        target = scratch / relative
        data = json.loads(target.read_bytes())
        modify(data)
        target.write_text(json.dumps(data))
        globals_["EVIDENCE"] = scratch
        globals_["RAW"] = raw
        try:
            module["main"]()
        except AssertionError as error:
            assert "Changed input receipt" in str(error)
            rejected.append((name, type(error).__name__))
        else:
            accepted.append(name)
        finally:
            globals_["EVIDENCE"] = evidence

alter_prior_receipt("modified prior ELF image identity", module["SERVER_RECEIPT"],
                    lambda data: data["image"].update(tag="synthetic"))
alter_prior_receipt("modified prior owner index identity", module["OWNER_RECEIPT"],
                    lambda data: data["owners"]["8ae522a13a2d824f"].update(name="synthetic"))
for name, args, setting in [
    ("python -O", ["-O"], {}),
    ("PYTHONOPTIMIZE=1", [], {"PYTHONOPTIMIZE": "1"}),
]:
    run = subprocess.run([sys.executable, "-B", *args, str(scope / "verify.py")], text=True,
                         capture_output=True, env={**os.environ, **setting}, check=False)
    assert run.returncode != 0 and not run.stdout
    assert "Run notice verification without Python optimization" in run.stderr
    rejected.append((name, "RuntimeError"))

print(json.dumps({"rejected": rejected, "accepted": accepted}, indent=2))
assert not accepted and len(rejected) == 21
