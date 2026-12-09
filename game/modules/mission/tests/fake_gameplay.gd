extends Node
## Local stand-in for the DowGameplay autoload. Not the Gameplay module.
## The real node will be game/modules/gameplay/dow_gameplay.gd.

signal player_spawned(player: Node3D)
signal player_entered_vehicle(vehicle: Node, seat: StringName)
signal player_exited_vehicle(vehicle: Node, world_pose: Transform3D)
signal interaction_performed(interactable: Node, actor: Node)
signal game_state_changed(old_state: int, new_state: int)

var player_position := Vector3.ZERO
var player_velocity := Vector3.ZERO
var in_vehicle := false
var current_vehicle: Node = null
var teleports: Array[Vector3] = []
var spawned: Array[Transform3D] = []


func get_player() -> Node:
	return self


func get_player_position() -> Vector3:
	return player_position


func get_player_velocity() -> Vector3:
	return player_velocity


func is_player_in_vehicle() -> bool:
	return in_vehicle


func get_current_vehicle() -> Node:
	return current_vehicle


func spawn_player(xform: Transform3D) -> void:
	player_position = xform.origin
	spawned.append(xform)


func teleport_player(xform: Transform3D) -> void:
	player_position = xform.origin
	teleports.append(xform.origin)


func spawn_by_archetype(id: String, xform: Transform3D) -> void:
	set_meta("last_spawn_id", id)
	set_meta("last_spawn_origin", xform.origin)
