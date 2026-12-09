extends Node3D

var _failures: int = 0

func _ready() -> void:
	_run()

func _run() -> void:
	await get_tree().physics_frame
	var vehicle := $DowSandboxVehicle as DowVehicle
	if vehicle == null:
		print("FAIL sandbox is not DowVehicle")
		get_tree().quit(1)
		return
	_test_handoff(vehicle)
	await _test_motion(vehicle)
	if _failures == 0:
		print("PASS vehicle headless tests")
		get_tree().quit(0)
	else:
		print("FAIL vehicle headless tests ", _failures)
		get_tree().quit(1)

func _test_handoff(vehicle: DowVehicle) -> void:
	var early := vehicle.RequestExit(1, 0, "right")
	_check(bool(early["ok"]) == false, "exit before enter is denied")
	var entered: Dictionary = vehicle.RequestEnter(1, 0)
	_check(bool(entered["ok"]), "RequestEnter grants")
	var again: Dictionary = vehicle.RequestEnter(2, 0)
	_check(bool(again["ok"]) == false, "second enter is occupied")
	vehicle.HandOverInput(1, 0)
	_check(vehicle.get_node("Camera3D").current, "camera current after HandOverInput")
	_check(vehicle.seat_marker() != null, "seat marker exists")
	vehicle.SuspendInput(1)
	vehicle.ResumeInput(1)
	var exited: Dictionary = vehicle.RequestExit(1, 0, "right")
	_check(bool(exited["ok"]), "RequestExit grants")
	_check(exited.has("world_pose"), "ExitGrant has world_pose")
	var pose: Vector3 = exited["world_pose"]
	_check(pose.x > vehicle.global_position.x, "driver side is +X of the body")
	vehicle.ReleaseInput(1)
	_check(vehicle.get_node("Camera3D").current == false, "camera off after ReleaseInput")

func _test_motion(vehicle: DowVehicle) -> void:
	vehicle.set_control({
		"throttle": 1.0,
		"brake": 0.0,
		"steer": 0.0,
		"handbrake": false,
		"gear": 1,
		"horn": false,
	})
	var start := vehicle.global_position
	await _frames(90)
	var speed_after := vehicle.linear_velocity.length()
	print("speed_after_throttle_mps ", speed_after, " moved ", start.distance_to(vehicle.global_position))
	_check(speed_after > 0.5, "throttle accelerates")
	_check(start.distance_to(vehicle.global_position) > 0.2, "vehicle moves")
	vehicle.set_control({
		"throttle": 0.0,
		"brake": 1.0,
		"steer": 0.0,
		"handbrake": false,
		"gear": 1,
		"horn": false,
	})
	await _frames(180)
	var speed_brake := vehicle.linear_velocity.length()
	print("speed_after_brake_mps ", speed_brake)
	_check(speed_brake < 0.4, "brake stops")
	vehicle.set_control({
		"throttle": 1.0,
		"brake": 0.0,
		"steer": 0.8,
		"handbrake": false,
		"gear": 1,
		"horn": false,
	})
	var x0 := vehicle.global_position.x
	await _frames(90)
	print("steer_dx ", vehicle.global_position.x - x0, " wheel ", vehicle.get_node("WheelFL").steering)
	_check(absf(vehicle.global_position.x - x0) > 0.05 or absf(vehicle.get_node("WheelFL").steering) > 0.05, "steering turns")
	# Cap: force a high velocity and let _integrate_forces clamp it.
	vehicle.linear_velocity = Vector3(0, 0, -40.0)
	await _frames(5)
	var capped := vehicle.linear_velocity.length()
	print("capped_speed_mps ", capped, " cap ", 65.0 / 3.6)
	_check(capped <= (65.0 / 3.6) + 0.5, "top speed capped near 65 km/h")

func _frames(count: int) -> void:
	for _i in count:
		await get_tree().physics_frame

func _check(cond: bool, label: String) -> void:
	if cond:
		print("ok ", label)
	else:
		print("FAIL ", label)
		_failures += 1
