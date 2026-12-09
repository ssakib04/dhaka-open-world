extends SceneTree
## Headless checks that do not need GUT. The GUT file is test_mission_runner.gd.
## Run: godot --headless --path game -s res://modules/mission/tests/run_headless.gd

const RunnerScript := preload("res://modules/mission/core/mission_runner.gd")
const HostScript := preload("res://modules/mission/mission_host.gd")
const FakeGameplayScript := preload("res://modules/mission/tests/fake_gameplay.gd")

var passed := 0
var failed := 0


func _initialize() -> void:
	_ship_files()
	_numeric()
	_sequence()
	_triggers()
	_volume_and_speed()
	_fail_retry()
	_save()
	_arc()
	print("run_headless passed=%d failed=%d" % [passed, failed])
	quit(0 if failed == 0 else 1)


func _ok(cond: bool, name: String) -> void:
	if cond:
		passed += 1
		print("ok ", name)
	else:
		failed += 1
		print("FAIL ", name)


func _ship_files() -> void:
	var host := HostScript.new()
	root.add_child(host)
	var all_ok := true
	for mission_id in ["M-004", "M-018", "M-019", "SA-002", "SA-008"]:
		var err: String = host.load_mission_id(mission_id)
		var blob := JSON.stringify(host.runner.definition)
		if err != "" or blob.contains("\"cng\""):
			all_ok = false
			print("  load ", mission_id, " ", err)
		if mission_id != "SA-002" and not blob.contains("vehicle.cng"):
			all_ok = false
	_ok(all_ok, "ship files")
	host.queue_free()


func _numeric() -> void:
	var runner = RunnerScript.new()
	var err: String = runner.load_definition(_tiny("drive", {"vehicle": "12"}))
	_ok(err == "numeric id is not an archetype: 12", "numeric id")


func _sequence() -> void:
	var runner = RunnerScript.new()
	runner.load_definition(_chain())
	runner.start()
	runner.notify({"npc_id": "CH-003", "type": "talk"})
	var still_first: bool = runner.objective_index == 0
	runner.notify({"area_id": "L-011", "type": "enter_area"})
	var second: bool = runner.objective_index == 1
	runner.notify({"archetype_id": "vehicle.cng", "type": "enter_vehicle"})
	_ok(still_first and second and runner.status == RunnerScript.STATUS_SUCCESS, "sequence")


func _triggers() -> void:
	var runner = RunnerScript.new()
	runner.load_definition(_triggers_def())
	runner.start()
	runner.notify({"area_id": "L-010", "type": "enter_area"})
	runner.notify({"archetype_id": "vehicle.cng", "type": "enter_vehicle"})
	runner.notify({"archetype_id": "vehicle.cng", "type": "exit_vehicle"})
	runner.tick(1.5, [0.0, 0.0, 0.0], false, "", 0.0)
	runner.notify({"npc_id": "CH-003", "type": "talk"})
	runner.tracked_positions["npc.CH-023"] = [0.0, 0.0, 0.0]
	runner.tick(0.1, [40.0, 0.0, 0.0], false, "", 0.0)
	_ok(runner.status == RunnerScript.STATUS_SUCCESS, "triggers")


func _volume_and_speed() -> void:
	var runner = RunnerScript.new()
	var data := _tiny("goto", {"target": "L-011", "volume": {"center": [10.0, 0.0, 0.0], "radius_m": 2.0}})
	data["stages"][0]["objectives"]["items"].append({
		"id": "O2", "min_speed_mps": 5.0, "type": "drive", "vehicle": "vehicle.cng",
	})
	runner.load_definition(data)
	runner.start()
	runner.tick(0.05, [10.0, 0.0, 1.0], false, "", 0.0)
	var moved: bool = runner.objective_index == 1
	runner.notify({"archetype_id": "vehicle.cng", "type": "enter_vehicle"})
	var held: bool = runner.objective_index == 1
	runner.tick(0.05, [10.0, 0.0, 1.0], true, "vehicle.cng", 6.0)
	_ok(moved and held and runner.status == RunnerScript.STATUS_SUCCESS, "volume and speed")


func _fail_retry() -> void:
	var runner = RunnerScript.new()
	runner.load_definition(_timeout())
	runner.start([2.0, 0.0, 3.0])
	runner.notify({"area_id": "L-011", "type": "enter_area"})
	runner.tick(5.0, [9.0, 0.0, 9.0], false, "", 0.0)
	var failed_ok: bool = runner.status == RunnerScript.STATUS_FAILED
	runner.retry()
	_ok(failed_ok and runner.status == RunnerScript.STATUS_RUNNING and runner.stage_index == 1 and runner.checkpoint_position() == [2.0, 0.0, 3.0], "fail retry")


func _save() -> void:
	var runner = RunnerScript.new()
	runner.load_definition(_chain())
	runner.start([1.0, 2.0, 3.0])
	var parsed: Variant = JSON.parse_string(JSON.stringify(runner.to_save()))
	_ok(parsed is Dictionary and parsed["version"] == 1 and runner.from_save(parsed, 1) == "", "save json")


func _arc() -> void:
	var host := HostScript.new()
	var fake := FakeGameplayScript.new()
	root.add_child(fake)
	root.add_child(host)
	host.set_gameplay(fake)
	var spawned: Array[String] = []
	host.spawn_requested.connect(func(id: String, _xform: Transform3D) -> void: spawned.append(id))
	fake.player_position = Vector3(2, 0, 3)
	host.load_mission_id("M-004")
	host.start_loaded()
	host.notify_enter_area("L-011")
	host.notify_talk("CH-003")
	var rig := Node.new()
	rig.set_script(load("res://modules/mission/tests/archetype_node.gd"))
	rig.archetype_id = "vehicle.cng"
	rig.velocity = Vector3(4, 0, 0)
	fake.in_vehicle = true
	fake.current_vehicle = rig
	fake.player_entered_vehicle.emit(rig, &"seat_driver")
	host.notify_enter_area("L-010")
	var m004: bool = host.runner.status == RunnerScript.STATUS_SUCCESS and spawned.has("vehicle.cng")
	host.load_mission_id("M-018")
	host.start_loaded()
	host.notify_enter_area("L-016")
	host.notify_talk("CH-023")
	fake.player_entered_vehicle.emit(rig, &"seat_driver")
	host.runner.tracked_positions["npc.CH-023"] = [0.0, 0.0, 0.0]
	fake.player_position = Vector3(40, 0, 0)
	host._poll(0.05)
	var m018: bool = host.runner.status == RunnerScript.STATUS_SUCCESS
	host.load_mission_id("M-019")
	host.start_loaded()
	host.notify_enter_area("L-011")
	var npc := Node.new()
	npc.set_script(load("res://modules/mission/tests/archetype_node.gd"))
	npc.character_id = "CH-003"
	fake.interaction_performed.emit(npc, fake)
	host.notify_choice("tell")
	var m019: bool = host.runner.status == RunnerScript.STATUS_SUCCESS and host.runner.flags.has("FLAG_M019_TELL")
	host.runner.tick(181.0, [50.0, 0.0, 50.0], false, "", 0.0)
	# Arc already succeeded; a fresh timeout check uses a new host below.
	var save_text := JSON.stringify(host.save_section())
	var section: Variant = JSON.parse_string(save_text)
	_ok(m004 and m018 and m019 and section is Dictionary and section["mission_id"] == "M-019", "ship arc")
	rig.free()
	npc.free()

	var host2 := HostScript.new()
	var fake2 := FakeGameplayScript.new()
	root.add_child(fake2)
	root.add_child(host2)
	host2.set_gameplay(fake2)
	fake2.player_position = Vector3(2, 0, 3)
	host2.load_mission_id("M-004")
	host2.start_loaded()
	host2.notify_enter_area("L-011")
	host2.notify_talk("CH-003")
	host2.runner.tick(181.0, [50.0, 0.0, 50.0], false, "", 0.0)
	var failed_ok: bool = host2.runner.status == RunnerScript.STATUS_FAILED
	host2.retry_from_checkpoint()
	_ok(failed_ok and host2.runner.status == RunnerScript.STATUS_RUNNING and is_equal_approx(fake2.player_position.x, 2.0), "teleport")


func _chain() -> Dictionary:
	return {
		"area": "AREA-MIR10", "chapter": "CHAP-03",
		"generator": {"git_sha": "t", "tool": "t", "version": "0.1.0"},
		"id": "M-004", "rewards": {"flags_set": ["FLAG_M004_DONE"]}, "schema_version": "0.1.0",
		"stages": [{"id": "S1", "objectives": {"items": [
			{"id": "O1", "target": "L-011", "type": "goto"},
			{"id": "O2", "type": "drive", "vehicle": "vehicle.cng"},
		], "mode": "sequence"}}],
		"title": {"en": "t"}, "type": "main",
	}


func _triggers_def() -> Dictionary:
	return {
		"area": "AREA-MIR10", "chapter": "CHAP-03",
		"generator": {"git_sha": "t", "tool": "t", "version": "0.1.0"},
		"id": "M-001", "rewards": {"flags_set": []}, "schema_version": "0.1.0",
		"stages": [{"id": "S1", "objectives": {"items": [
			{"id": "O1", "target": "L-010", "type": "goto"},
			{"id": "O2", "type": "drive", "vehicle": "vehicle.cng"},
			{"action": "exit", "id": "O3", "type": "operate", "vehicle": "vehicle.cng"},
			{"id": "O4", "time_limit_s": 1.0, "type": "wait"},
			{"id": "O5", "target": "CH-003", "type": "talk"},
			{"id": "O6", "min_distance_m": 30.0, "target": "npc.CH-023", "type": "evade"},
		], "mode": "sequence"}}],
		"title": {"en": "t"}, "type": "main",
	}


func _timeout() -> Dictionary:
	return {
		"area": "AREA-MIR10", "chapter": "CHAP-03",
		"generator": {"git_sha": "t", "tool": "t", "version": "0.1.0"},
		"id": "M-004", "rewards": {"flags_set": []}, "schema_version": "0.1.0",
		"stages": [
			{"checkpoint": true, "id": "S1", "objectives": {"items": [{"id": "O1", "target": "L-011", "type": "goto"}], "mode": "sequence"}},
			{"checkpoint": true, "fail_conditions": [{"after_s": 4.0, "type": "TIME_OUT"}], "id": "S2", "objectives": {"items": [{"id": "O1", "target": "L-010", "type": "goto"}], "mode": "sequence"}},
		],
		"title": {"en": "t"}, "type": "main",
	}


func _tiny(otype: String, extra: Dictionary) -> Dictionary:
	var item := {"id": "O1", "type": otype}
	item.merge(extra)
	return {
		"area": "AREA-MIR10", "chapter": "CHAP-03",
		"generator": {"git_sha": "t", "tool": "t", "version": "0.1.0"},
		"id": "M-004", "rewards": {"flags_set": []}, "schema_version": "0.1.0",
		"stages": [{"id": "S1", "objectives": {"items": [item], "mode": "sequence"}}],
		"title": {"en": "t"}, "type": "main",
	}
