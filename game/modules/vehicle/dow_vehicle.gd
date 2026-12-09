class_name DowVehicle
extends VehicleBody3D

## Production vehicle node. Godot physics. Jolt maturity in 4.7 is unverified.
## Mass is the sourced CNG kerb, 398 kg [S2]. Forces and the speed cap are [TUNE].
## The real RE is a 3-wheeler. Four VehicleWheel3D nodes are the VehicleBody3D stand-in.

const MASS_KG := 398.0
const TOP_SPEED_KPH := 65.0  # [TUNE] top of the sourced 63–65 km/h band [S2, S3]
const MAX_ENGINE_FORCE := 3500.0  # [TUNE] newtons, not the real 6.55 kW
const MAX_BRAKE := 200.0  # [TUNE]
const MAX_STEER := 0.55  # [TUNE] radians

var ai_control := {
	"throttle": 0.0,
	"brake": 0.0,
	"steer": 0.0,
	"handbrake": false,
	"gear": 0,
	"horn": false,
}
var driving_input := {
	"throttle": 0.0,
	"brake": 0.0,
	"steer": 0.0,
	"handbrake": false,
	"horn": false,
	"gear": 0,
	"look_yaw": 0.0,
	"look_pitch": 0.0,
}

var _player_id := -1
var _seat_id := 0
var _occupied := false
var _handed := false
var _suspended := false
var _lod := "Kinematic"
var _camera: Camera3D
var _seat: Marker3D
var _steer_wheels: Array[VehicleWheel3D] = []

func _ready() -> void:
	mass = MASS_KG
	can_sleep = false
	_camera = get_node("Camera3D") as Camera3D
	# Name is still open: seat_driver vs Seat_Driver. This build uses seat_driver.
	_seat = get_node("seat_driver") as Marker3D
	for child in get_children():
		if child is VehicleWheel3D and (child as VehicleWheel3D).use_as_steering:
			_steer_wheels.append(child as VehicleWheel3D)

func _physics_process(_dt: float) -> void:
	var inp := _active_input()
	var throttle := float(inp["throttle"])
	var brake_in := float(inp["brake"])
	engine_force = throttle * MAX_ENGINE_FORCE
	brake = brake_in * MAX_BRAKE
	if bool(inp["handbrake"]):
		brake = MAX_BRAKE
	var steer := float(inp["steer"]) * MAX_STEER
	for wheel in _steer_wheels:
		wheel.steering = steer

func _integrate_forces(state: PhysicsDirectBodyState3D) -> void:
	var velocity := state.linear_velocity
	var speed := velocity.length()
	var cap := TOP_SPEED_KPH / 3.6
	if speed > cap:
		velocity = velocity * (cap / speed)
		speed = cap
	# [TUNE] extra stop so a full brake reaches rest. Wheel brake alone did not in headless.
	if brake > 10.0 and engine_force < 1.0 and speed > 0.001:
		var drop := minf(speed, 14.0 * state.step)
		velocity = velocity * ((speed - drop) / speed)
	state.linear_velocity = velocity

func set_control(control: Dictionary) -> void:
	ai_control = control.duplicate()

func state() -> Dictionary:
	return {
		"id": 1,
		"speed_mps": linear_velocity.length(),
		"lod": _lod,
		"handed": _handed,
	}

func set_lod(lod_name: String) -> void:
	_lod = lod_name

func RequestEnter(player_id: int, seat: int) -> Dictionary:
	if _occupied:
		return {"ok": false, "reason": "Occupied"}
	_occupied = true
	_player_id = player_id
	_seat_id = seat
	return {"ok": true, "seat_id": seat, "seat_world_pose": _seat.global_position}

func RequestExit(player_id: int, seat: int, preferred_side: String) -> Dictionary:
	if not _handed or player_id != _player_id or seat != _seat_id:
		return {"ok": false, "reason": "Busy"}
	var pose := _choose_exit_pose(preferred_side)
	return {"ok": true, "world_pose": pose, "yaw": rotation.y}

func HandOverInput(player_id: int, seat: int) -> void:
	if player_id != _player_id or seat != _seat_id:
		return
	_handed = true
	_suspended = false
	_camera.current = true

func SuspendInput(player_id: int) -> void:
	if player_id == _player_id:
		_suspended = true

func ResumeInput(player_id: int) -> void:
	if player_id == _player_id:
		_suspended = false

func ReleaseInput(player_id: int) -> void:
	if player_id != _player_id:
		return
	_handed = false
	_occupied = false
	_suspended = false
	_camera.current = false
	driving_input = {
		"throttle": 0.0,
		"brake": 0.0,
		"steer": 0.0,
		"handbrake": false,
		"horn": false,
		"gear": 0,
		"look_yaw": 0.0,
		"look_pitch": 0.0,
	}

func seat_marker() -> Marker3D:
	return _seat

func _active_input() -> Dictionary:
	if _suspended:
		return {"throttle": 0.0, "brake": 1.0, "steer": 0.0, "handbrake": true, "horn": false, "gear": 0}
	if _handed:
		return driving_input
	return ai_control

func _choose_exit_pose(preferred_side: String) -> Vector3:
	# RHD CNG: the driver sits on the vehicle's right. [TUNE] offsets, not a sourced door position.
	var order: Array[String] = []
	if preferred_side == "left":
		order = ["left", "right", "back"]
	elif preferred_side == "back":
		order = ["back", "right", "left"]
	else:
		order = ["right", "left", "back"]
	var offsets := {
		"right": Vector3(1.3, 0.2, -0.2),
		"left": Vector3(-1.3, 0.2, -0.2),
		"back": Vector3(0.0, 0.2, 1.5),
	}
	for side in order:
		var world: Vector3 = global_transform * (offsets[side] as Vector3)
		if _clearance_ok(world):
			return world
	return global_transform * (offsets["back"] as Vector3)

func _clearance_ok(world: Vector3) -> bool:
	var space := get_world_3d().direct_space_state
	if space == null:
		return true
	var from := global_position + Vector3(0, 0.6, 0)
	var across := PhysicsRayQueryParameters3D.create(from, world + Vector3(0, 0.6, 0))
	across.exclude = [get_rid()]
	if not space.intersect_ray(across).is_empty():
		return false
	var down := PhysicsRayQueryParameters3D.create(world + Vector3(0, 1.5, 0), world + Vector3(0, -2.0, 0))
	down.exclude = [get_rid()]
	return not space.intersect_ray(down).is_empty()
