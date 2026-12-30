#!/usr/bin/env python3
"""Generate a deterministic CycloneDX 1.6 JSON SBOM for the SimpleBLE Host SDK.

Uses only the Python 3.10+ standard library and reads exact declarations and
committed lockfiles from the repository so release SBOMs stay synchronized
with source without CI/dev-tool noise.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import subprocess
import sys
import urllib.parse
import uuid
from typing import Any

SUPPLIER_NAME = "The California Open Source Company LLC"
SUPPLIER_URL = "https://simpleble.org"
REPO_URL = "https://github.com/simpleble/simpleble"
NCSL_URL = "https://manylicenses.org/ncsl-1.0/"
NCSL_EXPRESSION = "LicenseRef-NCSL-1.0"
UUID_NAMESPACE = uuid.UUID("6f8d2b4e-8f54-4c6f-9b8b-2d4f0d8a5c11")

FIRST_PARTY_MODULES = (
    ("simpleble", "SimpleBLE C++ core library (native OS backends, simulator, and Dongl USB backend)"),
    ("simplecble", "SimpleCBLE C API wrapper over SimpleBLE"),
    ("simplebluez", "SimpleBluez D-Bus BlueZ wrapper (Linux)"),
    ("simpledbus", "SimpleDBus libdbus-1 wrapper (Linux)"),
    ("simplejni", "SimpleJNI internal JNI helper library (Android and JVM bindings)"),
    ("simpledroidbridge", "SimpleDroidBridge Android Java callback bridge"),
    ("simplepyble", "SimplePyBLE Python bindings"),
    ("simpleaible", "SimpleAIBLE MCP server, HTTP API, and agent skills"),
    ("simplersble", "SimpleRsBLE Rust bindings"),
    ("simplegoble", "SimpleGoBLE Go bindings"),
    ("simplejsble", "SimpleJSBLE Node.js / Electron bindings"),
    ("simplernble", "SimpleRnBLE React Native bindings"),
    ("simpledartble", "SimpleDartBLE Dart bindings"),
    ("simplefltble", "SimpleFltBLE Flutter bindings"),
    ("simplejavable", "SimpleJavaBLE Java bindings"),
    ("simpledroidble", "SimpleDroidBLE Kotlin Android bindings"),
    ("simplektble", "SimpleKtBLE Kotlin Multiplatform bindings"),
    ("simplektble-android-native", "SimpleKtBLE Android native AAR (embeds simpledroidbridge sources)"),
    ("simplesharpble", "SimpleSharpBLE .NET bindings"),
    ("simpleswiftble", "SimpleSwiftBLE Swift bindings"),
    ("simpledelphible", "SimpleDelphiBLE Delphi / Free Pascal bindings"),
)

# Fail-closed license registries for direct third-party dependencies.
# Adding a new direct dependency to any tracked manifest requires updating these maps.
PYPI_LICENSES = {
    "pybind11": "BSD-3-Clause",
    "fastmcp": "Apache-2.0",
    "fastapi": "MIT",
    "uvicorn": "BSD-3-Clause",
    "pydantic": "MIT",
}
CARGO_LICENSES = {
    "cxx": "MIT OR Apache-2.0",
    "tokio": "MIT",
    "tokio-stream": "MIT",
    "futures": "MIT OR Apache-2.0",
}
GO_LICENSES = {
    "github.com/ebitengine/purego": "Apache-2.0",
}
NPM_LICENSES = {
    "node-addon-api": "MIT",
    "react-native": "MIT",
    "react-native-nitro-modules": "MIT",
}
PUB_LICENSES = {
    "code_assets": "BSD-3-Clause",
    "ffi": "BSD-3-Clause",
    "hooks": "BSD-3-Clause",
    "meta": "BSD-3-Clause",
}
MAVEN_LICENSES = {
    "androidx.core:core-ktx": "Apache-2.0",
    "androidx.startup:startup-runtime": "Apache-2.0",
    "org.jetbrains.kotlinx:kotlinx-coroutines-core": "Apache-2.0",
    "org.jetbrains.kotlinx:atomicfu": "Apache-2.0",
    "com.facebook.react:react-android": "MIT",
}
ALLOWED_FLUTTER_DEPS = {"flutter", "simpledartble"}
ALLOWED_GRADLE_INTERNAL_LITERALS = {
    "org.simpleble:simpledroidbridge:${project.version}",
}
ALLOWED_GRADLE_INTERNAL_PROJECTS = {
    ":simplektble-android-native",
    ":react-native-nitro-modules",
}

FORBIDDEN_COMPONENTS = (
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
    "pytest",
    "twine",
    "auditwheel",
    "eslint",
    "ruff",
    "junit",
    "xunit",
    "ffigen",
    "typescript",
    "nitrogen",
    "cmake-js",
)


def read_text(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8")


def git_output(repo_root: pathlib.Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def normalize_timestamp(raw: str) -> str:
    parsed = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
    return parsed.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def spdx_license(expression_or_id: str) -> list[dict[str, Any]]:
    if any(token in expression_or_id for token in (" ", "(", ")", "LicenseRef-")):
        return [{"expression": expression_or_id}]
    return [{"license": {"id": expression_or_id}}]


def prop(name: str, value: str) -> dict[str, str]:
    return {"name": name, "value": value}


def strip_yaml_comment(line: str) -> str:
    in_quote: str | None = None
    for idx, ch in enumerate(line):
        if ch in ("'", '"') and (idx == 0 or line[idx - 1] != "\\"):
            if in_quote == ch:
                in_quote = None
            elif in_quote is None:
                in_quote = ch
        elif ch == "#" and in_quote is None:
            return line[:idx]
    return line


def parse_toml_string_array(text: str, section: str, key: str) -> list[str]:
    section_match = re.search(rf"^\[{re.escape(section)}\]\s*$(.*?)(?=^\[|\Z)", text, re.MULTILINE | re.DOTALL)
    if not section_match:
        raise SystemExit(f"ERROR: missing TOML section [{section}]")
    body = section_match.group(1)
    start_match = re.search(rf"^{re.escape(key)}\s*=\s*\[", body, re.MULTILINE)
    if not start_match:
        raise SystemExit(f"ERROR: missing TOML array '{key}' in [{section}]")
    # Walk forward quote-aware so brackets inside strings (e.g. "fastmcp[extra]") do not terminate the array.
    pos = start_match.end()
    in_quote: str | None = None
    end_pos: int | None = None
    while pos < len(body):
        ch = body[pos]
        if ch in ("'", '"') and (pos == 0 or body[pos - 1] != "\\"):
            if in_quote == ch:
                in_quote = None
            elif in_quote is None:
                in_quote = ch
        elif ch == "#" and in_quote is None:
            nl = body.find("\n", pos)
            pos = len(body) if nl == -1 else nl + 1
            continue
        elif ch == "]" and in_quote is None:
            end_pos = pos
            break
        pos += 1
    if end_pos is None:
        raise SystemExit(f"ERROR: unterminated TOML array '{key}' in [{section}]")
    raw_array = body[start_match.end() : end_pos]
    items: list[str] = []
    for raw_line in raw_array.splitlines():
        stripped = strip_yaml_comment(raw_line).strip().rstrip(",").strip()
        if not stripped:
            continue
        item_m = re.fullmatch(r'"([^"]+)"|\'([^\']+)\'', stripped)
        if not item_m:
            raise SystemExit(f"ERROR: unsupported TOML array entry in [{section}].{key}: {raw_line!r}")
        items.append(item_m.group(1) if item_m.group(1) is not None else item_m.group(2))
    if not items:
        raise SystemExit(f"ERROR: empty TOML array [{section}].{key}")
    return items


def parse_cargo_direct_deps(cargo_toml: pathlib.Path) -> list[str]:
    text = read_text(cargo_toml)
    if re.search(r"^\[(?:dependencies\.|target\.)", text, re.MULTILINE):
        raise SystemExit(f"ERROR: unsupported Cargo dependency subtable in {cargo_toml}")
    match = re.search(r"^\[dependencies\]\s*$(.*?)(?=^\[|\Z)", text, re.MULTILINE | re.DOTALL)
    if not match:
        raise SystemExit(f"ERROR: missing [dependencies] in {cargo_toml}")
    deps: list[str] = []
    for line in match.group(1).splitlines():
        stripped = line.split("#", 1)[0].strip()
        if not stripped:
            continue
        key_match = re.match(r"^([A-Za-z0-9_-]+)\s*=", stripped)
        if not key_match:
            raise SystemExit(f"ERROR: unexpected line in [dependencies] of {cargo_toml}: {line!r}")
        deps.append(key_match.group(1))
    if not deps:
        raise SystemExit(f"ERROR: no dependencies found in {cargo_toml}")
    return deps


def parse_cargo_lock_versions(cargo_lock: pathlib.Path, wanted: set[str]) -> dict[str, str]:
    text = read_text(cargo_lock)
    versions: dict[str, list[str]] = {}
    for block in re.split(r"^\[\[package\]\]\s*$", text, flags=re.MULTILINE)[1:]:
        name_m = re.search(r'^name\s*=\s*"([^"]+)"', block, re.MULTILINE)
        ver_m = re.search(r'^version\s*=\s*"([^"]+)"', block, re.MULTILINE)
        if name_m and ver_m and name_m.group(1) in wanted:
            versions.setdefault(name_m.group(1), []).append(ver_m.group(1))
    resolved: dict[str, str] = {}
    for name in sorted(wanted):
        found = versions.get(name, [])
        if len(found) != 1:
            raise SystemExit(f"ERROR: expected exactly 1 version of '{name}' in {cargo_lock}, found {found}")
        resolved[name] = found[0]
    return resolved


def parse_fmt_metadata(repo_root: pathlib.Path) -> tuple[str, str]:
    readme = read_text(repo_root / "dependencies" / "README")
    commit_m = re.search(r"Upstream commit:\s*([0-9a-f]{40})", readme)
    if not commit_m:
        raise SystemExit("ERROR: could not find fmt upstream commit in dependencies/README")
    core_h = read_text(repo_root / "dependencies" / "internal" / "include" / "fmt" / "core.h")
    ver_m = re.search(r"^#define\s+FMT_VERSION\s+(\d+)\s*$", core_h, re.MULTILINE)
    if not ver_m:
        raise SystemExit("ERROR: could not find FMT_VERSION in dependencies/internal/include/fmt/core.h")
    raw = int(ver_m.group(1))
    version = f"{raw // 10000}.{(raw // 100) % 100}.{raw % 100}"
    return version, commit_m.group(1)


def parse_nanopb_metadata(repo_root: pathlib.Path) -> tuple[str, str]:
    pb_h = read_text(repo_root / "dependencies" / "internal" / "include" / "nanopb" / "pb.h")
    ver_m = re.search(r'^#define\s+NANOPB_VERSION\s+"([^"]+)"', pb_h, re.MULTILINE)
    if not ver_m:
        raise SystemExit("ERROR: could not find NANOPB_VERSION in dependencies/internal/include/nanopb/pb.h")
    runtime_version = ver_m.group(1).removeprefix("nanopb-")
    gen_h = read_text(repo_root / "simpleble" / "src" / "backends" / "dongl" / "protocol" / "simpleble.pb.h")
    gen_m = re.search(r"Generated by\s+(nanopb-[^\s*]+)", gen_h)
    generator_version = gen_m.group(1) if gen_m else "unknown"
    return runtime_version, generator_version


def parse_dbus_metadata(repo_root: pathlib.Path) -> tuple[str, str]:
    action = read_text(repo_root / ".github" / "actions" / "build-dbus-full" / "action.yml")
    hash_m = re.search(r"DBUS_HASH=([0-9a-f]{40})", action)
    ver_m = re.search(r"Pinning DBus to\s+([0-9]+\.[0-9]+\.[0-9]+)", action)
    if not hash_m or not ver_m:
        raise SystemExit("ERROR: could not parse D-Bus pin from .github/actions/build-dbus-full/action.yml")
    return ver_m.group(1), hash_m.group(1)


def parse_req_name_and_spec(req: str) -> tuple[str, str, str]:
    base = req.split(";", 1)[0].strip()
    match = re.fullmatch(r"([A-Za-z0-9._-]+)(\[[^\]]+\])?\s*(.*)", base)
    if not match:
        raise SystemExit(f"ERROR: could not parse Python requirement: {req!r}")
    name = match.group(1).lower()
    extras = match.group(2) or ""
    constraint = match.group(3).strip()
    return name, extras, constraint


def parse_go_requires(go_mod: pathlib.Path) -> list[tuple[str, str]]:
    text = read_text(go_mod)
    requires: list[tuple[str, str]] = []
    in_block = False
    for raw_line in text.splitlines():
        cleaned = raw_line.split("//", 1)[0].strip()
        if not cleaned:
            continue
        if in_block:
            if cleaned == ")":
                in_block = False
                continue
            parts = cleaned.split()
            if len(parts) != 2:
                raise SystemExit(f"ERROR: unexpected go.mod require block entry: {raw_line!r}")
            requires.append((parts[0], parts[1]))
            continue
        if re.match(r"^require\s*\($", cleaned):
            in_block = True
            continue
        if cleaned.startswith("require"):
            parts = cleaned.split()
            if len(parts) != 3 or parts[0] != "require":
                raise SystemExit(f"ERROR: unexpected go.mod require line: {raw_line!r}")
            requires.append((parts[1], parts[2]))
    if in_block:
        raise SystemExit(f"ERROR: unterminated require block in {go_mod}")
    if not requires:
        raise SystemExit(f"ERROR: no require entries found in {go_mod}")
    return requires


def parse_pubspec_dependencies(pubspec: pathlib.Path) -> dict[str, str]:
    lines = read_text(pubspec).splitlines()
    deps: dict[str, str] = {}
    found_section = False
    in_deps = False
    current_key: str | None = None
    for raw_line in lines:
        cleaned = strip_yaml_comment(raw_line).rstrip()
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip())
        stripped = cleaned.strip()
        if indent == 0:
            in_deps = stripped == "dependencies:"
            if in_deps:
                found_section = True
            current_key = None
            continue
        if not in_deps:
            continue
        if indent == 2:
            if ":" not in stripped:
                raise SystemExit(f"ERROR: unexpected dependencies entry in {pubspec}: {raw_line!r}")
            key, val = stripped.split(":", 1)
            current_key = key.strip()
            deps[current_key] = val.strip().strip('"').strip("'")
        elif indent == 4 and current_key:
            if ":" not in stripped:
                raise SystemExit(f"ERROR: unexpected nested dependency entry in {pubspec}: {raw_line!r}")
            subk, subv = stripped.split(":", 1)
            if subk.strip() == "sdk":
                deps[current_key] = f"sdk:{subv.strip()}"
            elif deps[current_key]:
                raise SystemExit(f"ERROR: unexpected nested key under '{current_key}' in {pubspec}: {raw_line!r}")
        else:
            raise SystemExit(f"ERROR: unsupported indentation in dependencies of {pubspec}: {raw_line!r}")
    if not found_section or not deps:
        raise SystemExit(f"ERROR: missing or empty dependencies section in {pubspec}")
    return deps


def parse_gradle_catalog(catalog: pathlib.Path) -> dict[str, tuple[str, str]]:
    text = read_text(catalog)
    versions_m = re.search(r"^\[versions\]\s*$(.*?)(?=^\[|\Z)", text, re.MULTILINE | re.DOTALL)
    libs_m = re.search(r"^\[libraries\]\s*$(.*?)(?=^\[|\Z)", text, re.MULTILINE | re.DOTALL)
    if not versions_m or not libs_m:
        raise SystemExit(f"ERROR: missing [versions] or [libraries] in {catalog}")
    versions: dict[str, str] = {}
    for line in versions_m.group(1).splitlines():
        m = re.match(r'^([A-Za-z0-9._-]+)\s*=\s*"([^"]+)"', line.strip())
        if m:
            versions[m.group(1)] = m.group(2)
    libraries: dict[str, tuple[str, str]] = {}
    for line in libs_m.group(1).splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        alias_m = re.match(r"^([A-Za-z0-9._-]+)\s*=\s*\{(.*)\}$", stripped)
        if not alias_m:
            continue
        body = alias_m.group(2)
        group_m = re.search(r'group\s*=\s*"([^"]+)"', body)
        name_m = re.search(r'name\s*=\s*"([^"]+)"', body)
        ver_ref_m = re.search(r'version\.ref\s*=\s*"([^"]+)"', body)
        ver_lit_m = re.search(r'version\s*=\s*"([^"]+)"', body)
        if not (group_m and name_m):
            continue
        coord = f"{group_m.group(1)}:{name_m.group(1)}"
        if ver_ref_m:
            ver = versions[ver_ref_m.group(1)]
        elif ver_lit_m:
            ver = ver_lit_m.group(1)
        else:
            raise SystemExit(f"ERROR: missing version for library '{alias_m.group(1)}' in {catalog}")
        libraries[alias_m.group(1).replace("-", ".")] = (coord, ver)
    return libraries


def parse_gradle_runtime_libs(
    build_gradle: pathlib.Path,
    catalog: dict[str, tuple[str, str]] | None = None,
) -> list[tuple[str, str]]:
    text = read_text(build_gradle)
    in_test_block = False
    brace_depth = 0
    results: list[tuple[str, str]] = []
    seen: set[str] = set()
    dep_re = re.compile(
        r"^\s*(?!test(?:[A-Z]|$)|androidTest(?:[A-Z]|$)|explicitApi\b)"
        r"(?:api|implementation|compileOnly|runtimeOnly|"
        r"[a-z][A-Za-z0-9]*(?:Api|Implementation|CompileOnly|RuntimeOnly))"
        r"(?:\s*\((.+)\)|\s+(.+))\s*$"
    )
    for raw_line in text.splitlines():
        stripped = raw_line.split("//", 1)[0].strip()
        if not stripped:
            continue
        if re.search(r"(?:commonTest|androidDeviceTest|test)\b.*\.dependencies\s*\{", stripped):
            in_test_block = True
            brace_depth = stripped.count("{") - stripped.count("}")
            continue
        if in_test_block:
            brace_depth += stripped.count("{") - stripped.count("}")
            if brace_depth <= 0:
                in_test_block = False
            continue
        dep_m = dep_re.match(stripped)
        if not dep_m:
            continue
        arg = (dep_m.group(1) if dep_m.group(1) is not None else dep_m.group(2)).strip()
        alias_m = re.fullmatch(r"libs\.([A-Za-z0-9._-]+)", arg)
        if alias_m:
            alias = alias_m.group(1)
            if not catalog or alias not in catalog:
                raise SystemExit(f"ERROR: alias libs.{alias} in {build_gradle} not found in version catalog")
            coord, ver = catalog[alias]
            if coord not in seen:
                seen.add(coord)
                results.append((coord, ver))
            continue
        proj_m = re.fullmatch(r'project\(\s*["\']([^"\']+)["\']\s*\)', arg)
        if proj_m:
            if proj_m.group(1) not in ALLOWED_GRADLE_INTERNAL_PROJECTS:
                raise SystemExit(f"ERROR: unmapped Gradle project dependency {arg!r} in {build_gradle}")
            continue
        lit_m = re.fullmatch(r'["\']([^"\']+)["\']', arg)
        if lit_m:
            coord = lit_m.group(1)
            if coord in ALLOWED_GRADLE_INTERNAL_LITERALS:
                continue
            parts = coord.split(":")
            if len(parts) not in (2, 3):
                raise SystemExit(f"ERROR: unsupported Gradle coordinate {coord!r} in {build_gradle}")
            base_coord = f"{parts[0]}:{parts[1]}"
            ver = parts[2] if len(parts) == 3 else ""
            if base_coord not in MAVEN_LICENSES:
                raise SystemExit(f"ERROR: unmapped Gradle literal dependency '{base_coord}' in {build_gradle}")
            if base_coord not in seen:
                seen.add(base_coord)
                results.append((base_coord, ver))
            continue
        raise SystemExit(f"ERROR: unsupported Gradle dependency syntax in {build_gradle}: {raw_line!r}")
    if not results:
        raise SystemExit(f"ERROR: no runtime third-party dependencies found in {build_gradle}")
    return results


def build_sbom(
    repo_root: pathlib.Path,
    version: str,
    commit: str,
    timestamp: str,
) -> dict[str, Any]:
    root_ref = f"simpleble-host-sdk@{version}"
    license_url = f"{REPO_URL}/blob/{commit}/LICENSE.md"
    components: list[dict[str, Any]] = []
    deps_map: dict[str, set[str]] = {root_ref: set()}

    def add_component(comp: dict[str, Any]) -> str:
        ref = comp["bom-ref"]
        components.append(comp)
        deps_map.setdefault(ref, set())
        return ref

    def link(parent_ref: str, child_ref: str) -> None:
        deps_map.setdefault(parent_ref, set()).add(child_ref)

    # 1. First-party monorepo libraries and language bindings.
    fp_refs: dict[str, str] = {}
    for name, description in FIRST_PARTY_MODULES:
        ref = add_component(
            {
                "type": "library",
                "bom-ref": f"org.simpleble:{name}@{version}",
                "group": "org.simpleble",
                "name": name,
                "version": version,
                "description": description,
                "supplier": {"name": SUPPLIER_NAME, "url": [SUPPLIER_URL]},
                "licenses": spdx_license(NCSL_EXPRESSION),
                "properties": [
                    prop("simpleble:role", "first-party"),
                    prop("simpleble:license-url", NCSL_URL),
                ],
            }
        )
        fp_refs[name] = ref
        link(root_ref, ref)

    kvn_mit_ref = add_component(
        {
            "type": "library",
            "bom-ref": f"org.simpleble:kvn-mit-headers@{version}",
            "group": "org.simpleble",
            "name": "kvn-mit-headers",
            "version": version,
            "description": (
                "First-party utility headers carrying SPDX-License-Identifier: MIT "
                "(kvn_safe_callback.hpp, kvn_scheduler.hpp, kvn_threadrunner.hpp)."
            ),
            "copyright": "Copyright (c) 2022 Kevin Dewald <kevin@dewald.me>",
            "supplier": {"name": SUPPLIER_NAME, "url": [SUPPLIER_URL]},
            "licenses": spdx_license("MIT"),
            "properties": [
                prop("simpleble:role", "first-party-mit"),
                prop(
                    "simpleble:path",
                    "dependencies/external/kvn/kvn_safe_callback.hpp, "
                    "simpleble/src/external/kvn_safe_callback.hpp, "
                    "simpleble/src/external/kvn_scheduler.hpp, "
                    "simpleble/src/external/kvn_threadrunner.hpp",
                ),
            ],
        }
    )
    link(fp_refs["simpleble"], kvn_mit_ref)

    # Internal first-party relationships matching CMake/Gradle build files.
    for binding in (
        "simplecble",
        "simplepyble",
        "simplersble",
        "simplegoble",
        "simplejsble",
        "simplernble",
        "simpledartble",
        "simplejavable",
        "simpledroidble",
        "simplektble",
        "simplektble-android-native",
        "simplesharpble",
        "simpleswiftble",
        "simpledelphible",
    ):
        link(fp_refs[binding], fp_refs["simpleble"])
    for c_consumer in ("simplegoble", "simplesharpble", "simpleswiftble", "simpledelphible", "simpledartble", "simplektble"):
        link(fp_refs[c_consumer], fp_refs["simplecble"])
    link(fp_refs["simpleble"], fp_refs["simplebluez"])
    link(fp_refs["simplebluez"], fp_refs["simpledbus"])
    for jni_consumer in ("simpleble", "simplejavable", "simpledroidble", "simplektble", "simplektble-android-native"):
        link(fp_refs[jni_consumer], fp_refs["simplejni"])
    for bridge_consumer in ("simpledroidble", "simplektble-android-native", "simplefltble", "simplernble"):
        link(fp_refs[bridge_consumer], fp_refs["simpledroidbridge"])
    link(fp_refs["simplektble"], fp_refs["simplektble-android-native"])
    link(fp_refs["simpleaible"], fp_refs["simplepyble"])
    link(fp_refs["simplefltble"], fp_refs["simpledartble"])

    # 2. Core vendored third-party components.
    fmt_version, fmt_commit = parse_fmt_metadata(repo_root)
    fmt_ref = add_component(
        {
            "type": "library",
            "bom-ref": f"pkg:github/fmtlib/fmt@{fmt_commit}",
            "name": "fmt",
            "version": fmt_version,
            "description": "Header-only C++ formatting library vendored unmodified in dependencies/internal/include/fmt/.",
            "scope": "required",
            "copyright": "Copyright (c) 2012 - present, Victor Zverovich and {fmt} contributors",
            "purl": f"pkg:github/fmtlib/fmt@{fmt_commit}",
            "licenses": spdx_license("MIT"),
            "externalReferences": [
                {"type": "vcs", "url": "https://github.com/fmtlib/fmt"},
            ],
            "properties": [
                prop("simpleble:role", "vendored-core"),
                prop("simpleble:linkage", "static-header-only"),
                prop("simpleble:path", "dependencies/internal/include/fmt/"),
                prop("simpleble:license-file", "dependencies/internal/include/fmt/LICENSE"),
                prop("simpleble:upstream-commit", fmt_commit),
            ],
        }
    )
    link(fp_refs["simpleble"], fmt_ref)

    nanopb_version, nanopb_generator = parse_nanopb_metadata(repo_root)
    nanopb_vcs = urllib.parse.quote("https://github.com/nanopb/nanopb", safe="")
    nanopb_ref = add_component(
        {
            "type": "library",
            "bom-ref": f"pkg:generic/nanopb@{nanopb_version}",
            "name": "nanopb",
            "version": nanopb_version,
            "description": (
                "Protocol Buffers for C vendored in dependencies/internal/{include,src}/nanopb/ "
                "and compiled into simpleble for the Dongl serial wire protocol. "
                "Includes Markus Kuhn's UTF-8 validation snippet in pb_common.c "
                "(#ifdef PB_VALIDATE_UTF8, disabled in default builds, MIT / Short code license)."
            ),
            "scope": "required",
            "copyright": (
                "Copyright (c) 2011 Petteri Aimonen <jpa at nanopb.mail.kapsi.fi>; "
                "embedded UTF-8 validation snippet Copyright Markus Kuhn (2005-03-30)"
            ),
            "purl": f"pkg:generic/nanopb@{nanopb_version}?vcs_url={nanopb_vcs}",
            "licenses": spdx_license("Zlib AND MIT"),
            "externalReferences": [
                {"type": "vcs", "url": "https://github.com/nanopb/nanopb"},
            ],
            "properties": [
                prop("simpleble:role", "vendored-core"),
                prop("simpleble:linkage", "static-compiled"),
                prop("simpleble:path", "dependencies/internal/include/nanopb/, dependencies/internal/src/nanopb/"),
                prop("simpleble:license-file", "dependencies/internal/include/nanopb/LICENSE.txt"),
                prop("simpleble:pb-generator-version", nanopb_generator),
                prop(
                    "simpleble:local-modifications",
                    "manual #include \"nanopb/...\" paths marked inline in pb_common.c, pb_decode.c, pb_encode.c; "
                    "buf != NULL guard before memcpy in pb_encode.c buf_write() (commit d972dc37, not marked inline)",
                ),
            ],
        }
    )
    link(fp_refs["simpleble"], nanopb_ref)

    # 3. Linux-only dynamically linked system library (runtime version comes from the host OS).
    dbus_ci_version, dbus_ci_commit = parse_dbus_metadata(repo_root)
    dbus_vcs = urllib.parse.quote("https://gitlab.freedesktop.org/dbus/dbus", safe="")
    dbus_ref = add_component(
        {
            "type": "library",
            "bom-ref": "platform:linux/libdbus-1",
            "name": "libdbus-1",
            "description": (
                "Host system D-Bus client library dynamically linked on Linux only (libdbus-1.so.3). "
                "Not bundled in official Linux wheels, npm prebuilds, pub.dev prebuilds, or native shared libraries. "
                "Runtime version is provided by the target Linux distribution."
            ),
            "scope": "optional",
            "purl": f"pkg:generic/libdbus-1?vcs_url={dbus_vcs}",
            "licenses": spdx_license("AFL-2.1 AND TCL AND LicenseRef-pycrypto-orig"),
            "externalReferences": [
                {"type": "vcs", "url": "https://gitlab.freedesktop.org/dbus/dbus"},
                {"type": "license", "url": "https://opensource.org/license/afl-2-1-php"},
            ],
            "properties": [
                prop("simpleble:role", "platform-system-library"),
                prop("simpleble:platform", "linux"),
                prop("simpleble:linkage", "dynamic-host-system"),
                prop("simpleble:bundled", "false"),
                prop("simpleble:upstream-license", "(AFL-2.1 OR GPL-2.0-or-later) AND TCL AND LicenseRef-pycrypto-orig"),
                prop("simpleble:license-election", "AFL-2.1 (GPL-2.0-or-later NOT elected)"),
                prop("simpleble:ci-build-version", dbus_ci_version),
                prop("simpleble:ci-build-ref", dbus_ci_commit),
            ],
        }
    )
    link(fp_refs["simpledbus"], dbus_ref)

    # 4. Direct third-party binding dependencies (no CI/dev/test tools).
    third_party_refs: dict[str, str] = {}

    def ensure_component(key: str, comp: dict[str, Any]) -> str:
        if key not in third_party_refs:
            third_party_refs[key] = add_component(comp)
        return third_party_refs[key]

    # SimplePyBLE: pybind11 is a header-only build requirement compiled into _simplepyble.
    root_pyproject = read_text(repo_root / "pyproject.toml")
    build_reqs = parse_toml_string_array(root_pyproject, "build-system", "requires")
    found_pybind11 = False
    for req in build_reqs:
        pkg_name, extras, constraint = parse_req_name_and_spec(req)
        if pkg_name != "pybind11":
            continue
        found_pybind11 = True
        props = [
            prop("simpleble:role", "compiled-header-dependency"),
            prop("simpleble:version-constraint", constraint or "unpinned"),
        ]
        if extras:
            props.append(prop("simpleble:extras", extras))
        ref = ensure_component(
            f"pypi:{pkg_name}",
            {
                "type": "library",
                "bom-ref": f"pkg:pypi/{pkg_name}",
                "name": pkg_name,
                "description": "Header-only C++/Python binding library compiled into the _simplepyble native extension.",
                "scope": "optional",
                "purl": f"pkg:pypi/{pkg_name}",
                "licenses": spdx_license(PYPI_LICENSES[pkg_name]),
                "properties": props,
            },
        )
        link(fp_refs["simplepyble"], ref)
    if not found_pybind11:
        raise SystemExit("ERROR: expected pybind11 in pyproject.toml [build-system].requires")

    # SimpleAIBLE: direct Python runtime dependencies from simpleaible/pyproject.toml.
    aible_pyproject = read_text(repo_root / "simpleaible" / "pyproject.toml")
    aible_deps_found = 0
    for req in parse_toml_string_array(aible_pyproject, "project", "dependencies"):
        pkg_name, extras, constraint = parse_req_name_and_spec(req)
        if pkg_name == "simplepyble":
            for comp in components:
                if comp["bom-ref"] == fp_refs["simpleaible"]:
                    comp["properties"].append(prop("simpleble:simplepyble-constraint", constraint or "unpinned"))
                    break
            continue
        if pkg_name not in PYPI_LICENSES:
            raise SystemExit(f"ERROR: unmapped SimpleAIBLE dependency '{pkg_name}' in simpleaible/pyproject.toml")
        aible_deps_found += 1
        props = [
            prop("simpleble:role", "direct-binding-runtime"),
            prop("simpleble:version-constraint", constraint or "unpinned"),
        ]
        if extras:
            props.append(prop("simpleble:extras", extras))
        ref = ensure_component(
            f"pypi:{pkg_name}",
            {
                "type": "library",
                "bom-ref": f"pkg:pypi/{pkg_name}",
                "name": pkg_name,
                "scope": "optional",
                "purl": f"pkg:pypi/{pkg_name}",
                "licenses": spdx_license(PYPI_LICENSES[pkg_name]),
                "properties": props,
            },
        )
        link(fp_refs["simpleaible"], ref)
    if aible_deps_found == 0:
        raise SystemExit("ERROR: no external runtime dependencies found in simpleaible/pyproject.toml")

    # SimpleRsBLE: direct Cargo runtime dependencies locked in Cargo.lock.
    cargo_deps = parse_cargo_direct_deps(repo_root / "Cargo.toml")
    for name in cargo_deps:
        if name not in CARGO_LICENSES:
            raise SystemExit(f"ERROR: unmapped Cargo dependency '{name}' in Cargo.toml")
    cargo_versions = parse_cargo_lock_versions(repo_root / "Cargo.lock", set(cargo_deps))
    for name in cargo_deps:
        ver = cargo_versions[name]
        ref = ensure_component(
            f"cargo:{name}@{ver}",
            {
                "type": "library",
                "bom-ref": f"pkg:cargo/{name}@{ver}",
                "name": name,
                "version": ver,
                "scope": "optional",
                "purl": f"pkg:cargo/{name}@{ver}",
                "licenses": spdx_license(CARGO_LICENSES[name]),
                "properties": [prop("simpleble:role", "direct-binding-runtime")],
            },
        )
        link(fp_refs["simplersble"], ref)

    # SimpleGoBLE: direct Go module dependencies from simplegoble/go.mod.
    for mod, ver in parse_go_requires(repo_root / "simplegoble" / "go.mod"):
        if mod not in GO_LICENSES:
            raise SystemExit(f"ERROR: unmapped Go dependency '{mod}' in simplegoble/go.mod")
        purl = f"pkg:golang/{mod}@{ver}"
        ref = ensure_component(
            purl,
            {
                "type": "library",
                "bom-ref": purl,
                "name": mod,
                "version": ver,
                "scope": "optional",
                "purl": purl,
                "licenses": spdx_license(GO_LICENSES[mod]),
                "properties": [prop("simpleble:role", "direct-binding-runtime")],
            },
        )
        link(fp_refs["simplegoble"], ref)

    # SimpleJSBLE: node-addon-api header wrapper compiled into simplejsble.node.
    js_pkg = json.loads(read_text(repo_root / "simplejsble" / "package.json"))
    js_lock = json.loads(read_text(repo_root / "simplejsble" / "package-lock.json"))
    if js_pkg.get("dependencies") or js_pkg.get("optionalDependencies") or js_pkg.get("bundledDependencies") or js_pkg.get("bundleDependencies"):
        raise SystemExit(
            f"ERROR: unexpected runtime/optional/bundled dependencies in simplejsble/package.json: "
            f"{js_pkg.get('dependencies') or js_pkg.get('optionalDependencies') or js_pkg.get('bundledDependencies') or js_pkg.get('bundleDependencies')}"
        )
    if "node-addon-api" not in js_pkg.get("devDependencies", {}):
        raise SystemExit("ERROR: expected node-addon-api in simplejsble/package.json devDependencies")
    js_ver = js_lock["packages"]["node_modules/node-addon-api"]["version"]
    js_purl = f"pkg:npm/node-addon-api@{js_ver}"
    js_ref = ensure_component(
        js_purl,
        {
            "type": "library",
            "bom-ref": js_purl,
            "name": "node-addon-api",
            "version": js_ver,
            "description": "Header-only C++ Node-API wrapper compiled into the simplejsble.node native addon.",
            "scope": "optional",
            "purl": js_purl,
            "licenses": spdx_license(NPM_LICENSES["node-addon-api"]),
            "properties": [
                prop("simpleble:role", "compiled-header-dependency"),
                prop("simpleble:version-constraint", js_pkg["devDependencies"]["node-addon-api"]),
            ],
        },
    )
    link(fp_refs["simplejsble"], js_ref)

    # SimpleRnBLE: peer dependencies from package.json (consumer-supplied) + Android Gradle dep.
    rn_pkg = json.loads(read_text(repo_root / "simplernble" / "package.json"))
    rn_lock = json.loads(read_text(repo_root / "simplernble" / "package-lock.json"))
    if rn_pkg.get("dependencies") or rn_pkg.get("optionalDependencies") or rn_pkg.get("bundledDependencies") or rn_pkg.get("bundleDependencies"):
        raise SystemExit(
            f"ERROR: unexpected runtime/optional/bundled dependencies in simplernble/package.json: "
            f"{rn_pkg.get('dependencies') or rn_pkg.get('optionalDependencies') or rn_pkg.get('bundledDependencies') or rn_pkg.get('bundleDependencies')}"
        )
    rn_peers = rn_pkg.get("peerDependencies", {})
    if not rn_peers:
        raise SystemExit("ERROR: expected peerDependencies in simplernble/package.json")
    for name, constraint in sorted(rn_peers.items()):
        if name not in NPM_LICENSES:
            raise SystemExit(f"ERROR: unmapped SimpleRnBLE peerDependency '{name}' in simplernble/package.json")
        dev_ver = rn_lock["packages"][f"node_modules/{name}"]["version"]
        purl = f"pkg:npm/{name}"
        ref = ensure_component(
            purl,
            {
                "type": "library",
                "bom-ref": purl,
                "name": name,
                "description": "Peer dependency supplied by the consuming React Native application.",
                "scope": "optional",
                "purl": purl,
                "licenses": spdx_license(NPM_LICENSES[name]),
                "properties": [
                    prop("simpleble:role", "direct-binding-peer"),
                    prop("simpleble:version-constraint", constraint),
                    prop("simpleble:dev-lockfile-version", dev_ver),
                ],
            },
        )
        link(fp_refs["simplernble"], ref)

    for coord, ver in parse_gradle_runtime_libs(repo_root / "simplernble" / "android" / "build.gradle"):
        group, artifact = coord.split(":", 1)
        purl = f"pkg:maven/{group}/{artifact}" + (f"@{ver}" if ver else "")
        comp: dict[str, Any] = {
            "type": "library",
            "bom-ref": purl,
            "group": group,
            "name": artifact,
            "description": "Android dependency supplied by the consuming React Native application.",
            "scope": "optional",
            "purl": purl,
            "licenses": spdx_license(MAVEN_LICENSES[coord]),
            "properties": [
                prop("simpleble:role", "direct-binding-peer"),
                prop("simpleble:version-constraint", ver or "host-provided"),
            ],
        }
        if ver:
            comp["version"] = ver
        link(fp_refs["simplernble"], ensure_component(purl, comp))

    # SimpleDartBLE: direct runtime dependencies from pubspec.yaml (pubspec.lock is gitignored).
    dart_deps = parse_pubspec_dependencies(repo_root / "simpledartble" / "pubspec.yaml")
    for name in sorted(dart_deps):
        if name not in PUB_LICENSES:
            raise SystemExit(f"ERROR: unmapped SimpleDartBLE dependency '{name}' in simpledartble/pubspec.yaml")
        purl = f"pkg:pub/{name}"
        ref = ensure_component(
            purl,
            {
                "type": "library",
                "bom-ref": purl,
                "name": name,
                "scope": "optional",
                "purl": purl,
                "licenses": spdx_license(PUB_LICENSES[name]),
                "properties": [
                    prop("simpleble:role", "direct-binding-runtime"),
                    prop("simpleble:version-constraint", dart_deps[name] or "unpinned"),
                ],
            },
        )
        link(fp_refs["simpledartble"], ref)

    # SimpleFltBLE: validate all declared dependencies explicitly.
    flt_deps = parse_pubspec_dependencies(repo_root / "simplefltble" / "pubspec.yaml")
    unexpected_flt = sorted(set(flt_deps) - ALLOWED_FLUTTER_DEPS)
    if unexpected_flt:
        raise SystemExit(f"ERROR: unmapped SimpleFltBLE dependency(ies) in simplefltble/pubspec.yaml: {unexpected_flt}")
    if "flutter" not in flt_deps or "simpledartble" not in flt_deps:
        raise SystemExit(f"ERROR: expected flutter and simpledartble in simplefltble/pubspec.yaml, found {sorted(flt_deps)}")
    flt_text = read_text(repo_root / "simplefltble" / "pubspec.yaml")
    flt_m = re.search(r'^\s+flutter:\s*"([^"]+)"', flt_text, re.MULTILINE)
    flt_constraint = flt_m.group(1) if flt_m else "unspecified"
    flt_sdk_ref = ensure_component(
        "framework:flutter-sdk",
        {
            "type": "framework",
            "bom-ref": "framework:flutter-sdk",
            "name": "flutter",
            "description": "External Flutter SDK required by SimpleFltBLE (not bundled).",
            "scope": "optional",
            "licenses": spdx_license("BSD-3-Clause"),
            "properties": [
                prop("simpleble:role", "external-sdk-framework"),
                prop("simpleble:version-constraint", flt_constraint),
            ],
        },
    )
    link(fp_refs["simplefltble"], flt_sdk_ref)

    # SimpleDroidBLE & SimpleKtBLE: runtime Maven dependencies from Gradle catalogs.
    for binding_name, catalog_rel, gradle_rel in (
        (
            "simpledroidble",
            "simpledroidble/gradle/libs.versions.toml",
            "simpledroidble/simpledroidble/build.gradle.kts",
        ),
        (
            "simplektble",
            "simplektble/gradle/libs.versions.toml",
            "simplektble/simplektble/build.gradle.kts",
        ),
    ):
        catalog = parse_gradle_catalog(repo_root / catalog_rel)
        for coord, ver in parse_gradle_runtime_libs(repo_root / gradle_rel, catalog):
            if coord not in MAVEN_LICENSES:
                raise SystemExit(f"ERROR: unmapped Gradle dependency '{coord}' in {gradle_rel}")
            group, artifact = coord.split(":", 1)
            purl = f"pkg:maven/{group}/{artifact}@{ver}"
            ref = ensure_component(
                purl,
                {
                    "type": "library",
                    "bom-ref": purl,
                    "group": group,
                    "name": artifact,
                    "version": ver,
                    "scope": "optional",
                    "purl": purl,
                    "licenses": spdx_license(MAVEN_LICENSES[coord]),
                    "properties": [prop("simpleble:role", "direct-binding-runtime")],
                },
            )
            link(fp_refs[binding_name], ref)

    root_purl = f"pkg:github/simpleble/simpleble@{commit if '-dev' in version else f'v{version}'}"
    serial = str(uuid.uuid5(UUID_NAMESPACE, f"simpleble:{version}:{commit}"))

    dependencies = [
        {"ref": ref, "dependsOn": sorted(children)}
        for ref, children in sorted(deps_map.items())
        if children
    ]

    sbom: dict[str, Any] = {
        "$schema": "http://cyclonedx.org/schema/bom-1.6.schema.json",
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "serialNumber": f"urn:uuid:{serial}",
        "version": 1,
        "metadata": {
            "timestamp": timestamp,
            "tools": {
                "components": [
                    {
                        "type": "application",
                        "name": "simpleble-generate-sbom",
                        "version": "1.0.0",
                        "publisher": SUPPLIER_NAME,
                    }
                ]
            },
            "supplier": {"name": SUPPLIER_NAME, "url": [SUPPLIER_URL]},
            "component": {
                "type": "library",
                "bom-ref": root_ref,
                "group": "org.simpleble",
                "name": "simpleble-host-sdk",
                "version": version,
                "description": (
                    "SimpleBLE Host SDK direct, source-derived dependency inventory "
                    "(C++ core, native OS backends, and official language bindings)."
                ),
                "supplier": {"name": SUPPLIER_NAME, "url": [SUPPLIER_URL]},
                "purl": root_purl,
                "licenses": spdx_license(NCSL_EXPRESSION),
                "externalReferences": [
                    {"type": "vcs", "url": REPO_URL},
                    {"type": "website", "url": SUPPLIER_URL},
                    {"type": "license", "url": license_url},
                ],
                "properties": [
                    prop("simpleble:git-commit", commit),
                    prop("simpleble:license-url", NCSL_URL),
                    prop("simpleble:notices-file", "THIRD-PARTY-NOTICES.txt"),
                    prop("simpleble:checksums-file", "SHA256SUMS"),
                ],
            },
        },
        "components": sorted(components, key=lambda c: c["bom-ref"]),
        "dependencies": dependencies,
    }
    validate_sbom(sbom)
    return sbom


def validate_sbom(sbom: dict[str, Any]) -> None:
    if sbom.get("bomFormat") != "CycloneDX" or sbom.get("specVersion") != "1.6":
        raise SystemExit("ERROR: invalid CycloneDX header")
    if not re.fullmatch(
        r"urn:uuid:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
        sbom.get("serialNumber", ""),
    ):
        raise SystemExit(f"ERROR: invalid serialNumber: {sbom.get('serialNumber')!r}")

    root_ref = sbom["metadata"]["component"]["bom-ref"]
    refs = {root_ref}
    for comp in sbom["components"]:
        ref = comp["bom-ref"]
        if ref in refs:
            raise SystemExit(f"ERROR: duplicate bom-ref: {ref}")
        refs.add(ref)
        name_lower = comp["name"].lower()
        for forbidden in FORBIDDEN_COMPONENTS:
            if forbidden in name_lower:
                raise SystemExit(f"ERROR: forbidden CI/dev/bundled component in SBOM: {comp['name']}")
        if not comp.get("licenses"):
            raise SystemExit(f"ERROR: component missing licenses: {ref}")

    for dep in sbom["dependencies"]:
        if dep["ref"] not in refs:
            raise SystemExit(f"ERROR: dependency ref not defined: {dep['ref']}")
        for target in dep.get("dependsOn", []):
            if target not in refs:
                raise SystemExit(f"ERROR: dependency target not defined: {target} (from {dep['ref']})")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-root",
        type=pathlib.Path,
        default=pathlib.Path(__file__).resolve().parent.parent,
        help="Path to the simpleble repository root.",
    )
    parser.add_argument("--output", type=pathlib.Path, required=True, help="Output path for CycloneDX JSON SBOM.")
    parser.add_argument("--version", dest="version", help="Release version override (defaults to VERSION file).")
    parser.add_argument("--commit", dest="commit", help="Git commit SHA override (defaults to git rev-parse HEAD).")
    parser.add_argument("--timestamp", dest="timestamp", help="ISO-8601 timestamp override (defaults to HEAD commit date).")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    repo_root = args.repo_root.resolve()
    version = args.version or read_text(repo_root / "VERSION").strip()
    commit = args.commit or git_output(repo_root, "rev-parse", "HEAD")
    raw_ts = args.timestamp or git_output(repo_root, "show", "-s", "--format=%cI", "HEAD")
    timestamp = normalize_timestamp(raw_ts)

    sbom = build_sbom(repo_root, version, commit, timestamp)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(sbom, indent=2) + "\n", encoding="utf-8")
    print(
        f"Generated CycloneDX {sbom['specVersion']} SBOM for SimpleBLE {version} "
        f"({len(sbom['components'])} components, {len(sbom['dependencies'])} dependency nodes) -> {args.output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
