#!/usr/bin/env python3
"""Cross-platform perf_run wrapper for the S-0 spike and the synthetic stub.

A result is synthetic unless it came from a windowed Godot run on a Metal
driver that lasted at least the proposed heat-soak. Synthetic JSON is not a
performance result and is not S-0 evidence.
"""

from __future__ import annotations

import argparse
import json
import math
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

STUB_SCENE = "res://scenes/stub_perf.tscn"
SPIKE_SCENE = "res://scenes/s0_placeholder.tscn"
SCHEMA_VERSION = "0.1.0"
BEGIN = "PERF_JSON_BEGIN"
END = "PERF_JSON_END"


def repo_root() -> Path:
    here = Path(__file__).resolve()
    for candidate in [here.parent, *here.parents]:
        if (candidate / "config" / "perf" / "budgets.json").is_file():
            return candidate
    raise FileNotFoundError("config/perf/budgets.json not found above perf_run.py")


def schema_path() -> Path:
    return Path(__file__).resolve().parent / "schema" / "perf_result.schema.json"


def load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def load_budget(path: Path | None = None) -> dict[str, Any]:
    budget_path = path or (repo_root() / "config" / "perf" / "budgets.json")
    budget = load_json(budget_path)
    if budget.get("status") != "proposed" or budget.get("ratified") is not False:
        raise ValueError(f"{budget_path} must stay proposed and unratified until S-0")
    return budget


def load_schema() -> dict[str, Any]:
    return load_json(schema_path())


def validate_result(document: dict[str, Any], schema: dict[str, Any] | None = None) -> None:
    import jsonschema

    jsonschema.validate(document, schema or load_schema())


def nearest_rank(samples: list[float], percentile: float) -> float:
    if not samples:
        raise ValueError("no samples")
    if percentile <= 0 or percentile > 100:
        raise ValueError("percentile must be in (0, 100]")
    ordered = sorted(samples)
    rank = math.ceil((percentile / 100.0) * len(ordered))
    index = min(len(ordered), max(1, rank)) - 1
    return float(ordered[index])


def average(samples: list[float]) -> float:
    if not samples:
        raise ValueError("no samples")
    return float(sum(samples) / len(samples))


def git_sha(root: Path | None = None) -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=root or repo_root(),
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"


def _probe(command: list[str]) -> str | None:
    try:
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=8,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0:
        return None
    text = completed.stdout.strip()
    return text or None


def cpu_model() -> str:
    if sys.platform == "darwin":
        return _probe(["sysctl", "-n", "machdep.cpu.brand_string"]) or "unknown"
    if sys.platform.startswith("linux"):
        try:
            for line in Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace").splitlines():
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip() or "unknown"
        except OSError:
            return "unknown"
        return "unknown"
    if sys.platform == "win32":
        return platform.processor() or "unknown"
    return "unknown"


def ram_bytes() -> int | None:
    if sys.platform == "darwin":
        text = _probe(["sysctl", "-n", "hw.memsize"])
        return int(text) if text and text.isdigit() else None
    if sys.platform.startswith("linux"):
        try:
            for line in Path("/proc/meminfo").read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith("MemTotal:"):
                    kib = int(line.split()[1])
                    return kib * 1024
        except (OSError, ValueError, IndexError):
            return None
        return None
    if sys.platform == "win32":
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            status = MEMORYSTATUSEX()
            status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return None
            return int(status.ullTotalPhys)
        except (AttributeError, OSError, ValueError):
            return None
    return None


def gpu_model() -> str:
    if sys.platform == "darwin":
        text = _probe(["system_profiler", "SPDisplaysDataType"])
        if not text:
            return "unknown"
        for line in text.splitlines():
            if "Chipset Model" in line or "Chipset" in line:
                return line.split(":", 1)[-1].strip() or "unknown"
        return "unknown"
    if sys.platform.startswith("linux"):
        text = _probe(["lspci"])
        if not text:
            return "unknown"
        for line in text.splitlines():
            lower = line.lower()
            if "vga compatible" in lower or "3d controller" in lower or "display" in lower:
                return line.split(":", 1)[-1].strip()
        return "unknown"
    if sys.platform == "win32":
        text = _probe(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-CimInstance Win32_VideoController).Name",
            ]
        )
        return text.splitlines()[0].strip() if text else "unknown"
    return "unknown"


def collect_host() -> dict[str, Any]:
    return {
        "os": platform.platform(),
        "cpu_model": cpu_model(),
        "gpu_model": gpu_model(),
        "ram_bytes": ram_bytes(),
    }


def _null_metrics(budget: dict[str, Any]) -> dict[str, Any]:
    frame = budget["frame"]
    return {
        "avg_frame_time_ms": None,
        "p99_frame_time_ms": None,
        "peak_memory_bytes": None,
        "game_thread_ms": None,
        "game_thread_avg_ms": None,
        "tile_load_frame_ms": None,
        "renderer": None,
        "rendering_driver": None,
        "gpu_adapter": None,
        "internal_width": int(frame["internal_width"]),
        "internal_height": int(frame["internal_height"]),
        "buildings": None,
        "statistical_pedestrians": None,
        "animated_pedestrians": None,
        "simulated_vehicles": None,
        "lighting": None,
        "physics_hz": None,
        "max_physics_steps_per_frame": None,
        "ai_hz": None,
    }


def make_stub_result(
    budget: dict[str, Any] | None = None,
    sha: str | None = None,
    host: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Synthetic result written when the stub is requested and Godot is not launched."""
    document = {
        "schema_version": SCHEMA_VERSION,
        "synthetic": True,
        "scene": STUB_SCENE,
        "scene_kind": "stub",
        "heat_soaked": False,
        "headless": True,
        "duration_s": 0,
        "git_sha": sha or git_sha(),
        "host": host or collect_host(),
        "metrics": _null_metrics(budget or load_budget()),
        "budget": budget or load_budget(),
        "notes": (
            "Synthetic stub. Godot was not launched and no frames were captured. "
            "Not a performance result. Not S-0 evidence."
        ),
    }
    assert_honest(document)
    return document


def parse_capture_stdout(text: str) -> dict[str, Any]:
    if BEGIN not in text or END not in text:
        raise ValueError("Godot stdout has no PERF_JSON_BEGIN/END block")
    block = text.split(BEGIN, 1)[1].split(END, 1)[0].strip()
    payload = json.loads(block)
    if not isinstance(payload, dict):
        raise ValueError("perf payload is not a JSON object")
    return payload


def _as_float_list(value: Any) -> list[float]:
    if not value:
        return []
    if not isinstance(value, list):
        raise ValueError("frame sample list is not an array")
    return [float(item) for item in value]


def result_from_capture(
    payload: dict[str, Any],
    budget: dict[str, Any],
    sha: str,
    host: dict[str, Any],
    forced_headless: bool | None = None,
) -> dict[str, Any]:
    scene = str(payload.get("scene") or "")
    scene_kind = str(payload.get("scene_kind") or "")
    if scene_kind not in {"stub", "spike", "other"}:
        scene_kind = "stub" if "stub" in scene else "other"
    headless = bool(payload.get("headless"))
    if forced_headless is True:
        headless = True
    duration_s = float(payload.get("duration_s") or 0)
    driver = str(payload.get("rendering_driver") or "")
    soak_min = float(budget["frame"]["heat_soak_minutes_min"])
    long_enough = duration_s + 1e-9 >= soak_min * 60.0
    stub = scene_kind == "stub" or "stub" in scene
    # Stub and headless captures are not presented frames. A windowed run on
    # another graphics API (a Windows tester) is not synthetic; C2 still
    # requires the driver string to contain "metal", which the plan checks.
    synthetic = stub or headless
    heat_soaked = (not synthetic) and long_enough

    frames = _as_float_list(payload.get("frame_times_ms"))
    logic = _as_float_list(payload.get("logic_times_ms"))
    metrics = _null_metrics(budget)
    if frames and not stub:
        metrics["avg_frame_time_ms"] = average(frames)
        metrics["p99_frame_time_ms"] = nearest_rank(frames, 99)
    if logic and not stub:
        metrics["game_thread_ms"] = max(logic)
        metrics["game_thread_avg_ms"] = average(logic)
    peak = payload.get("peak_memory_bytes")
    if peak is not None and not stub:
        metrics["peak_memory_bytes"] = int(peak)
    tile = payload.get("tile_load_frame_ms")
    if tile is not None and not stub:
        metrics["tile_load_frame_ms"] = float(tile)
    if not stub:
        metrics["renderer"] = payload.get("renderer")
        metrics["rendering_driver"] = driver or None
        metrics["gpu_adapter"] = payload.get("gpu_adapter")
        metrics["lighting"] = payload.get("lighting")
        for key in (
            "buildings",
            "statistical_pedestrians",
            "animated_pedestrians",
            "simulated_vehicles",
        ):
            if payload.get(key) is not None:
                metrics[key] = int(payload[key])
        if payload.get("internal_width") and payload.get("internal_height"):
            metrics["internal_width"] = int(payload["internal_width"])
            metrics["internal_height"] = int(payload["internal_height"])
        for key in ("physics_hz", "max_physics_steps_per_frame", "ai_hz"):
            if payload.get(key) is not None:
                metrics[key] = int(payload[key])

    adapter = str(payload.get("gpu_adapter") or "").strip()
    if adapter and host.get("gpu_model") in {None, "", "unknown"}:
        host = dict(host)
        host["gpu_model"] = adapter

    reasons: list[str] = []
    if stub:
        reasons.append("scene is the named stub")
    if headless:
        reasons.append("run was headless, so frame times are not a presented frame")
    if not long_enough:
        reasons.append(f"duration {duration_s:.1f}s is under the {soak_min:.0f} minute heat-soak")
    if synthetic:
        note = "Synthetic. Not a performance result. Not S-0 evidence. " + "; ".join(reasons) + "."
    elif not heat_soaked:
        note = (
            "Windowed capture, not heat-soaked. Not S-0 evidence. "
            + "; ".join(reasons)
            + f". Driver string was {driver or 'unknown'!r}."
        )
    else:
        note = (
            "Windowed run that reached the proposed heat-soak. "
            f"Driver string was {driver or 'unknown'!r}. "
            "C2 still needs that string to contain 'metal' on the owner's Mac. "
            "Budgets are still proposed until S-0 is ratified. This file does not by itself close a criterion."
        )
    document = {
        "schema_version": SCHEMA_VERSION,
        "synthetic": synthetic,
        "scene": scene or (STUB_SCENE if stub else SPIKE_SCENE),
        "scene_kind": "stub" if stub else scene_kind,
        "heat_soaked": heat_soaked,
        "headless": headless,
        "duration_s": duration_s,
        "git_sha": sha,
        "host": host,
        "metrics": metrics,
        "budget": budget,
        "notes": note,
    }
    assert_honest(document)
    return document


def assert_honest(document: dict[str, Any]) -> None:
    validate_result(document)
    if document["scene_kind"] == "stub" and document["synthetic"] is not True:
        raise ValueError("stub results must be synthetic")
    if document["synthetic"] and document["heat_soaked"]:
        raise ValueError("synthetic results cannot be heat-soaked")
    if document["headless"] and document["heat_soaked"]:
        raise ValueError("headless results cannot be heat-soaked")
    if "stub" in document["scene"] and document["synthetic"] is not True:
        raise ValueError("a stub scene path must be synthetic")


def write_result(document: dict[str, Any], destination: Path) -> None:
    assert_honest(document)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def launch_godot(
    godot: Path,
    project: Path,
    mode: str,
    seconds: float,
    headless: bool,
) -> dict[str, Any]:
    command = [str(godot)]
    if headless:
        command.append("--headless")
    command.extend(
        [
            "--path",
            str(project),
            "--scene",
            "res://scenes/perf_capture.tscn",
            "--",
            "--mode",
            mode,
            "--seconds",
            str(seconds),
        ]
    )
    completed = subprocess.run(command, check=False, capture_output=True, text=True)
    sys.stderr.write(completed.stderr)
    sys.stderr.write(completed.stdout)
    if completed.returncode != 0:
        raise RuntimeError(f"Godot exited {completed.returncode}")
    return parse_capture_stdout(completed.stdout)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Write a perf_run JSON result.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--stub", action="store_true", help="Synthetic stub result.")
    mode.add_argument("--spike", action="store_true", help="Run the S-0 placeholder scene.")
    parser.add_argument("--godot", type=Path, help="Godot 4.7 editor binary.")
    parser.add_argument("--project", type=Path, help="Godot project directory.")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seconds", type=float, default=None)
    parser.add_argument("--headless", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = repo_root()
    budget = load_budget()
    sha = git_sha(root)
    host = collect_host()
    if args.stub and args.godot is None:
        document = make_stub_result(budget, sha, host)
    else:
        if args.godot is None:
            print("Godot binary is required for --spike. No JSON written.", file=sys.stderr)
            return 1
        project = args.project or (root / "tests" / "spikes" / "s0")
        if args.stub:
            seconds = 1.0 if args.seconds is None else args.seconds
            mode_name = "stub"
            # The stub scene never counts as a displayed benchmark.
            headless = True
        else:
            seconds = float(budget["frame"]["heat_soak_minutes_min"]) * 60.0
            if args.seconds is not None:
                seconds = args.seconds
            mode_name = "spike"
            headless = bool(args.headless)
        if not args.godot.is_file():
            print(f"Godot binary not found: {args.godot}. No JSON written.", file=sys.stderr)
            return 1
        payload = launch_godot(args.godot, project, mode_name, seconds, headless)
        document = result_from_capture(
            payload,
            budget,
            sha,
            host,
            forced_headless=True if headless else None,
        )
    write_result(document, args.out)
    print(f"wrote {args.out} synthetic={document['synthetic']} heat_soaked={document['heat_soaked']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
