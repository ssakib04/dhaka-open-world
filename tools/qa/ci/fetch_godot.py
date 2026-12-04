#!/usr/bin/env python3
"""Download a pinned Godot 4.7.2 editor (and export templates) and verify SHA-512.

Official release only. Logs go to stderr. The editor binary path is the only
stdout line, so CI can capture it.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

TAG = "4.7.2-stable"
TEMPLATE_VERSION = "4.7.2.stable"
BASE = f"https://github.com/godotengine/godot/releases/download/{TAG}"

FILES = {
    "linux": {
        "name": "Godot_v4.7.2-stable_linux.x86_64.zip",
        "sha512": "9aa00f7a605200940bce3027a567b782f49bd8e940dd06ae9e987bd65aee1b1467edd56ed84fcdcbdd44354bf613bdbb4e5d2913e925850368e150c59ed54c65",
    },
    "macos": {
        "name": "Godot_v4.7.2-stable_macos.universal.zip",
        "sha512": "38aa16e5bba2083941fc5b3e54be0089bd4cc35e32415f5b9fd9a8a6a7b9818255d44532ea8ef94b5aef56c4b407c2d634fa4f657e4ebe681ebbf59b7bac69ca",
    },
    "windows": {
        "name": "Godot_v4.7.2-stable_win64.exe.zip",
        "sha512": "83decd58fdf67b9d657958a1ae6bf1929c20785315a81effe245874cdc57acb709bf868e00778a96984338c1b29dafdb453c6847747694621c6ecf5da2259993",
    },
    "templates": {
        "name": "Godot_v4.7.2-stable_export_templates.tpz",
        "sha512": "ca4d71c4d7b81dfc15d1a98baa07534aa95b03fdda78a0075b06672e1648d2e5f40980c9adc28d23e1b92e732ee7bf3461997aa804af74ec2fcd7a93ccb84079",
    },
}


def log(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def sha512_file(path: Path) -> str:
    digest = hashlib.sha512()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(url: str, dest: Path, expected: str) -> None:
    if dest.is_file() and sha512_file(dest) == expected:
        log(f"checksum ok (cache) {dest.name}")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    partial = dest.with_suffix(dest.suffix + ".partial")
    log(f"download {url}")
    urllib.request.urlretrieve(url, partial)
    got = sha512_file(partial)
    if got != expected:
        partial.unlink(missing_ok=True)
        raise SystemExit(f"checksum mismatch for {dest.name}: got {got}")
    partial.replace(dest)
    log(f"checksum ok {dest.name}")


def template_dest() -> Path:
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / "Godot" / "export_templates"
    elif sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        if not appdata:
            raise SystemExit("APPDATA is unset; cannot install Godot export templates")
        base = Path(appdata) / "Godot" / "export_templates"
    else:
        base = Path.home() / ".local" / "share" / "godot" / "export_templates"
    return base / TEMPLATE_VERSION


def install_templates(archive: Path) -> None:
    dest = template_dest()
    version_file = dest / "version.txt"
    if version_file.is_file() and version_file.read_text(encoding="utf-8").strip() == TEMPLATE_VERSION:
        log(f"export templates already installed at {dest}")
        return
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    with zipfile.ZipFile(archive) as bundle:
        names = bundle.namelist()
        prefix = "templates/" if any(name.startswith("templates/") for name in names) else ""
        for name in names:
            if name.endswith("/"):
                continue
            relative = name[len(prefix) :] if prefix and name.startswith(prefix) else name
            target = dest / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(name) as source, target.open("wb") as output:
                shutil.copyfileobj(source, output)
    if not version_file.is_file():
        version_file.write_text(TEMPLATE_VERSION + "\n", encoding="utf-8")
    log(f"installed export templates at {dest}")


def find_binary(extracted: Path, os_name: str) -> Path:
    if os_name == "macos":
        matches = list(extracted.rglob("Godot.app/Contents/MacOS/Godot"))
        if not matches:
            raise SystemExit(f"macOS Godot binary not found under {extracted}")
        binary = matches[0]
    elif os_name == "windows":
        exes = [path for path in extracted.rglob("*.exe")]
        console = [path for path in exes if "console" in path.name.lower()]
        chosen = console or exes
        if not chosen:
            raise SystemExit(f"Windows Godot exe not found under {extracted}")
        binary = chosen[0]
    else:
        matches = [path for path in extracted.rglob("*") if path.is_file() and "Godot" in path.name and path.suffix != ".zip"]
        if not matches:
            raise SystemExit(f"Linux Godot binary not found under {extracted}")
        binary = matches[0]
    if os_name != "windows":
        binary.chmod(0o755)
    return binary


def extract(archive: Path, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    with zipfile.ZipFile(archive) as bundle:
        bundle.extractall(dest)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--os", required=True, choices=["linux", "macos", "windows"])
    parser.add_argument("--cache-dir", type=Path, default=Path(tempfile.gettempdir()) / "dow-godot-cache")
    parser.add_argument("--dest", type=Path, default=None)
    parser.add_argument("--with-templates", action="store_true")
    args = parser.parse_args()

    spec = FILES[args.os]
    archive = args.cache_dir / spec["name"]
    fetch(f"{BASE}/{spec['name']}", archive, spec["sha512"])
    dest = args.dest or (args.cache_dir / f"app-{args.os}")
    extract(archive, dest)
    binary = find_binary(dest, args.os)
    if args.with_templates:
        template_spec = FILES["templates"]
        template_archive = args.cache_dir / template_spec["name"]
        fetch(f"{BASE}/{template_spec['name']}", template_archive, template_spec["sha512"])
        install_templates(template_archive)
    log(f"godot {binary}")
    print(binary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
