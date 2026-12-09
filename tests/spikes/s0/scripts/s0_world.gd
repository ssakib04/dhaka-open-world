@tool
extends Node3D

## Stand-in 500 m scene for spike S-0. Counts come from data/scene_manifest.json.
## This is not the game, and it does not implement the World Generation module.
## The 256 m tile load is a local stand-in that reads a WorldTile-shaped JSON file.

const MANIFEST_PATH := "res://data/scene_manifest.json"
const TILE_PATH := "res://data/tile_+0_+0.json"

var manifest: Dictionary = {}
var buildings: int = 0
var statistical_pedestrians: int = 0
var animated_pedestrians: int = 0
var simulated_vehicles: int = 0
var lighting: String = ""
var tile_load_frame_ms: float = -1.0
var tile_loaded: bool = false
var tile_unloaded: bool = false

var _ped_mesh: MultiMesh
var _ped_bases: Array[Vector3] = []
var _vehicles: Array[Node3D] = []
var _animated: Array[Node3D] = []
var _ai_steps: int = 0
var _ai_accum: float = 0.0
var _tile: Node3D
var _tile_op_pending: bool = false


func _ready() -> void:
	if get_node_or_null("Generated") != null:
		return
	_load_manifest()
	_build()


func step_logic(delta: float) -> void:
	if Engine.is_editor_hint():
		return
	# AI and the stand-in sim run at 20 Hz. Godot's physics server still ticks
	# at physics/common/physics_ticks_per_second (60) with max_physics_steps_per_frame 4.
	var step := 1.0 / float(ProjectSettings.get_setting("s0/ai_logic_hz"))
	_ai_accum += delta
	while _ai_accum >= step:
		_ai_accum -= step
		_run_ai(step)
		if _ai_accum > 0.25:
			_ai_accum = 0.0
			break


func _run_ai(step: float) -> void:
	_ai_steps += 1
	var time := float(_ai_steps) * step
	if _ped_mesh != null:
		for index in _ped_bases.size():
			var base := _ped_bases[index]
			var offset := sin(time + float(index) * 0.17) * 0.6
			var transform := Transform3D(Basis.IDENTITY, base + Vector3(offset, 0.0, 0.0))
			_ped_mesh.set_instance_transform(index, transform)
	for index in _vehicles.size():
		var vehicle := _vehicles[index]
		var z := fposmod(time * 8.0 + float(index) * 16.0, 480.0) - 240.0
		vehicle.position = Vector3(0.0, 0.6, z)
	for index in _animated.size():
		var body := _animated[index]
		body.position.y = 1.0 + sin(time * 2.0 + float(index)) * 0.25
	if _ai_steps == 10:
		_load_tile()
		_tile_op_pending = true
	elif _ai_steps == 20:
		_unload_tile()
		_tile_op_pending = true


func consume_tile_op() -> bool:
	var pending := _tile_op_pending
	_tile_op_pending = false
	return pending


func note_tile_frame_ms(frame_ms: float) -> void:
	if tile_load_frame_ms < 0.0 or frame_ms > tile_load_frame_ms:
		tile_load_frame_ms = frame_ms


func _load_manifest() -> void:
	var text := FileAccess.get_file_as_string(MANIFEST_PATH)
	var parsed: Variant = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("S-0 manifest missing or not an object")
		return
	manifest = parsed
	buildings = int(manifest.get("buildings", 0))
	statistical_pedestrians = int(manifest.get("statistical_pedestrians", 0))
	animated_pedestrians = int(manifest.get("animated_pedestrians", 0))
	simulated_vehicles = int(manifest.get("simulated_vehicles", 0))
	lighting = str(manifest.get("lighting", ""))


func _build() -> void:
	var generated := Node3D.new()
	generated.name = "Generated"
	add_child(generated)

	var env_node := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.55, 0.62, 0.7)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.65, 0.65, 0.68)
	environment.ambient_light_energy = 0.35
	env_node.environment = environment
	generated.add_child(env_node)

	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(500, 500)
	var ground_mat := StandardMaterial3D.new()
	ground_mat.albedo_color = Color(0.35, 0.42, 0.32)
	plane.material = ground_mat
	ground.mesh = plane
	ground.name = "Terrain"
	generated.add_child(ground)

	var road := MeshInstance3D.new()
	var road_box := BoxMesh.new()
	road_box.size = Vector3(8, 0.15, 500)
	var road_mat := StandardMaterial3D.new()
	road_mat.albedo_color = Color(0.25, 0.25, 0.27)
	road_box.material = road_mat
	road.mesh = road_box
	road.position = Vector3(0, 0.08, 0)
	road.name = "Road"
	generated.add_child(road)

	var light := DirectionalLight3D.new()
	light.name = "Sun"
	light.rotation_degrees = Vector3(-55, 30, 0)
	light.shadow_enabled = false
	generated.add_child(light)

	var camera := Camera3D.new()
	camera.look_at_from_position(Vector3(0, 90, 140), Vector3.ZERO)
	camera.current = true
	generated.add_child(camera)

	_add_buildings(generated)
	_add_pedestrians(generated)
	_add_animated(generated)
	_add_vehicles(generated)
	_add_physics(generated)
	_add_bangla_label(generated)


func _add_buildings(parent: Node3D) -> void:
	var box := BoxMesh.new()
	box.size = Vector3(8, 12, 8)
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.72, 0.7, 0.66)
	box.material = material
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.mesh = box
	multi.instance_count = buildings
	var columns := 30
	for index in buildings:
		var column := index % columns
		var row := int(index / columns)
		var height := 12.0
		var x := -240.0 + float(column) * 16.0
		if absf(x) < 10.0:
			x = 12.0 if x >= 0.0 else -12.0
		var z := -230.0 + float(row) * 22.0
		var transform := Transform3D(Basis.IDENTITY, Vector3(x, height * 0.5, z))
		multi.set_instance_transform(index, transform)
	var instance := MultiMeshInstance3D.new()
	instance.name = "Buildings"
	instance.multimesh = multi
	parent.add_child(instance)


func _add_pedestrians(parent: Node3D) -> void:
	var capsule := CapsuleMesh.new()
	capsule.radius = 0.3
	capsule.height = 1.6
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.85, 0.45, 0.3)
	capsule.material = material
	_ped_mesh = MultiMesh.new()
	_ped_mesh.transform_format = MultiMesh.TRANSFORM_3D
	_ped_mesh.mesh = capsule
	_ped_mesh.instance_count = statistical_pedestrians
	for index in statistical_pedestrians:
		var side := -6.0 if index % 2 == 0 else 6.0
		var z := -240.0 + float(index % 200) * 2.4
		var base := Vector3(side, 0.9, z)
		_ped_bases.append(base)
		_ped_mesh.set_instance_transform(index, Transform3D(Basis.IDENTITY, base))
	var instance := MultiMeshInstance3D.new()
	instance.name = "StatisticalPedestrians"
	instance.multimesh = _ped_mesh
	parent.add_child(instance)


func _add_animated(parent: Node3D) -> void:
	for index in animated_pedestrians:
		var body := MeshInstance3D.new()
		var mesh := CapsuleMesh.new()
		mesh.radius = 0.35
		mesh.height = 1.7
		var material := StandardMaterial3D.new()
		material.albedo_color = Color(0.3, 0.45, 0.75)
		mesh.material = material
		body.mesh = mesh
		body.name = "Animated_%d" % index
		body.position = Vector3(-20.0 + float(index % 15) * 2.5, 1.0, -40.0 + float(int(index / 15)) * 3.0)
		parent.add_child(body)
		_animated.append(body)


func _add_vehicles(parent: Node3D) -> void:
	for index in simulated_vehicles:
		var body := MeshInstance3D.new()
		var mesh := BoxMesh.new()
		mesh.size = Vector3(1.8, 1.2, 4.0)
		var material := StandardMaterial3D.new()
		material.albedo_color = Color(0.8, 0.25, 0.2)
		mesh.material = material
		body.mesh = mesh
		body.name = "Vehicle_%d" % index
		body.position = Vector3(0.0, 0.6, -200.0 + float(index) * 12.0)
		parent.add_child(body)
		_vehicles.append(body)


func _add_physics(parent: Node3D) -> void:
	var floor_body := StaticBody3D.new()
	floor_body.name = "PhysicsFloor"
	var floor_shape := CollisionShape3D.new()
	var floor_box := BoxShape3D.new()
	floor_box.size = Vector3(500, 1, 500)
	floor_shape.shape = floor_box
	floor_body.position = Vector3(0, -0.5, 0)
	floor_body.add_child(floor_shape)
	parent.add_child(floor_body)

	var body := RigidBody3D.new()
	body.name = "PhysicsProbe"
	body.position = Vector3(2, 3, 2)
	var shape_node := CollisionShape3D.new()
	var cube := BoxShape3D.new()
	cube.size = Vector3(0.5, 0.5, 0.5)
	shape_node.shape = cube
	body.add_child(shape_node)
	parent.add_child(body)


func _add_bangla_label(_parent: Node) -> void:
	var layer := CanvasLayer.new()
	layer.name = "BanglaLabel"
	var label := Label.new()
	label.text = "ঢাকা"
	label.position = Vector2(16, 16)
	var font := FontFile.new()
	var err := font.load_dynamic_font("res://fonts/NotoSansBengali-VF.ttf")
	if err != OK:
		push_error("C7 font failed to load in the spike scene")
	else:
		label.add_theme_font_override("font", font)
		label.add_theme_font_size_override("font_size", 32)
	layer.add_child(label)
	add_child(layer)


func _load_tile() -> void:
	var text := FileAccess.get_file_as_string(TILE_PATH)
	var parsed: Variant = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("S-0 tile JSON missing")
		return
	var bounds: Array = parsed.get("bounds", [])
	if bounds.size() != 4:
		push_error("S-0 tile bounds missing")
		return
	var width := float(bounds[2]) - float(bounds[0])
	var depth := float(bounds[3]) - float(bounds[1])
	_tile = Node3D.new()
	_tile.name = "Tile_%s" % str(parsed.get("tile_id", "unknown"))
	var mesh_instance := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(width, depth)
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.45, 0.4, 0.3, 0.35)
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	plane.material = material
	mesh_instance.mesh = plane
	mesh_instance.position = Vector3(-120, 0.2, -120)
	_tile.add_child(mesh_instance)
	add_child(_tile)
	tile_loaded = true


func _unload_tile() -> void:
	if _tile != null:
		_tile.queue_free()
		_tile = null
	tile_unloaded = true
