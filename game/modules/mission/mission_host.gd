extends Node
## Thin Godot host. Polls DowGameplay at 20 Hz, forwards factory spawns, and
## registers the missions save section. Logic stays in core/mission_runner.gd.
##
## Gameplay autoload (not in this repo yet): game/modules/gameplay/dow_gameplay.gd
##   signals player_spawned, player_entered_vehicle, player_exited_vehicle,
##   interaction_performed, game_state_changed
##   queries get_player, get_player_position, get_player_velocity,
##   is_player_in_vehicle, get_current_vehicle
##   spawn_player(xform), teleport_player(xform)
## Save autoload: game/modules/gameplay/save/dow_save.gd
##   register_section(&"missions", provider)
## NPC and Vehicle factories are not here. spawn_by_archetype is the seam.

signal objective_text(text: String)
signal hud_status(status: String)
signal spawn_requested(archetype_id: String, xform: Transform3D)

const TICK_HZ := 20.0
const RunnerScript := preload("res://modules/mission/core/mission_runner.gd")

var runner = RunnerScript.new()
var read_vehicle_velocity: Callable = Callable()
var spawn_handler: Object = null

var _gameplay: Object = null
var _tick_accum := 0.0
var _connected := false


func _init() -> void:
	_bind_runner()


func _bind_runner() -> void:
	if runner.objective_text_changed.is_connected(_on_objective_text):
		return
	runner.objective_text_changed.connect(_on_objective_text)
	runner.hud_status_changed.connect(_on_hud_status)
	runner.spawn_requested.connect(_on_runner_spawn)


func _ready() -> void:
	_ensure_velocity_reader()
	_bind_runner()
	if _gameplay == null:
		set_gameplay(get_node_or_null("/root/DowGameplay"))
	else:
		_connect_gameplay()
	var save := get_node_or_null("/root/DowSave")
	if save != null and save.has_method("register_section"):
		save.register_section(&"missions", self)


func set_gameplay(node: Object) -> void:
	_disconnect_gameplay()
	_gameplay = node
	_connect_gameplay()


func missions_dir() -> String:
	var game_dir := ProjectSettings.globalize_path("res://")
	return game_dir.path_join("../data/missions").simplify_path()


func load_mission_id(mission_id: String) -> String:
	var path := missions_dir().path_join("%s.json" % mission_id.to_lower())
	return runner.load_file(path)


func start_loaded() -> String:
	return runner.start(_player_position_array())


func notify_enter_area(area_id: String) -> void:
	runner.notify({"area_id": area_id, "type": "enter_area"})


func notify_talk(npc_id: String) -> void:
	runner.notify({"npc_id": npc_id, "type": "talk"})


func notify_choice(option_id: String) -> void:
	runner.notify({"option_id": option_id, "type": "choice"})


func retry_from_checkpoint() -> void:
	runner.retry()
	_teleport_to(runner.checkpoint_position())


func spawn_by_archetype(id: String, xform: Transform3D) -> void:
	spawn_requested.emit(id, xform)
	if spawn_handler != null and spawn_handler.has_method("spawn_by_archetype"):
		spawn_handler.spawn_by_archetype(id, xform)


func save_section() -> Dictionary:
	return runner.to_save()


func load_section(data: Dictionary, version: int) -> void:
	var err: String = runner.from_save(data, version)
	if err != "":
		push_error(err)
		return
	if data.has("checkpoint") and data["checkpoint"] is Dictionary:
		var pos: Variant = data["checkpoint"].get("player_position", null)
		if pos is Array:
			_teleport_to(pos)


func _process(delta: float) -> void:
	if runner.status != RunnerScript.STATUS_RUNNING:
		return
	_tick_accum += delta
	var step := 1.0 / TICK_HZ
	while _tick_accum >= step:
		_tick_accum -= step
		_poll(step)


func _poll(delta_s: float) -> void:
	_ensure_velocity_reader()
	var gp := _gameplay
	var pos := _player_position_array()
	var in_vehicle := false
	var archetype := ""
	var speed := 0.0
	if gp != null and gp.has_method("is_player_in_vehicle"):
		in_vehicle = bool(gp.is_player_in_vehicle())
		var vehicle: Object = gp.get_current_vehicle() if gp.has_method("get_current_vehicle") else null
		if vehicle != null:
			archetype = _archetype_of(vehicle)
			var velocity: Vector3 = read_vehicle_velocity.call(vehicle)
			speed = Vector2(velocity.x, velocity.z).length()
	runner.tick(delta_s, pos, in_vehicle, archetype, speed)


func _player_position_array() -> Array:
	var gp := _gameplay
	if gp != null and gp.has_method("get_player_position"):
		var pos: Vector3 = gp.get_player_position()
		return [pos.x, pos.y, pos.z]
	return runner.last_position.duplicate()


func _teleport_to(pos: Array) -> void:
	var gp := _gameplay
	if gp == null or not gp.has_method("teleport_player") or pos.size() < 3:
		return
	gp.teleport_player(Transform3D(Basis.IDENTITY, Vector3(float(pos[0]), float(pos[1]), float(pos[2]))))


func _connect_gameplay() -> void:
	if _connected or _gameplay == null:
		return
	if _gameplay.has_signal("player_entered_vehicle"):
		_gameplay.player_entered_vehicle.connect(_on_entered_vehicle)
	if _gameplay.has_signal("player_exited_vehicle"):
		_gameplay.player_exited_vehicle.connect(_on_exited_vehicle)
	if _gameplay.has_signal("interaction_performed"):
		_gameplay.interaction_performed.connect(_on_interaction)
	_connected = true


func _disconnect_gameplay() -> void:
	if not _connected or _gameplay == null:
		return
	if _gameplay.has_signal("player_entered_vehicle") and _gameplay.player_entered_vehicle.is_connected(_on_entered_vehicle):
		_gameplay.player_entered_vehicle.disconnect(_on_entered_vehicle)
	if _gameplay.has_signal("player_exited_vehicle") and _gameplay.player_exited_vehicle.is_connected(_on_exited_vehicle):
		_gameplay.player_exited_vehicle.disconnect(_on_exited_vehicle)
	if _gameplay.has_signal("interaction_performed") and _gameplay.interaction_performed.is_connected(_on_interaction):
		_gameplay.interaction_performed.disconnect(_on_interaction)
	_connected = false


func _on_entered_vehicle(vehicle: Node, _seat: StringName) -> void:
	runner.notify({"archetype_id": _archetype_of(vehicle), "type": "enter_vehicle"})


func _on_exited_vehicle(vehicle: Node, world_pose: Transform3D) -> void:
	runner.last_position = [world_pose.origin.x, world_pose.origin.y, world_pose.origin.z]
	runner.notify({"archetype_id": _archetype_of(vehicle), "type": "exit_vehicle"})


func _on_interaction(interactable: Node, _actor: Node) -> void:
	var npc_id := ""
	if "character_id" in interactable:
		npc_id = str(interactable.character_id)
	elif "archetype_id" in interactable:
		npc_id = str(interactable.archetype_id)
	if npc_id.begins_with("npc."):
		npc_id = npc_id.trim_prefix("npc.")
	if npc_id != "":
		runner.notify({"npc_id": npc_id, "type": "talk"})


func _on_objective_text(_mission_id: String, text: String) -> void:
	objective_text.emit(text)


func _on_hud_status(_mission_id: String, status: String) -> void:
	hud_status.emit(status)


func _on_runner_spawn(archetype_id: String, position: Array) -> void:
	var origin := Vector3.ZERO
	if position.size() >= 3:
		origin = Vector3(float(position[0]), float(position[1]), float(position[2]))
	spawn_by_archetype(archetype_id, Transform3D(Basis.IDENTITY, origin))


func _ensure_velocity_reader() -> void:
	if not read_vehicle_velocity.is_valid():
		read_vehicle_velocity = Callable(self, "_velocity_from_node")


func _velocity_from_node(vehicle: Object) -> Vector3:
	# Swappable via read_vehicle_velocity. CharacterBody3D exposes velocity.
	# DowVehicle is a VehicleBody3D and exposes linear_velocity (and state().speed_mps).
	if vehicle == null:
		return Vector3.ZERO
	if "velocity" in vehicle and vehicle.velocity is Vector3:
		return vehicle.velocity
	if "linear_velocity" in vehicle and vehicle.linear_velocity is Vector3:
		return vehicle.linear_velocity
	return Vector3.ZERO


func _archetype_of(node: Object) -> String:
	if node != null and "archetype_id" in node:
		return str(node.archetype_id)
	return ""
