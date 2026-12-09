class_name DowMissionRunner
extends RefCounted
## Engine-free mission state machine. No Node, no scenes.
## ADR-002 keeps libs/ as C++20, so this GDScript lives under game/modules/mission/core/
## until a C++ dow_mission library exists. The host in mission_host.gd wraps it.

signal objective_text_changed(mission_id: String, text: String)
signal hud_status_changed(mission_id: String, status: String)
signal mission_succeeded(mission_id: String)
signal mission_failed(mission_id: String, reason: String)
signal checkpoint_reached(mission_id: String, stage_id: String)
signal spawn_requested(archetype_id: String, position: Array)

const STATUS_IDLE := "idle"
const STATUS_RUNNING := "running"
const STATUS_SUCCESS := "success"
const STATUS_FAILED := "failed"

const OBJECTIVE_TYPES: Array[String] = [
	"goto", "drive", "deliver", "tail", "escort", "chase", "evade",
	"infiltrate", "talk", "collect", "defend", "operate", "wait",
	"traverse", "broadcast", "choice",
]

var status: String = STATUS_IDLE
var definition: Dictionary = {}
var stage_index: int = 0
var objective_index: int = 0
var flags: Array[String] = []
var stage_elapsed: float = 0.0
var objective_elapsed: float = 0.0
var last_position: Array = [0.0, 0.0, 0.0]
var tracked_positions: Dictionary = {}
var checkpoint: Dictionary = {}
var last_error: String = ""
var _in_vehicle: bool = false
var _vehicle_archetype: String = ""


func load_file(path: String) -> String:
	if not FileAccess.file_exists(path):
		last_error = "missing file: %s" % path
		return last_error
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if typeof(parsed) != TYPE_DICTIONARY:
		last_error = "mission file is not a JSON object"
		return last_error
	return load_definition(parsed)


func load_definition(data: Dictionary) -> String:
	var err := _validate(data)
	if err != "":
		last_error = err
		status = STATUS_IDLE
		return err
	definition = data.duplicate(true)
	stage_index = 0
	objective_index = 0
	stage_elapsed = 0.0
	objective_elapsed = 0.0
	status = STATUS_IDLE
	checkpoint = {}
	last_error = ""
	return ""


func start(player_position: Array = [0.0, 0.0, 0.0]) -> String:
	if definition.is_empty():
		last_error = "no mission loaded"
		return last_error
	var missing := _missing_prerequisite()
	if missing != "":
		last_error = missing
		return missing
	last_position = player_position.duplicate()
	stage_index = 0
	objective_index = 0
	stage_elapsed = 0.0
	objective_elapsed = 0.0
	_in_vehicle = false
	_vehicle_archetype = ""
	status = STATUS_RUNNING
	_request_spawns()
	_enter_stage()
	hud_status_changed.emit(_mission_id(), status)
	last_error = ""
	return ""


func notify(event: Dictionary) -> void:
	if status != STATUS_RUNNING:
		return
	var kind := str(event.get("type", ""))
	var obj := _current_objective()
	if obj.is_empty():
		return
	var otype := str(obj.get("type", ""))
	match kind:
		"enter_area":
			if _area_matches(obj, str(event.get("area_id", ""))):
				_try_complete_area(obj)
		"enter_vehicle":
			var arch := str(event.get("archetype_id", ""))
			if arch == "":
				return
			_in_vehicle = true
			_vehicle_archetype = arch
			if not _vehicle_matches(obj, arch) or obj.has("min_speed_mps"):
				return
			if not _needs_area(obj):
				_complete_current()
			elif _position_in_volume(obj, last_position):
				_complete_current()
		"exit_vehicle":
			var left := str(event.get("archetype_id", ""))
			_in_vehicle = false
			_vehicle_archetype = ""
			if otype == "operate" and str(obj.get("action", "")) == "exit":
				var want := str(obj.get("vehicle", obj.get("archetype_id", "")))
				if want == "" or want == left:
					_complete_current()
		"talk":
			if otype == "talk" and str(obj.get("target", "")) == str(event.get("npc_id", "")):
				_complete_current()
		"escape", "distance":
			if otype == "evade" and _escape_reached(obj, float(event.get("meters", -1.0)), str(event.get("target_id", ""))):
				_complete_current()
		"choice":
			if otype == "choice" and _choice_accepted(obj, str(event.get("option_id", ""))):
				_complete_current()
		"speed":
			if _speed_reached(obj, float(event.get("speed_mps", 0.0)), str(event.get("archetype_id", ""))):
				_complete_current()


func tick(delta_s: float, player_position: Array, in_vehicle: bool, vehicle_archetype: String, speed_mps: float) -> void:
	if status != STATUS_RUNNING:
		return
	last_position = player_position.duplicate()
	_in_vehicle = in_vehicle
	_vehicle_archetype = vehicle_archetype
	stage_elapsed += delta_s
	objective_elapsed += delta_s
	var obj := _current_objective()
	if obj.is_empty():
		return
	if _stage_timed_out():
		_fail("TIME_OUT")
		return
	var limit := float(obj.get("time_limit_s", -1.0))
	var otype := str(obj.get("type", ""))
	if otype == "wait":
		var need := limit if limit >= 0.0 else 0.0
		if objective_elapsed >= need:
			_complete_current()
		return
	if limit >= 0.0 and objective_elapsed >= limit:
		_fail("TIME_OUT")
		return
	if _needs_area(obj) and _position_in_volume(obj, player_position):
		_try_complete_area(obj)
		return
	if otype == "evade" and _distance_escape(obj, player_position):
		_complete_current()
		return
	if _speed_reached(obj, speed_mps, vehicle_archetype):
		_complete_current()


func retry() -> void:
	if checkpoint.is_empty():
		return
	_restore(checkpoint)
	status = STATUS_RUNNING
	stage_elapsed = float(checkpoint.get("stage_elapsed", 0.0))
	objective_elapsed = 0.0
	_emit_objective()
	hud_status_changed.emit(_mission_id(), status)


func checkpoint_position() -> Array:
	var stored: Variant = checkpoint.get("player_position", last_position)
	if stored is Array:
		return stored.duplicate()
	return last_position.duplicate()


func to_save() -> Dictionary:
	return {
		"checkpoint": _copy_plain(checkpoint),
		"flags": _copy_strings(flags),
		"mission_id": _mission_id(),
		"objective_index": objective_index,
		"stage_elapsed": stage_elapsed,
		"stage_index": stage_index,
		"status": status,
		"version": 1,
	}


func from_save(data: Dictionary, version: int) -> String:
	var file_version := int(data.get("version", version))
	if version > 1 or file_version > 1:
		last_error = "unsupported mission save version"
		return last_error
	if str(data.get("mission_id", "")) != "" and definition.get("id", "") != "" and str(data.get("mission_id")) != _mission_id():
		last_error = "save mission_id does not match loaded mission"
		return last_error
	flags = _as_string_array(data.get("flags", []))
	stage_index = int(data.get("stage_index", 0))
	objective_index = int(data.get("objective_index", 0))
	stage_elapsed = float(data.get("stage_elapsed", 0.0))
	objective_elapsed = 0.0
	status = str(data.get("status", STATUS_IDLE))
	var snap: Variant = data.get("checkpoint", {})
	checkpoint = snap.duplicate(true) if snap is Dictionary else {}
	if checkpoint.has("player_position") and checkpoint["player_position"] is Array:
		last_position = checkpoint["player_position"].duplicate()
	if status == STATUS_RUNNING:
		_emit_objective()
	last_error = ""
	return ""


func _validate(data: Dictionary) -> String:
	for key in ["schema_version", "generator", "id", "title", "type", "chapter", "area", "stages", "rewards"]:
		if not data.has(key):
			return "missing %s" % key
	if typeof(data["generator"]) != TYPE_DICTIONARY:
		return "generator must be an object"
	for key in ["tool", "version", "git_sha"]:
		if not data["generator"].has(key):
			return "generator missing %s" % key
	if typeof(data["stages"]) != TYPE_ARRAY or data["stages"].is_empty():
		return "stages must be a non-empty array"
	var numeric := _find_numeric_id(data)
	if numeric != "":
		return "numeric id is not an archetype: %s" % numeric
	for stage in data["stages"]:
		if typeof(stage) != TYPE_DICTIONARY:
			return "stage is not an object"
		if not stage.has("id") or not stage.has("objectives"):
			return "stage missing id or objectives"
		var objectives: Variant = stage["objectives"]
		if typeof(objectives) != TYPE_DICTIONARY or typeof(objectives.get("items", null)) != TYPE_ARRAY:
			return "stage objectives need items"
		if objectives["items"].is_empty():
			return "stage has no objectives"
		for item in objectives["items"]:
			if typeof(item) != TYPE_DICTIONARY or not item.has("id") or not item.has("type"):
				return "objective missing id or type"
			if not OBJECTIVE_TYPES.has(str(item["type"])):
				return "unknown objective type %s" % str(item["type"])
	return ""


func _find_numeric_id(value: Variant) -> String:
	if value is Dictionary:
		for key in value.keys():
			var child: Variant = value[key]
			if key in ["vehicle", "archetype_id", "target", "npc_id", "area_id"] and child is String and _is_numeric_id(child):
				return child
			var nested := _find_numeric_id(child)
			if nested != "":
				return nested
	elif value is Array:
		for child in value:
			if child is String and _is_numeric_id(child):
				return child
			var nested := _find_numeric_id(child)
			if nested != "":
				return nested
	return ""


func _is_numeric_id(text: String) -> bool:
	if text.is_empty():
		return false
	return text.is_valid_int()


func _missing_prerequisite() -> String:
	var block: Variant = definition.get("prerequisites", {})
	if typeof(block) != TYPE_DICTIONARY:
		return ""
	for item in block.get("all", []):
		if typeof(item) == TYPE_DICTIONARY and item.has("flag"):
			var flag := str(item["flag"])
			# New game is a sentinel, not a flag another mission writes.
			if flag == "FLAG_NEW_GAME":
				continue
			if not flags.has(flag):
				return "missing flag %s" % flag
	return ""


func _request_spawns() -> void:
	var origin: Array = last_position.duplicate()
	for character_id in definition.get("characters", []):
		if str(character_id) == "CH-001":
			continue
		spawn_requested.emit("npc.%s" % str(character_id), origin.duplicate())
	for system_name in definition.get("systems_needed", []):
		var system := str(system_name)
		if system.begins_with("vehicle."):
			spawn_requested.emit(system, origin.duplicate())


func _enter_stage() -> void:
	var stage := _current_stage()
	if stage.is_empty():
		_succeed()
		return
	if bool(stage.get("checkpoint", true)):
		_capture_checkpoint()
		checkpoint_reached.emit(_mission_id(), str(stage.get("id", "")))
	_emit_objective()


func _capture_checkpoint() -> void:
	checkpoint = {
		"flags": _copy_strings(flags),
		"objective_index": objective_index,
		"player_position": last_position.duplicate(),
		"stage_elapsed": 0.0,
		"stage_index": stage_index,
	}


func _restore(snap: Dictionary) -> void:
	stage_index = int(snap.get("stage_index", 0))
	objective_index = int(snap.get("objective_index", 0))
	flags = _as_string_array(snap.get("flags", []))
	var pos: Variant = snap.get("player_position", [0.0, 0.0, 0.0])
	last_position = pos.duplicate() if pos is Array else [0.0, 0.0, 0.0]
	stage_elapsed = float(snap.get("stage_elapsed", 0.0))


func _complete_current() -> void:
	if status != STATUS_RUNNING:
		return
	var stage := _current_stage()
	var items: Array = stage.get("objectives", {}).get("items", [])
	objective_index += 1
	objective_elapsed = 0.0
	if objective_index >= items.size():
		stage_index += 1
		objective_index = 0
		stage_elapsed = 0.0
		if stage_index >= definition.get("stages", []).size():
			_succeed()
			return
		_enter_stage()
		return
	_emit_objective()


func _succeed() -> void:
	for flag in definition.get("rewards", {}).get("flags_set", []):
		var name := str(flag)
		if not flags.has(name):
			flags.append(name)
	status = STATUS_SUCCESS
	hud_status_changed.emit(_mission_id(), status)
	mission_succeeded.emit(_mission_id())


func _fail(reason: String) -> void:
	status = STATUS_FAILED
	hud_status_changed.emit(_mission_id(), status)
	mission_failed.emit(_mission_id(), reason)


func _stage_timed_out() -> bool:
	var stage := _current_stage()
	for item in stage.get("fail_conditions", []):
		if typeof(item) != TYPE_DICTIONARY:
			continue
		if str(item.get("type", "")) == "TIME_OUT" and stage_elapsed >= float(item.get("after_s", 0.0)):
			return true
	return false


func _try_complete_area(obj: Dictionary) -> void:
	if _needs_vehicle(obj):
		if _in_vehicle and _vehicle_matches(obj, _vehicle_archetype):
			_complete_current()
		return
	_complete_current()


func _area_matches(obj: Dictionary, area_id: String) -> bool:
	return _needs_area(obj) and str(obj.get("target", "")) == area_id


func _needs_area(obj: Dictionary) -> bool:
	var otype := str(obj.get("type", ""))
	if otype == "goto":
		return true
	if otype == "drive" and str(obj.get("target", "")).begins_with("L-"):
		return true
	return false


func _needs_vehicle(obj: Dictionary) -> bool:
	return str(obj.get("type", "")) == "drive" and str(obj.get("vehicle", "")) != ""


func _vehicle_matches(obj: Dictionary, archetype_id: String) -> bool:
	var want := str(obj.get("vehicle", ""))
	return want == "" or want == archetype_id


func _position_in_volume(obj: Dictionary, player_position: Array) -> bool:
	var volume: Variant = obj.get("volume", null)
	if typeof(volume) != TYPE_DICTIONARY:
		return false
	var center: Variant = volume.get("center", null)
	if not (center is Array) or center.size() < 3 or player_position.size() < 3:
		return false
	var radius := float(volume.get("radius_m", 0.0))
	return _flat_distance(player_position, center) <= radius


func _distance_escape(obj: Dictionary, player_position: Array) -> bool:
	var target := str(obj.get("target", ""))
	if not tracked_positions.has(target):
		return false
	var there: Variant = tracked_positions[target]
	if not (there is Array):
		return false
	return _escape_reached(obj, _flat_distance(player_position, there), target)


func _escape_reached(obj: Dictionary, meters: float, target_id: String) -> bool:
	if str(obj.get("type", "")) != "evade":
		return false
	var want := str(obj.get("target", ""))
	if want != "" and target_id != "" and want != target_id:
		return false
	if meters < 0.0:
		return false
	return meters >= float(obj.get("min_distance_m", 0.0))


func _speed_reached(obj: Dictionary, speed_mps: float, archetype_id: String) -> bool:
	if not obj.has("min_speed_mps"):
		return false
	if not _in_vehicle:
		return false
	if not _vehicle_matches(obj, archetype_id):
		return false
	return speed_mps >= float(obj.get("min_speed_mps", 0.0))


func _choice_accepted(obj: Dictionary, option_id: String) -> bool:
	for option in obj.get("options", []):
		if typeof(option) == TYPE_DICTIONARY and str(option.get("id", "")) == option_id:
			var flag := str(option.get("set_flag", ""))
			if flag != "" and not flags.has(flag):
				flags.append(flag)
			return true
	return false


func _emit_objective() -> void:
	var obj := _current_objective()
	var text := ""
	var label: Variant = obj.get("text", {})
	if typeof(label) == TYPE_DICTIONARY:
		text = str(label.get("en", ""))
	objective_text_changed.emit(_mission_id(), text)


func _current_stage() -> Dictionary:
	var stages: Array = definition.get("stages", [])
	if stage_index < 0 or stage_index >= stages.size():
		return {}
	var stage: Variant = stages[stage_index]
	return stage if stage is Dictionary else {}


func _current_objective() -> Dictionary:
	var items: Array = _current_stage().get("objectives", {}).get("items", [])
	if objective_index < 0 or objective_index >= items.size():
		return {}
	var obj: Variant = items[objective_index]
	return obj if obj is Dictionary else {}


func _mission_id() -> String:
	return str(definition.get("id", ""))


func _flat_distance(a: Array, b: Array) -> float:
	var dx := float(a[0]) - float(b[0])
	var dz := float(a[2]) - float(b[2])
	return Vector2(dx, dz).length()


func _copy_strings(source: Array) -> Array:
	var out: Array = []
	for item in source:
		out.append(str(item))
	return out


func _as_string_array(value: Variant) -> Array[String]:
	var out: Array[String] = []
	if value is Array:
		for item in value:
			out.append(str(item))
	return out


func _copy_plain(value: Dictionary) -> Dictionary:
	return value.duplicate(true)
