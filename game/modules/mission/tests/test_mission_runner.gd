extends GutTest
## GUT tests for the mission runner. Gameplay vendors GUT at res://addons/gut.
## This file is not a GUT copy.

const RunnerScript := preload("res://modules/mission/core/mission_runner.gd")
const HostScript := preload("res://modules/mission/mission_host.gd")
const FakeGameplayScript := preload("res://modules/mission/tests/fake_gameplay.gd")
const FakeSaveScript := preload("res://modules/mission/tests/fake_save.gd")


func test_ship_files_load_and_use_vehicle_cng() -> void:
	var host := HostScript.new()
	add_child_autofree(host)
	for mission_id in ["M-004", "M-018", "M-019", "SA-002", "SA-008"]:
		var err: String = host.load_mission_id(mission_id)
		assert_eq(err, "", "load %s" % mission_id)
		var blob := JSON.stringify(host.runner.definition)
		assert_false(blob.contains("\"cng\""), mission_id)
		if mission_id != "SA-002":
			assert_true(blob.contains("vehicle.cng"), mission_id)
	host.queue_free()


func test_rejects_numeric_archetype() -> void:
	var runner = RunnerScript.new()
	var err: String = runner.load_definition(_tiny("drive", {"vehicle": "12"}))
	assert_eq(err, "numeric id is not an archetype: 12")


func test_objectives_run_in_sequence() -> void:
	var runner = RunnerScript.new()
	assert_eq(runner.load_definition(_chain_def()), "")
	assert_eq(runner.start(), "")
	runner.notify({"npc_id": "CH-003", "type": "talk"})
	assert_eq(runner.objective_index, 0, "talk does not finish a goto")
	runner.notify({"area_id": "L-011", "type": "enter_area"})
	assert_eq(runner.objective_index, 1)
	runner.notify({"archetype_id": "vehicle.cng", "type": "enter_vehicle"})
	assert_eq(runner.status, RunnerScript.STATUS_SUCCESS)


func test_each_trigger() -> void:
	var runner = RunnerScript.new()
	assert_eq(runner.load_definition(_trigger_def()), "")
	assert_eq(runner.start([0.0, 0.0, 0.0]), "")
	runner.notify({"area_id": "L-010", "type": "enter_area"})
	runner.notify({"archetype_id": "vehicle.cng", "type": "enter_vehicle"})
	runner.notify({"archetype_id": "vehicle.cng", "type": "exit_vehicle"})
	runner.tick(1.5, [0.0, 0.0, 0.0], false, "", 0.0)
	runner.notify({"npc_id": "CH-003", "type": "talk"})
	runner.tracked_positions["npc.CH-023"] = [0.0, 0.0, 0.0]
	runner.tick(0.1, [40.0, 0.0, 0.0], false, "", 0.0)
	assert_eq(runner.status, RunnerScript.STATUS_SUCCESS)


func test_volume_enter_and_speed_poll() -> void:
	var runner = RunnerScript.new()
	var data := _tiny("goto", {
		"target": "L-011",
		"volume": {"center": [10.0, 0.0, 0.0], "radius_m": 2.0},
	})
	data["stages"][0]["objectives"]["items"].append({
		"id": "O2",
		"min_speed_mps": 5.0,
		"type": "drive",
		"vehicle": "vehicle.cng",
	})
	assert_eq(runner.load_definition(data), "")
	assert_eq(runner.start(), "")
	runner.tick(0.05, [10.0, 0.0, 1.0], false, "", 0.0)
	assert_eq(runner.objective_index, 1)
	runner.notify({"archetype_id": "vehicle.cng", "type": "enter_vehicle"})
	runner.tick(0.05, [10.0, 0.0, 1.0], true, "vehicle.cng", 6.0)
	assert_eq(runner.status, RunnerScript.STATUS_SUCCESS)


func test_fail_and_retry_restores_checkpoint() -> void:
	var runner = RunnerScript.new()
	assert_eq(runner.load_definition(_timeout_def()), "")
	assert_eq(runner.start([2.0, 0.0, 3.0]), "")
	runner.notify({"area_id": "L-011", "type": "enter_area"})
	assert_eq(runner.stage_index, 1)
	runner.tick(5.0, [9.0, 0.0, 9.0], false, "", 0.0)
	assert_eq(runner.status, RunnerScript.STATUS_FAILED)
	runner.retry()
	assert_eq(runner.status, RunnerScript.STATUS_RUNNING)
	assert_eq(runner.stage_index, 1)
	assert_eq(runner.objective_index, 0)
	assert_eq(runner.checkpoint_position(), [2.0, 0.0, 3.0])


func test_save_section_is_json_safe() -> void:
	var runner = RunnerScript.new()
	assert_eq(runner.load_definition(_chain_def()), "")
	assert_eq(runner.start([1.0, 2.0, 3.0]), "")
	var encoded := JSON.stringify(runner.to_save())
	var parsed: Variant = JSON.parse_string(encoded)
	assert_true(parsed is Dictionary)
	assert_eq(int(parsed["version"]), 1)
	assert_eq(runner.from_save(parsed, 1), "")


func test_ship_arc_success() -> void:
	var host := HostScript.new()
	var fake := FakeGameplayScript.new()
	var save := FakeSaveScript.new()
	add_child_autofree(save)
	add_child_autofree(fake)
	add_child_autofree(host)
	host.set_gameplay(fake)
	var spawned: Array[String] = []
	host.spawn_requested.connect(func(id: String, _xform: Transform3D) -> void: spawned.append(id))
	assert_eq(host.load_mission_id("M-004"), "")
	assert_eq(host.start_loaded(), "")
	assert_true(spawned.has("vehicle.cng"))
	assert_true(spawned.has("npc.CH-003"))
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
	assert_eq(host.runner.status, RunnerScript.STATUS_SUCCESS)
	assert_true(host.runner.flags.has("FLAG_M004_DONE"))
	assert_eq(host.load_mission_id("M-018"), "")
	assert_eq(host.start_loaded(), "")
	host.notify_enter_area("L-016")
	host.notify_talk("CH-023")
	fake.player_entered_vehicle.emit(rig, &"seat_driver")
	host.runner.tracked_positions["npc.CH-023"] = [0.0, 0.0, 0.0]
	fake.player_position = Vector3(40, 0, 0)
	host._poll(0.05)
	assert_eq(host.runner.status, RunnerScript.STATUS_SUCCESS)
	assert_eq(host.load_mission_id("M-019"), "")
	assert_eq(host.start_loaded(), "")
	host.notify_enter_area("L-011")
	var npc := Node.new()
	npc.set_script(load("res://modules/mission/tests/archetype_node.gd"))
	npc.character_id = "CH-003"
	fake.interaction_performed.emit(npc, fake)
	host.notify_choice("tell")
	assert_eq(host.runner.status, RunnerScript.STATUS_SUCCESS)
	assert_true(host.runner.flags.has("FLAG_M019_TELL"))
	var save_node := FakeSaveScript.new()
	add_child_autofree(save_node)
	save_node.register_section(&"missions", host)
	var section: Dictionary = save_node.providers["missions"].save_section()
	assert_eq(JSON.parse_string(JSON.stringify(section))["mission_id"], "M-019")
	rig.free()
	npc.free()


func test_retry_teleports_player() -> void:
	var host := HostScript.new()
	var fake := FakeGameplayScript.new()
	add_child_autofree(fake)
	add_child_autofree(host)
	host.set_gameplay(fake)
	fake.player_position = Vector3(2, 0, 3)
	assert_eq(host.load_mission_id("M-004"), "")
	assert_eq(host.start_loaded(), "")
	host.notify_enter_area("L-011")
	host.notify_talk("CH-003")
	fake.player_position = Vector3(50, 0, 50)
	host.runner.tick(181.0, [50.0, 0.0, 50.0], false, "", 0.0)
	assert_eq(host.runner.status, RunnerScript.STATUS_FAILED)
	host.retry_from_checkpoint()
	assert_eq(host.runner.status, RunnerScript.STATUS_RUNNING)
	assert_almost_eq(fake.player_position.x, 2.0, 0.001)
	assert_almost_eq(fake.player_position.z, 3.0, 0.001)


func _chain_def() -> Dictionary:
	return {
		"area": "AREA-MIR10",
		"chapter": "CHAP-03",
		"generator": {"git_sha": "test", "tool": "test", "version": "0.1.0"},
		"id": "M-004",
		"rewards": {"flags_set": ["FLAG_M004_DONE"]},
		"schema_version": "0.1.0",
		"stages": [{
			"id": "S1",
			"objectives": {"items": [
				{"id": "O1", "target": "L-011", "type": "goto"},
				{"id": "O2", "type": "drive", "vehicle": "vehicle.cng"},
			], "mode": "sequence"},
		}],
		"title": {"en": "t"},
		"type": "main",
	}


func _trigger_def() -> Dictionary:
	return {
		"area": "AREA-MIR10",
		"chapter": "CHAP-03",
		"generator": {"git_sha": "test", "tool": "test", "version": "0.1.0"},
		"id": "M-001",
		"rewards": {"flags_set": []},
		"schema_version": "0.1.0",
		"stages": [{
			"id": "S1",
			"objectives": {"items": [
				{"id": "O1", "target": "L-010", "type": "goto"},
				{"id": "O2", "type": "drive", "vehicle": "vehicle.cng"},
				{"action": "exit", "id": "O3", "type": "operate", "vehicle": "vehicle.cng"},
				{"id": "O4", "time_limit_s": 1.0, "type": "wait"},
				{"id": "O5", "target": "CH-003", "type": "talk"},
				{"id": "O6", "min_distance_m": 30.0, "target": "npc.CH-023", "type": "evade"},
			], "mode": "sequence"},
		}],
		"title": {"en": "t"},
		"type": "main",
	}


func _timeout_def() -> Dictionary:
	return {
		"area": "AREA-MIR10",
		"chapter": "CHAP-03",
		"generator": {"git_sha": "test", "tool": "test", "version": "0.1.0"},
		"id": "M-004",
		"rewards": {"flags_set": ["FLAG_M004_DONE"]},
		"schema_version": "0.1.0",
		"stages": [
			{
				"checkpoint": true,
				"id": "S1",
				"objectives": {"items": [{"id": "O1", "target": "L-011", "type": "goto"}], "mode": "sequence"},
			},
			{
				"checkpoint": true,
				"fail_conditions": [{"after_s": 4.0, "type": "TIME_OUT"}],
				"id": "S2",
				"objectives": {"items": [{"id": "O1", "target": "L-010", "type": "goto"}], "mode": "sequence"},
			},
		],
		"title": {"en": "t"},
		"type": "main",
	}


func _tiny(otype: String, extra: Dictionary) -> Dictionary:
	var item := {"id": "O1", "type": otype}
	item.merge(extra)
	return {
		"area": "AREA-MIR10",
		"chapter": "CHAP-03",
		"generator": {"git_sha": "test", "tool": "test", "version": "0.1.0"},
		"id": "M-004",
		"rewards": {"flags_set": []},
		"schema_version": "0.1.0",
		"stages": [{"id": "S1", "objectives": {"items": [item], "mode": "sequence"}}],
		"title": {"en": "t"},
		"type": "main",
	}
