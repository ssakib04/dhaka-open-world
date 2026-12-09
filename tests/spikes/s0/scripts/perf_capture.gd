extends Node

## Drives either the named stub scene or the S-0 placeholder and prints a JSON payload.
## Python decides whether the result is synthetic. This script does not claim a pass.

const STUB_SCENE := "res://scenes/stub_perf.tscn"
const SPIKE_SCENE := "res://scenes/s0_placeholder.tscn"

var _mode := "stub"
var _seconds := 1.0
var _elapsed := 0.0
var _frames: Array[float] = []
var _logic: Array[float] = []
var _peak := 0
var _world: Node = null
var _await_tile_frame := false
var _tile_frame_ms := -1.0


func _ready() -> void:
	_parse_args()
	if DisplayServer.get_name() != "headless":
		DisplayServer.window_set_size(Vector2i(1280, 720))
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	if _mode == "spike":
		_world = (load(SPIKE_SCENE) as PackedScene).instantiate()
		add_child(_world)
	else:
		add_child((load(STUB_SCENE) as PackedScene).instantiate())


func _process(delta: float) -> void:
	if _await_tile_frame and _world != null and _world.has_method("note_tile_frame_ms"):
		_world.note_tile_frame_ms(delta * 1000.0)
		_tile_frame_ms = delta * 1000.0
		_await_tile_frame = false
	var logic_ms := 0.0
	if _world != null and _world.has_method("step_logic"):
		var started := Time.get_ticks_usec()
		_world.step_logic(delta)
		logic_ms = float(Time.get_ticks_usec() - started) / 1000.0
		_logic.append(logic_ms)
		if _world.has_method("consume_tile_op") and _world.consume_tile_op():
			_await_tile_frame = true
	_frames.append(delta * 1000.0)
	var memory := int(Performance.get_monitor(Performance.MEMORY_STATIC))
	if memory > _peak:
		_peak = memory
	_elapsed += delta
	if _elapsed >= _seconds:
		_finish()


func _parse_args() -> void:
	var args := OS.get_cmdline_user_args()
	var index := 0
	while index < args.size():
		if args[index] == "--mode" and index + 1 < args.size():
			_mode = str(args[index + 1])
			index += 2
		elif args[index] == "--seconds" and index + 1 < args.size():
			_seconds = float(args[index + 1])
			index += 2
		else:
			index += 1
	if _seconds < 0.1:
		_seconds = 0.1


func _finish() -> void:
	var headless := DisplayServer.get_name() == "headless"
	var driver := RenderingServer.get_current_rendering_driver_name()
	var adapter := RenderingServer.get_video_adapter_name()
	var renderer := str(ProjectSettings.get_setting("rendering/renderer/rendering_method", ""))
	var scene := STUB_SCENE if _mode != "spike" else SPIKE_SCENE
	var payload := {
		"scene": scene,
		"scene_kind": "stub" if _mode != "spike" else "spike",
		"headless": headless,
		"duration_s": _elapsed,
		"frame_times_ms": _frames,
		"logic_times_ms": _logic,
		"peak_memory_bytes": _peak,
		"tile_load_frame_ms": _tile_frame_ms if _tile_frame_ms >= 0.0 else null,
		"renderer": renderer,
		"rendering_driver": driver,
		"gpu_adapter": adapter,
		"internal_width": 1280,
		"internal_height": 720,
		"lighting": _world.lighting if _world != null and "lighting" in _world else null,
		"buildings": _world.buildings if _world != null and "buildings" in _world else null,
		"statistical_pedestrians": _world.statistical_pedestrians if _world != null and "statistical_pedestrians" in _world else null,
		"animated_pedestrians": _world.animated_pedestrians if _world != null and "animated_pedestrians" in _world else null,
		"simulated_vehicles": _world.simulated_vehicles if _world != null and "simulated_vehicles" in _world else null,
		"physics_hz": int(ProjectSettings.get_setting("physics/common/physics_ticks_per_second")),
		"max_physics_steps_per_frame": int(ProjectSettings.get_setting("physics/common/max_physics_steps_per_frame")),
		"ai_hz": int(ProjectSettings.get_setting("s0/ai_logic_hz")),
	}
	print("PERF_JSON_BEGIN")
	print(JSON.stringify(payload))
	print("PERF_JSON_END")
	get_tree().quit(0)
