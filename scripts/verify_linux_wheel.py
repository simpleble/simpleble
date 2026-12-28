#!/usr/bin/env python3
"""Fail-closed verifier ensuring Linux simplepyble wheels bundle no external .so libs."""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import tempfile
import zipfile

FORBIDDEN_SUBSTRINGS = (
    "libsystemd",
    "libgcrypt",
    "libgpg-error",
    "libblkid",
    "libmount",
    "libuuid",
    "libcap",
    "liblz4",
    "liblzma",
    "libpcre2",
    "libselinux",
    "libaudit",
    "libapparmor",
    "libexpat",
)
EXT_ALLOWED_NEEDED_RE = re.compile(
    r"^(libdbus-1\.so\.3|libpthread\.so\..*|librt\.so\..*|libc\.so\..*|ld-linux.*\.so\..*|"
    r"libdl\.so\..*|libm\.so\..*|libgcc_s\.so\..*|libstdc\+\+\.so\..*)$"
)
SO_ENTRY_RE = re.compile(r"\.so(\.|$)")
EXTENSION_RE = re.compile(r"^simplepyble/_simplepyble[^/]*\.so$")
EXPECTED_ELF_MACHINES = {
    "x86_64": "Advanced Micro Devices X86-64",
    "aarch64": "AArch64",
    "i686": "Intel 80386",
}


def fail(wheel: pathlib.Path | str, message: str) -> None:
    raise SystemExit(f"ERROR [{wheel}]: {message}")


def elf_info(path: pathlib.Path) -> tuple[str, list[str], list[str]]:
    header = subprocess.run(
        ["readelf", "-h", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    machine_match = re.search(r"^\s*Machine:\s*(.+?)\s*$", header.stdout, re.MULTILINE)
    if not machine_match:
        raise RuntimeError(f"could not determine ELF machine for {path.name}")

    dynamic = subprocess.run(
        ["readelf", "-d", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    needed = re.findall(r"\(NEEDED\).*?\[([^\]]+)\]", dynamic.stdout)
    rpaths = re.findall(r"\((?:RPATH|RUNPATH)\).*?\[([^\]]+)\]", dynamic.stdout)
    return machine_match.group(1), needed, rpaths


def expected_machine_for_wheel(wheel: pathlib.Path) -> str | None:
    parts = wheel.stem.split("-")
    if len(parts) < 5:
        return None
    plat_tags = parts[-1].split(".")
    if not plat_tags or not all("manylinux" in tag for tag in plat_tags):
        return None
    machines = set()
    for tag in plat_tags:
        matched = next((m for arch, m in EXPECTED_ELF_MACHINES.items() if tag.endswith(f"_{arch}")), None)
        if matched is None:
            return None
        machines.add(matched)
    return next(iter(machines)) if len(machines) == 1 else None


def verify_wheel(wheel: pathlib.Path) -> None:
    if not wheel.is_file():
        fail(wheel, "wheel file does not exist")
    if "manylinux" not in wheel.name:
        fail(wheel, "expected a repaired manylinux wheel")

    expected_machine = expected_machine_for_wheel(wheel)
    if expected_machine is None:
        fail(wheel, "unrecognized manylinux wheel architecture")

    with zipfile.ZipFile(wheel) as zf:
        names = [n for n in zf.namelist() if not n.endswith("/")]
        bundled = sorted(n for n in names if n.startswith("simplepyble.libs/"))
        if bundled:
            fail(wheel, f"expected no bundled libraries in simplepyble.libs/, found {bundled}")

        ext_entries = sorted(n for n in names if EXTENSION_RE.match(n))
        if len(ext_entries) != 1:
            fail(wheel, f"expected exactly 1 _simplepyble extension, found {ext_entries}")
        ext_entry = ext_entries[0]

        unexpected_sos = sorted(
            n for n in names
            if SO_ENTRY_RE.search(pathlib.PurePosixPath(n).name) and n != ext_entry
        )
        if unexpected_sos:
            fail(wheel, f"unexpected shared object(s) in wheel: {unexpected_sos}")

        sbom_entries = [n for n in names if n.endswith(".dist-info/sboms/auditwheel.cdx.json")]
        for sbom_entry in sbom_entries:
            sbom = json.loads(zf.read(sbom_entry).decode("utf-8"))
            for comp in sbom.get("components", []):
                text = json.dumps(comp).lower()
                for forbidden in FORBIDDEN_SUBSTRINGS:
                    if forbidden in text:
                        fail(wheel, f"forbidden component '{forbidden}' in {sbom_entry}: {comp}")

        with tempfile.TemporaryDirectory() as tmp:
            ext_path = pathlib.Path(tmp) / pathlib.PurePosixPath(ext_entry).name
            ext_path.write_bytes(zf.read(ext_entry))
            ext_machine, ext_needed, ext_rpaths = elf_info(ext_path)
            print(
                f"{wheel.name}: {ext_entry} machine={ext_machine!r} "
                f"DT_NEEDED={ext_needed} RPATH={ext_rpaths}"
            )
            if ext_machine != expected_machine:
                fail(wheel, f"{ext_entry} ELF machine {ext_machine!r} != {expected_machine!r}")
            if "libdbus-1.so.3" not in ext_needed:
                fail(wheel, f"{ext_entry} does not reference system libdbus-1.so.3 (DT_NEEDED={ext_needed})")
            for lib in ext_needed:
                lower = lib.lower()
                for forbidden in FORBIDDEN_SUBSTRINGS:
                    if forbidden in lower:
                        fail(wheel, f"forbidden DT_NEEDED in {ext_entry}: {lib}")
                if not EXT_ALLOWED_NEEDED_RE.match(lib):
                    fail(wheel, f"unexpected DT_NEEDED in {ext_entry}: {lib}")
            for rpath in ext_rpaths:
                if "/tmp/" in rpath:
                    fail(wheel, f"{ext_entry} contains temporary RPATH/RUNPATH: {rpath}")


def main(argv: list[str]) -> int:
    if not argv:
        print("Usage: verify_linux_wheel.py <wheel>...", file=sys.stderr)
        return 2
    wheels = [pathlib.Path(p) for p in argv]
    for wheel in wheels:
        verify_wheel(wheel)
    print(f"Verified {len(wheels)} manylinux wheel(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
