#!/usr/bin/env python3
"""Headless Godot checks for the S-0 spike, and a clean skip if game/ is absent."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def log(message: str) -> None:
    print(message, flush=True)


def run(command: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    log("+ " + " ".join(command))
    completed = subprocess.run(command, cwd=cwd, check=False, capture_output=True, text=True)
    if completed.stdout:
        sys.stdout.write(completed.stdout)
    if completed.stderr:
        sys.stderr.write(completed.stderr)
    return completed


def check_scripts(godot: Path, project: Path) -> None:
    scripts = sorted((project / "scripts").glob("*.gd"))
    if not scripts:
        raise SystemExit(f"no GDScript files under {project / 'scripts'}")
    for script in scripts:
        completed = run(
            [
                str(godot),
                "--headless",
                "--path",
                str(project),
                "--check-only",
                "--script",
                str(script),
                "--quit",
            ]
        )
        if completed.returncode != 0:
            raise SystemExit(f"godot --check-only failed for {script} (exit {completed.returncode})")
    log(f"check-only passed for {len(scripts)} scripts in {project}")


def import_project(godot: Path, project: Path) -> None:
    completed = run([str(godot), "--headless", "--path", str(project), "--import", "--quit"])
    if completed.returncode != 0:
        raise SystemExit(f"godot --import failed for {project} (exit {completed.returncode})")
    log(f"import passed for {project}")


def smoke(godot: Path, project: Path, require_c7: bool) -> None:
    scene = project / "scenes" / "smoke.tscn"
    if not scene.is_file():
        raise SystemExit(f"missing smoke scene {scene}")
    completed = run(
        [
            str(godot),
            "--headless",
            "--path",
            str(project),
            "--scene",
            "res://scenes/smoke.tscn",
            "--quit-after",
            "30",
        ]
    )
    combined = completed.stdout + completed.stderr
    missing = [marker for marker in ("S0_SMOKE_OK",) if marker not in combined]
    if require_c7:
        for marker in ("C7_FONT_OK", "C3_RATES_OK"):
            if marker not in combined:
                missing.append(marker)
    if completed.returncode != 0 or missing:
        raise SystemExit(
            f"headless smoke failed for {project} (exit {completed.returncode}, missing={missing})"
        )
    log(f"headless smoke passed for {project}")


def export_project(godot: Path, project: Path, flag: str, preset: str, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()
    completed = run(
        [str(godot), "--headless", "--path", str(project), flag, preset, str(output)]
    )
    if completed.returncode != 0 or not output.is_file() or output.stat().st_size <= 0:
        raise SystemExit(
            f"{flag} {preset!r} failed for {project} (exit {completed.returncode}, output {output})"
        )
    log(f"{flag} wrote {output} ({output.stat().st_size} bytes)")


def run_project(
    godot: Path,
    project: Path,
    preset: str,
    export_flag: str,
    export_path: Path,
    require_c7: bool,
) -> None:
    if not (project / "project.godot").is_file():
        raise SystemExit(f"missing {project / 'project.godot'}")
    check_scripts(godot, project)
    import_project(godot, project)
    smoke(godot, project, require_c7)
    export_project(godot, project, export_flag, preset, export_path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--preset", required=True)
    parser.add_argument("--export-path", type=Path, required=True)
    parser.add_argument("--suite", choices=["c1", "c6"], required=True)
    args = parser.parse_args()
    if not args.godot.is_file():
        raise SystemExit(f"Godot binary not found: {args.godot}")
    root = repo_root()
    game = root / "game"
    if not (game / "project.godot").is_file():
        log(
            "SKIP: game/project.godot is absent (Gameplay-owned; the real game project is not in this tree). "
            "Not a failure."
        )
    else:
        log("game/project.godot is present; running the same headless suite against it.")
        run_project(
            args.godot,
            game,
            args.preset,
            "--export-pack" if args.suite == "c1" else "--export-release",
            args.export_path.with_name("game-" + args.export_path.name),
            False,
        )
    spike = root / "tests" / "spikes" / "s0"
    flag = "--export-pack" if args.suite == "c1" else "--export-release"
    run_project(args.godot, spike, args.preset, flag, args.export_path, True)
    log(f"suite {args.suite} passed for the S-0 spike")
    return 0


if __name__ == "__main__":
    sys.exit(main())
