"""Schema and parser tests for tools/qa/perf_run. They do not launch Godot."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "qa" / "perf_run"))

import perf_run  # noqa: E402


def test_schema_file_is_json() -> None:
    schema = perf_run.load_schema()
    assert schema["title"] == "perf_run result"
    assert schema["properties"]["synthetic"]["type"] == "boolean"


def test_budget_is_proposed_section_7() -> None:
    budget = perf_run.load_budget()
    assert budget["status"] == "proposed"
    assert budget["ratified"] is False
    assert budget["frame"]["target_fps"] == 30
    assert budget["frame"]["internal_width"] == 1280
    assert budget["frame"]["internal_height"] == 720
    assert budget["frame"]["heat_soak_minutes_min"] == 15
    assert budget["frame"]["game_thread_ms_max"] == 8.0
    assert budget["memory"]["game_process_bytes_max"] == 3221225472
    assert budget["ci"]["windows_runner_spec"] == "unverified until first T5 run"
    assert budget["ci"]["windows_independent_results_before_support_claim"] == 3
    assert budget["engine"]["ci_pin"] == "4.7.2-stable"
    density = budget["density_proposed"]
    assert density["pedestrians_max"] == 460
    assert density["animated_max"] == 60
    assert density["statistical_or_lite_max"] == 400
    assert density["simulated_vehicles_max"] == 60
    assert "at most 60 animated" in density["pedestrians_note"]
    assert "visible pedestrians" not in json.dumps(budget).lower()


def test_stub_result_validates_and_is_synthetic() -> None:
    document = perf_run.make_stub_result(
        budget=perf_run.load_budget(),
        sha="abc123",
        host={"os": "test", "cpu_model": "cpu", "gpu_model": "gpu", "ram_bytes": 1024},
    )
    perf_run.validate_result(document)
    assert document["synthetic"] is True
    assert document["heat_soaked"] is False
    assert document["scene"] == perf_run.STUB_SCENE
    assert document["scene_kind"] == "stub"
    assert document["metrics"]["avg_frame_time_ms"] is None
    assert document["budget"]["frame"]["target_fps"] == 30
    assert "Not a performance result" in document["notes"]


def test_stub_marked_real_is_rejected() -> None:
    document = perf_run.make_stub_result(
        budget=perf_run.load_budget(),
        sha="abc123",
        host={"os": "test", "cpu_model": "cpu", "gpu_model": "gpu", "ram_bytes": 1024},
    )
    document["synthetic"] = False
    with pytest.raises(jsonschema.ValidationError):
        perf_run.validate_result(document)


def test_headless_cannot_be_heat_soaked() -> None:
    document = perf_run.make_stub_result(
        budget=perf_run.load_budget(),
        sha="abc123",
        host={"os": "test", "cpu_model": "cpu", "gpu_model": "gpu", "ram_bytes": 1024},
    )
    document["scene_kind"] = "spike"
    document["scene"] = perf_run.SPIKE_SCENE
    document["synthetic"] = False
    document["headless"] = True
    document["heat_soaked"] = True
    with pytest.raises(jsonschema.ValidationError):
        perf_run.validate_result(document)


def test_missing_git_sha_is_rejected() -> None:
    document = perf_run.make_stub_result(
        budget=perf_run.load_budget(),
        sha="abc123",
        host={"os": "test", "cpu_model": "cpu", "gpu_model": "gpu", "ram_bytes": 1024},
    )
    del document["git_sha"]
    with pytest.raises(jsonschema.ValidationError):
        perf_run.validate_result(document)


def test_nearest_rank_p99() -> None:
    samples = [float(value) for value in range(1, 101)]
    assert perf_run.nearest_rank(samples, 99) == 99.0
    assert perf_run.average(samples) == 50.5


def test_parse_capture_and_headless_spike_stays_synthetic() -> None:
    payload = {
        "scene": perf_run.SPIKE_SCENE,
        "scene_kind": "spike",
        "headless": True,
        "duration_s": 2.0,
        "frame_times_ms": [10.0, 20.0, 30.0, 40.0],
        "logic_times_ms": [1.0, 2.0, 9.0],
        "peak_memory_bytes": 1000,
        "tile_load_frame_ms": 12.5,
        "renderer": "forward_plus",
        "rendering_driver": "dummy",
        "gpu_adapter": "",
        "internal_width": 1280,
        "internal_height": 720,
        "lighting": "simple_directional",
        "buildings": 600,
        "statistical_pedestrians": 400,
        "animated_pedestrians": 60,
        "simulated_vehicles": 30,
    }
    text = "noise\nPERF_JSON_BEGIN\n" + json.dumps(payload) + "\nPERF_JSON_END\n"
    parsed = perf_run.parse_capture_stdout(text)
    document = perf_run.result_from_capture(
        parsed,
        perf_run.load_budget(),
        "deadbeef",
        {"os": "linux", "cpu_model": "cpu", "gpu_model": "unknown", "ram_bytes": 2048},
        forced_headless=True,
    )
    perf_run.validate_result(document)
    assert document["synthetic"] is True
    assert document["heat_soaked"] is False
    assert document["metrics"]["avg_frame_time_ms"] == 25.0
    assert document["metrics"]["p99_frame_time_ms"] == 40.0
    assert document["metrics"]["game_thread_ms"] == 9.0
    assert document["metrics"]["buildings"] == 600
    assert document["git_sha"] == "deadbeef"


def test_long_metal_window_can_be_marked_heat_soaked() -> None:
    payload = {
        "scene": perf_run.SPIKE_SCENE,
        "scene_kind": "spike",
        "headless": False,
        "duration_s": 15 * 60,
        "frame_times_ms": [33.0, 34.0],
        "logic_times_ms": [4.0, 5.0],
        "peak_memory_bytes": 1024,
        "tile_load_frame_ms": 10.0,
        "renderer": "forward_plus",
        "rendering_driver": "metal",
        "gpu_adapter": "Apple M2",
        "internal_width": 1280,
        "internal_height": 720,
        "lighting": "simple_directional",
        "buildings": 600,
        "statistical_pedestrians": 400,
        "animated_pedestrians": 60,
        "simulated_vehicles": 30,
    }
    document = perf_run.result_from_capture(
        payload,
        perf_run.load_budget(),
        "cafebabe",
        {"os": "mac", "cpu_model": "Apple M2", "gpu_model": "unknown", "ram_bytes": 8 * 1024**3},
        forced_headless=None,
    )
    assert document["synthetic"] is False
    assert document["heat_soaked"] is True
    assert document["host"]["gpu_model"] == "Apple M2"
    assert "does not by itself close a criterion" in document["notes"]


def test_short_metal_run_is_not_heat_soaked() -> None:
    payload = {
        "scene": perf_run.SPIKE_SCENE,
        "scene_kind": "spike",
        "headless": False,
        "duration_s": 5,
        "frame_times_ms": [16.0],
        "logic_times_ms": [1.0],
        "peak_memory_bytes": 10,
        "renderer": "forward_plus",
        "rendering_driver": "metal",
        "internal_width": 1280,
        "internal_height": 720,
        "buildings": 600,
        "statistical_pedestrians": 400,
        "animated_pedestrians": 60,
        "simulated_vehicles": 30,
    }
    document = perf_run.result_from_capture(
        payload,
        perf_run.load_budget(),
        "abc",
        {"os": "mac", "cpu_model": "Apple M2", "gpu_model": "gpu", "ram_bytes": 1},
    )
    assert document["synthetic"] is False
    assert document["heat_soaked"] is False


def test_long_non_metal_window_is_heat_soaked_but_not_a_c2_metal_run() -> None:
    payload = {
        "scene": perf_run.SPIKE_SCENE,
        "scene_kind": "spike",
        "headless": False,
        "duration_s": 15 * 60,
        "frame_times_ms": [40.0],
        "logic_times_ms": [3.0],
        "peak_memory_bytes": 10,
        "renderer": "forward_plus",
        "rendering_driver": "d3d12",
        "internal_width": 1280,
        "internal_height": 720,
        "buildings": 600,
        "statistical_pedestrians": 400,
        "animated_pedestrians": 60,
        "simulated_vehicles": 30,
    }
    document = perf_run.result_from_capture(
        payload,
        perf_run.load_budget(),
        "abc",
        {"os": "windows", "cpu_model": "cpu", "gpu_model": "gpu", "ram_bytes": 1},
    )
    assert document["synthetic"] is False
    assert document["heat_soaked"] is True
    assert "d3d12" in document["notes"]
    assert "metal" in document["notes"]


def test_cli_stub_writes_json(tmp_path: Path) -> None:
    destination = tmp_path / "stub.json"
    completed = subprocess.run(
        [
            sys.executable,
            str(ROOT / "tools" / "qa" / "perf_run" / "perf_run.py"),
            "--stub",
            "--out",
            str(destination),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    document = json.loads(destination.read_text(encoding="utf-8"))
    perf_run.validate_result(document)
    assert document["synthetic"] is True
    assert document["metrics"]["avg_frame_time_ms"] is None


def test_scene_manifest_meets_s0_counts() -> None:
    manifest = json.loads(
        (ROOT / "tests" / "spikes" / "s0" / "data" / "scene_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["area_m"] == [500, 500]
    assert manifest["buildings"] >= 600
    assert manifest["statistical_pedestrians"] >= 400
    assert manifest["animated_pedestrians"] >= 60
    assert manifest["simulated_vehicles"] >= 30
    assert manifest["tile_m"] == 256
    assert manifest["internal_resolution"] == [1280, 720]
    assert manifest["renderer"] == "forward_plus"
    assert manifest["directional_light"] is True
    assert manifest["terrain"] is True
    assert manifest["road_mesh"] is True


def test_tile_fixture_matches_worldtile_shape() -> None:
    tile = json.loads(
        (ROOT / "tests" / "spikes" / "s0" / "data" / "tile_+0_+0.json").read_text(encoding="utf-8")
    )
    for key in (
        "schema_version",
        "tile_id",
        "bounds",
        "content_hash",
        "input_hashes",
        "terrain",
        "buildings",
        "props",
        "landuse",
        "roads",
        "pois",
    ):
        assert key in tile
    assert tile["tile_id"] == "+0_+0"
    assert tile["bounds"][2] - tile["bounds"][0] == 256
    assert tile["bounds"][3] - tile["bounds"][1] == 256
    assert tile["roads"]["edge_ids"] == []


def test_bundled_bangla_font_is_ofl() -> None:
    import hashlib

    font = ROOT / "tests" / "spikes" / "s0" / "fonts" / "NotoSansBengali-VF.ttf"
    license_text = (ROOT / "tests" / "spikes" / "s0" / "fonts" / "OFL.txt").read_text(encoding="utf-8")
    assert "SIL OPEN FONT LICENSE" in license_text
    digest = hashlib.sha256(font.read_bytes()).hexdigest()
    assert digest == "dcd42978094e584a849c84a51450eeac40c8826057d566ea6d4b9627a403a05a"
    smoke = (ROOT / "tests" / "spikes" / "s0" / "scripts" / "smoke.gd").read_text(encoding="utf-8")
    assert "ঢাকা" in smoke
    assert "C7_FONT_OK" in smoke


def test_parse_rejects_missing_markers() -> None:
    with pytest.raises(ValueError):
        perf_run.parse_capture_stdout("no payload here")
