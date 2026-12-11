extends Node

var viewport := SubViewport.new()
var world := Node3D.new()
var stage: Node3D
var camera := Camera3D.new()
var materials := {}
var models := {}

func imported(path: String) -> Node3D:
	if not models.has(path):
		var document := GLTFDocument.new()
		var state := GLTFState.new()
		if document.append_from_file(path, state) != OK:
			return null
		var node := document.generate_scene(state)
		if not node is Node3D:
			return null
		models[path] = node
	return models[path].duplicate()

func place_actor(data: Dictionary, position: Vector3, turn: float, pose: Dictionary) -> bool:
	if not data.has("model"):
		actor(data, position, turn)
		var node := stage.get_child(-1) as Node3D
		node.scale *= float(pose.get("scale", 1.0))
		node.rotation.z = deg_to_rad(float(pose.get("lean", 0.0)))
		return true
	var model := imported(data.model)
	if model == null:
		return false
	stage.add_child(model)
	model.position = position
	model.rotation.y = turn + deg_to_rad(float(data.get("model_yaw", 0)))
	model.scale *= float(pose.get("scale", 1.0)) * float(data.get("model_scale", 1.0))
	if pose.has("animation"):
		var players := model.find_children("*", "AnimationPlayer", true, false)
		for candidate in players:
			var player := candidate as AnimationPlayer
			if player.has_animation(pose.animation):
				player.play(pose.animation)
				player.pause()
				player.seek(float(pose.get("animation_frame", 0)) / 30.0, true)
				return true
		return false
	return true

func shape(parent: Node3D, mesh: PrimitiveMesh, pos: Vector3, dimensions: Vector3, tint: Color) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	part.mesh = mesh
	if not materials.has(tint):
		var material := StandardMaterial3D.new()
		material.albedo_color = tint
		materials[tint] = material
	part.material_override = materials[tint]
	part.position = pos
	part.scale = dimensions
	parent.add_child(part)
	return part

func ball(parent: Node3D, pos: Vector3, dimensions: Vector3, tint: Color) -> MeshInstance3D:
	var mesh := SphereMesh.new()
	mesh.radial_segments = 16
	mesh.rings = 8
	return shape(parent, mesh, pos, dimensions, tint)

func actor(data: Dictionary, pos: Vector3, turn: float) -> void:
	var root := Node3D.new()
	stage.add_child(root)
	root.position = pos
	root.rotation.y = turn
	var coat := Color(str(data.coat))
	var scarf := Color(str(data.scarf))
	for side in [-1.0, 1.0]:
		ball(root, Vector3(side*0.20,0.19,0), Vector3(0.31,0.38,0.45), Color("#36363c"))
		ball(root, Vector3(side*0.39,0.78,0), Vector3(0.22,0.52,0.27), coat)
		var ear_pos := Vector3(side*0.31,1.88,0)
		if data.species == "fox":
			var ear := CylinderMesh.new()
			ear.top_radius = 0
			shape(root,ear,ear_pos,Vector3(0.35,0.23,0.33),coat)
		else:
			var length := 0.8 if data.species == "rabbit" else 0.34
			ball(root,ear_pos,Vector3(0.31,length,0.24),coat)
	ball(root,Vector3(0,0.74,0),Vector3(0.8,1.12,0.61),coat)
	ball(root,Vector3(0,1.54,0),Vector3(1,0.85,0.81),coat)
	ball(root,Vector3(0,1.42,0.35),Vector3(0.54,0.31,0.26),Color("#ffddb5"))
	for side in [-1.0,1.0]:
		ball(root,Vector3(side*0.22,1.60,0.34),Vector3(0.075,0.095,0.08),Color("#302f38"))
	ball(root,Vector3(0,1.47,0.49),Vector3(0.12,0.09,0.08),Color("#302f38"))
	ball(root,Vector3(0,1.17,0),Vector3(0.76,0.22,0.67),scarf)

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		get_tree().quit(2)
		return
	var job = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	if typeof(job) != TYPE_DICTIONARY:
		get_tree().quit(2)
		return
	viewport.size = Vector2i(int(job.size_px[0]),int(job.size_px[1]))
	viewport.own_world_3d = true
	viewport.transparent_bg = job.get("transparent", false)
	add_child(viewport)
	viewport.add_child(world)
	world.add_child(camera)
	camera.position = Vector3(0,2.1,7)
	camera.look_at(Vector3(0,1.15,0))
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	var aspect := float(viewport.size.x)/viewport.size.y
	camera.size = maxf(3.6,5.0/aspect)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color.WHITE
	env.ambient_light_energy = 0.6
	camera.environment = env
	var light := DirectionalLight3D.new()
	world.add_child(light)
	light.rotation_degrees = Vector3(-52,-28,0)
	light.shadow_enabled = not viewport.transparent_bg
	var draw_usec := 0
	var png_usec := 0
	for i in range(job.frames.size()):
		var tick := Time.get_ticks_usec()
		var shot: Dictionary = job.frames[i]
		stage = Node3D.new()
		world.add_child(stage)
		var night: bool = shot.get("lighting", shot.setting) == "night"
		var placements: Dictionary = shot.get("placement", {})
		var preset: String = shot.get("camera", "wide")
		camera.position = Vector3(2.8 if preset == "over_shoulder" else 0.0, 7.5 if preset == "overhead" else 2.1, 7)
		camera.look_at(Vector3(0,1.15,0))
		var framing: float = {"wide": 3.6, "medium": 3.1, "close_up": 2.5, "overhead": 4.0, "over_shoulder": 3.0}.get(preset, 3.6)
		camera.size = maxf(framing,5.0/aspect)
		light.light_energy = 0.42 if night else 1.0
		env.background_color = Color("#384364") if night else (Color("#ffdbad") if shot.setting == "dawn" else Color("#bcdde3"))
		shape(stage,BoxMesh.new(),Vector3(0,-0.15,0),Vector3(40,0.3,16),Color("#477475"))
		for hill in range(7):
			ball(stage,Vector3(hill*2-6,0,-4),Vector3(4,2+sin(hill),3),Color("#668d88"))
		if viewport.transparent_bg:
			for item in stage.get_children():
				item.free()
		for j in range(shot.actors.size()):
			if viewport.transparent_bg and j > 0:
				break
			var x: float = (j-(shot.actors.size()-1)*0.5)*1.45+0.10*sin(i*0.59+j)
			var config: Dictionary = placements.get(shot.actors[j], {})
			var yaw: float = deg_to_rad(float(config.yaw)) if config.has("yaw") else 0.25*cos(j+i*0.15)
			var depth: float = float(config.get("depth", 0.09*cos(i*0.4+j)))
			if viewport.transparent_bg:
				x = 0
				depth = 0
			if not place_actor(job.cast[shot.actors[j]], Vector3(x,0,-depth), yaw, config):
				push_error("GLTF/animation: " + str(shot.actors[j]))
				get_tree().quit(4)
				return
			if j == 0 and shot.prop != "tower" and not viewport.transparent_bg:
				if shot.prop == "lantern":
					ball(stage,Vector3(x+0.4,0.76,0.32),Vector3(0.28,0.32,0.24),Color("#ffdc82"))
				else:
					shape(stage,BoxMesh.new(),Vector3(x+0.33,0.78,0.32),Vector3(0.44,0.27,0.04),Color("#ffe4ad"))
		if shot.prop == "tower" and not viewport.transparent_bg:
			shape(stage,CylinderMesh.new(),Vector3(1.8,1.1,-2),Vector3(0.52,1.1,0.52),Color("#edd3b5"))
			ball(stage,Vector3(1.8,2.32,-2),Vector3(0.47,0.42,0.47),Color("#ffe196"))
		viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		var frame := viewport.get_texture().get_image()
		draw_usec += Time.get_ticks_usec()-tick
		tick = Time.get_ticks_usec()
		if frame == null or frame.save_png(str(job.output).path_join("%03d.png" % (i+1))) != OK:
			get_tree().quit(3)
			return
		png_usec += Time.get_ticks_usec()-tick
		world.remove_child(stage)
		stage.free()
	for model in models.values():
		model.free()
	var metrics := FileAccess.open(str(job.output).path_join("worker.json"), FileAccess.WRITE)
	metrics.store_string(JSON.stringify({"draw_seconds": draw_usec/1000000.0, "png_seconds": png_usec/1000000.0,
		"renderer": RenderingServer.get_current_rendering_method()}))
	metrics.close()
	get_tree().quit()
