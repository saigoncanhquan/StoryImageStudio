extends Node

var viewport := SubViewport.new()
var world := Node3D.new()
var stage: Node3D
var inventory := {}
var camera := Camera3D.new()
var materials := {}
var models := {}
var faceted := false
var anchors := {}

func project_anchor(socket: String, point: Vector3) -> void:
	var pixel := camera.unproject_position(point)
	anchors[socket] = [pixel.x, pixel.y]

func triplet(values: Array) -> Vector3:
	return Vector3(values[0], values[1], values[2])

func kneel_kaykit(rig: Skeleton3D) -> void:
	# Một gối chạm đất, chân bên kia đặt về trước. Góc tương đối với rest pose.
	var angles := {"upperleg.r": -9.0, "lowerleg.r": 78.0, "foot.r": 12.0,
		"upperleg.l": -84.0, "lowerleg.l": 74.0, "foot.l": 10.0,
		"hips": 0.0, "spine": 17.0, "chest": 4.0, "head": -10.0}
	for bone in angles:
		var index := rig.find_bone(bone)
		if index >= 0:
			var rest := rig.get_bone_rest(index)
			var bend := Quaternion(Vector3.RIGHT, deg_to_rad(angles[bone]))
			rig.set_bone_pose_rotation(index, rest.basis.get_rotation_quaternion() * bend)


func apply_rig(model: Node3D, data: Dictionary, pose: Dictionary) -> bool:
	var adapter: Dictionary = data.get("adapter", {})
	var actions: Dictionary = adapter.get("poses", {})
	var action: Dictionary = actions.get(pose.get("pose", ""), actions.get("look", {}))
	var clip: String = pose.get("animation", action.get("clip", ""))
	var frame: int = pose.get("animation_frame", 0 if pose.has("animation") else action.get("frame", 0))
	if clip != "":
		var applied := false
		for candidate in model.find_children("*", "AnimationPlayer", true, false):
			var player := candidate as AnimationPlayer
			if player.has_animation(clip):
				player.play(clip)
				player.pause()
				player.seek(float(pose.get("seek_seconds", frame / 30.0)), true)
				applied = true
				break
		if not applied:
			push_error("Thiếu clip %s: %s" % [clip, data.model])
			return false
	var weights: Dictionary = adapter.get("expressions", {}).get(pose.get("expression", ""), {})
	var missing := weights.keys()
	for candidate in model.find_children("*", "MeshInstance3D", true, false):
		var mesh := candidate as MeshInstance3D
		# KayKit ships optional accessories all visible on the same rig.
		if data.get("rig") == "kaykit-v1" and not mesh.name.begins_with(model_prefix(data)):
			mesh.visible = false
		for key in weights:
			var index := mesh.find_blend_shape_by_name(key)
			if index >= 0:
				mesh.set_blend_shape_value(index, weights[key])
				missing.erase(key)
	if not missing.is_empty():
		push_error("Thiếu blend shape: " + str(missing))
		return false
	var sockets := {}
	var bones: Dictionary = adapter.get("bones", {})
	for candidate in model.find_children("*", "Skeleton3D", true, false):
		var rig := candidate as Skeleton3D
		if pose.get("kneeling", false) and data.get("rig") == "kaykit-v1":
			kneel_kaykit(rig)
		for key in bones:
			var index := rig.find_bone(bones[key])
			if index >= 0:
				var transform_world := rig.global_transform * rig.get_bone_global_pose(index)
				sockets[key] = transform_world
				project_anchor(key, transform_world.origin)
	for key in bones:
		if not sockets.has(key):
			push_error("Thiếu xương: " + str(bones[key]))
			return false
	for config in adapter.get("attachments", []):
		if not sockets.has(config.socket):
			push_error("Thiếu điểm gắn: " + str(config.socket))
			return false
		var item := imported(config.model)
		if item == null:
			return false
		var mount := Node3D.new()
		stage.add_child(mount)
		mount.global_transform = sockets[config.socket].orthonormalized()
		mount.add_child(item)
		item.position += triplet(config.get("offset", [0,0,0]))
		item.rotation_degrees += triplet(config.get("rotation", [0,0,0]))
		item.scale *= float(config.get("scale", 1))
	return true

func model_prefix(data: Dictionary) -> String:
	return str(data.model).get_file().get_basename() + "_"

func imported(path: String) -> Node3D:
	if not models.has(path):
		var started := Time.get_ticks_usec()
		var document := GLTFDocument.new()
		var state := GLTFState.new()
		if document.append_from_file(path, state) != OK:
			return null
		var node := document.generate_scene(state)
		if not node is Node3D:
			return null
		models[path] = node
		var clips := {}
		var bones := []
		for player in node.find_children("*","AnimationPlayer",true,false):
			for clip in player.get_animation_list():
				clips[clip] = player.get_animation(clip).length
		for skeleton in node.find_children("*","Skeleton3D",true,false):
			for index in range(skeleton.get_bone_count()):
				bones.append(skeleton.get_bone_name(index))
		inventory[path] = {"clips":clips,"bones":bones,"load_ms":(Time.get_ticks_usec()-started)/1000.0}
	return models[path].duplicate()

func place_actor(data: Dictionary, position: Vector3, turn: float, pose: Dictionary, expressive: bool) -> bool:
	if not data.has("model"):
		actor(data, position, turn, pose if expressive else {})
		var node := stage.get_child(-1) as Node3D
		node.scale *= float(pose.get("scale", 1.0))
		node.rotation.z = deg_to_rad(float(pose.get("lean", 0.0)))
		for marker in node.find_children("*", "Marker3D", true, false):
			project_anchor(marker.name, marker.global_position)
		return true
	var model := imported(data.model)
	if model == null:
		return false
	stage.add_child(model)
	model.position = position
	model.rotation.y = turn + deg_to_rad(float(data.get("model_yaw", 0)))
	model.scale *= float(pose.get("scale", 1.0)) * float(data.get("model_scale", 1.0))
	if pose.has("preview_offset"):
		model.position += triplet(pose.preview_offset)
		model.rotate_x(deg_to_rad(float(pose.get("preview_tilt", 0))))
	return apply_rig(model, data, pose)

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
	mesh.radial_segments = 7 if faceted else 16
	mesh.rings = 3 if faceted else 8
	return shape(parent, mesh, pos, dimensions, tint)

func actor(data: Dictionary, pos: Vector3, turn: float, config: Dictionary) -> void:
	var root := Node3D.new()
	stage.add_child(root)
	root.position = pos
	root.rotation.y = turn
	var coat := Color(str(data.coat))
	var scarf := Color(str(data.scarf))
	var pose: String = config.get("pose", "look")
	var expression: String = config.get("expression", "neutral")
	var crouch := 0.23 if pose in ["kneel","take"] else 0.0
	var directed: bool = config.has("gaze")
	if directed:
		root.scale.x = float(data.get("build", 1))
		if pose == "sit":
			crouch = 0.34
		elif pose == "hide":
			crouch = 0.13
		if config.get("variant","base") != "base":
			var variant: Dictionary = data.variants[config.variant]
			coat = Color(variant.get("coat",data.coat))
			scarf = Color(variant.get("scarf",data.scarf))
	for side in [-1.0, 1.0]:
		var foot := ball(root, Vector3(side*0.20,0.19,0), Vector3(0.31,0.38,0.45), Color("#36363c"))
		if directed and pose in ["step","run","sit","kneel","take"]:
			foot.position.z = 0.33 if pose == "sit" else side*0.27
			foot.position.x *= 1.42
			if pose in ["kneel","take"] and side < 0:
				foot.rotation.x = 1.3
				foot.position.x *= 1.38
			if pose == "sit":
				foot.position.y = 0.04
				foot.position.x *= 1.14
			if pose in ["step","run"]:
				var stride := 0.46 if pose == "run" else 0.31
				foot.position = Vector3(side*stride,0.19,side*(0.25 if turn>=0 else -0.25))
				if (side<0)==(turn>=0) and pose == "run":
					foot.position.y += 0.24
					foot.rotation.x = 0.8
				var hip := Vector3(side*0.17,0.47,0)
				var shin := ball(root,hip.lerp(foot.position,0.5),Vector3(0.22,0.22,hip.distance_to(foot.position)+0.08),coat)
				shin.basis = Basis.looking_at(foot.position-hip)*Basis.from_scale(shin.scale)
		var reaches: bool = side > 0 and pose in ["point", "reach"]
		var arm := ball(root, Vector3(side*0.39,(1.02 if reaches else 0.78)-crouch,0.17 if reaches else 0.0),
			Vector3(0.22,0.52,0.27), coat)
		if reaches:
			arm.rotation_degrees = Vector3(-55,0,32)
		if directed:
			var toward: bool = (side > 0) == (turn >= 0)
			arm.rotation = Vector3.ZERO
			arm.position = Vector3(side*0.39,0.77-crouch,0.10)
			if pose in ["cheer","hide","hug","carry","surprise","fear"] or (toward and pose in ["point","reach","listen","talk","take"]):
				arm.position = Vector3(side*0.45,1.06-crouch,0.32)
				arm.rotation.z = side*1.35
				if pose == "point":
					arm.position.x *= 1.27
					arm.scale.y = 0.72
				elif pose == "cheer":
					arm.position = Vector3(side*0.53,1.23,0.18)
					arm.rotation.z = -side*0.55
				elif pose in ["hide","listen"]:
					arm.position = Vector3(side*0.36,1.32-crouch,0.38)
					arm.rotation.z = 0.0
				elif pose == "carry":
					arm.position = Vector3(side*0.25,0.89,0.36)
				elif pose == "fear":
					arm.position = Vector3(side*0.27,1.21,0.48)
					arm.rotation.z = side*0.53
				elif pose == "surprise":
					arm.position = Vector3(side*0.48,1.10,0.23)
					arm.rotation.z = -side*0.89
				elif pose == "talk":
					arm.rotation.z = -side*1.12
				elif pose == "take":
					arm.position = Vector3(side*0.41,0.52,0.34)
					arm.rotation.z = side*0.52
				elif pose == "hug":
					arm.position = Vector3(side*(0.53 if toward else 0.22),0.98,0.39)
					arm.rotation.z = side*1.67
			elif pose in ["step","run"]:
				arm.rotation.x = -side*0.6
				arm.position.z = side*0.11
				if pose == "run":
					arm.rotation.z = side*1.34
					arm.position = Vector3(side*0.48,0.87 if toward else 1.06,side*0.17)
			if toward:
				var grip := Marker3D.new()
				grip.name = "hand"
				root.add_child(grip)
				var upper := pose in ["cheer","listen","talk","hide","fear","surprise"]
				grip.position = arm.position + arm.basis.y * (0.41 if upper else -0.41)
				if pose == "carry":
					grip.position = Vector3(0,0.87,0.54)
				ball(root,grip.position,Vector3(0.22,0.21,0.21),coat)
		var ear_pos := Vector3(side*0.31,1.88-crouch,0)
		if data.species == "fox":
			var ear := CylinderMesh.new()
			ear.top_radius = 0
			shape(root,ear,ear_pos,Vector3(0.35,0.23,0.33),coat)
		else:
			var length := 0.8 if data.species == "rabbit" else 0.34
			ball(root,ear_pos,Vector3(0.31,length,0.24),coat)
	ball(root,Vector3(0,0.74-crouch,0),Vector3(0.8,1.12,0.61),coat)
	ball(root,Vector3(0,1.54-crouch,0),Vector3(1,0.85,0.81),coat)
	ball(root,Vector3(0,1.42-crouch,0.35),Vector3(0.54,0.31,0.26),Color("#ffddb5"))
	var eye := 0.125 if expression == "surprised" or (directed and expression == "afraid") else 0.095
	if directed:
		var crown := Marker3D.new()
		crown.name = "head"
		root.add_child(crown)
		crown.position = Vector3(0,1.91-crouch,0.14)
		ball(root,Vector3(0,0.73-crouch,0.19),Vector3(0.48,0.69,0.30),Color("#f7d6a0"))
		var knot := ball(root,Vector3(0.24,1.11-crouch,0.33),Vector3(0.24,0.18,0.15),scarf)
		knot.rotation.z = 0.5
		var end := ball(root,Vector3(0.29,0.94-crouch,0.31),Vector3(0.17,0.43,0.10),scarf)
		end.rotation.z = 0.45
	for side in [-1.0,1.0]:
		ball(root,Vector3(side*0.22,1.60-crouch,0.34),Vector3(0.075,eye,0.08),Color("#302f38"))
		if expression in ["worried","afraid","sad","determined"]:
			var brow := ball(root,Vector3(side*0.22,1.69-crouch,0.35),Vector3(0.12,0.025,0.055),Color("#302f38"))
			brow.rotation_degrees.z = side*(21 if expression=="determined" else -21)
		if directed:
			ball(root,Vector3(side*0.22-0.012,1.63-crouch,0.38),Vector3(0.025,0.025,0.025),Color.WHITE)
			if expression == "happy" and pose != "talk":
				ball(root,Vector3(side*0.28,1.48-crouch,0.345),Vector3(0.12,0.06,0.04),Color("#ef8f7f"))
				var smile := ball(root,Vector3(side*0.05,1.365-crouch,0.475),Vector3(0.12,0.032,0.03),Color("#442331"))
				smile.rotation.z = side*0.42
			if expression in ["sad","worried"] and pose != "talk":
				var lip := ball(root,Vector3(side*0.045,1.38-crouch,0.476),Vector3(0.11,0.027,0.03),Color("#442331"))
				lip.rotation.z = -side*0.42
			if data.species=="rabbit":
				ball(root,Vector3(side*0.31,1.94-crouch,0.09),Vector3(0.17,0.57,0.08),Color("#f0a994"))
			elif data.species=="bear":
				ball(root,Vector3(side*0.32,1.89-crouch,0.09),Vector3(0.19,0.21,0.09),Color("#ca836d"))
	ball(root,Vector3(0,1.47-crouch,0.49),Vector3(0.12,0.09,0.08),Color("#302f38"))
	ball(root,Vector3(0,1.17-crouch,0),Vector3(0.76,0.22,0.67),scarf)
	if directed and pose == "talk":
		ball(root,Vector3(0,1.37-crouch,0.48),Vector3(0.18,0.095,0.04),Color("#512533"))
		ball(root,Vector3(0,1.35-crouch,0.492),Vector3(0.09,0.045,0.03),Color("#ee8184"))
	elif expression in ["surprised","afraid"]:
		ball(root,Vector3(0,1.38-crouch,0.474),Vector3(0.08,0.09,0.03),Color("#302f38"))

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
	viewport.msaa_3d = {2: Viewport.MSAA_2X, 4: Viewport.MSAA_4X}.get(int(job.get("msaa", 0)), Viewport.MSAA_DISABLED)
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
	while true:
		await draw_job(job,aspect,light)
		if not job.has("session"):
			break
		var request := str(job.session).path_join("next.json")
		while not FileAccess.file_exists(request):
			await get_tree().create_timer(0.025).timeout
		job = JSON.parse_string(FileAccess.get_file_as_string(request))
		DirAccess.remove_absolute(request)
		if job.has("stop"):
			break
	for model in models.values():
		model.free()
	get_tree().quit()

func draw_job(job: Dictionary, aspect: float, light: DirectionalLight3D) -> void:
	var env := camera.environment
	var draw_usec := 0
	var png_usec := 0
	var expressive: bool = job.get("match_light", false)
	for i in range(job.frames.size()):
		anchors.clear()
		var tick := Time.get_ticks_usec()
		var shot: Dictionary = job.frames[i]
		stage = Node3D.new()
		world.add_child(stage)
		var night: bool = shot.get("lighting", shot.setting) == "night"
		var placements: Dictionary = shot.get("placement", {})
		var preset: String = shot.get("camera", "wide")
		var directed: bool = shot.has("direction")
		faceted = directed and shot.direction.style == "low-poly"
		camera.position = Vector3(2.8 if preset == "over_shoulder" else 0.0, 7.5 if preset == "overhead" else 2.1, 7)
		camera.look_at(Vector3(0,1.15,0))
		var framing: float = {"wide": 3.6, "medium": 3.1, "close_up": 2.5, "overhead": 4.0, "over_shoulder": 3.0}.get(preset, 3.6)
		camera.size = maxf(framing,5.0/aspect)
		if directed:
			var elevation: float = {"high_angle":5.1,"low_angle":-0.6}.get(preset,2.0)
			camera.position = Vector3(0,elevation,7)
			camera.look_at(Vector3(0,1.12,0))
			camera.size = maxf(3.3,2.7/aspect) if viewport.transparent_bg else maxf(2.9/float(shot.direction.height)*0.76,shot.actors.size()*1.65/aspect)
			if viewport.transparent_bg:
				var lead: Dictionary = job.cast[shot.actors[0]]
				# Giữ đuôi dài và phụ kiện đầu trong lớp RGBA trước khi cắt alpha.
				if lead.get("rig") == "quaternius-v1" or lead.get("adapter", {}).has("attachments"):
					camera.size = maxf(3.9, 4.2 / aspect)
			# Gán đủ ba góc để tránh sai số phân rã Euler tích lũy theo thứ tự lô.
			var light_yaw := 32 if job.environments[shot.setting].get("light","left")=="right" else -32
			light.rotation_degrees = Vector3(-52, light_yaw, 0)
		var orbit: Dictionary = shot.get("visual", {}).get("orbit", {})
		if not orbit.is_empty():
			var center := Vector3(0,1.12,0)
			var offset := Vector3(0,0,7).rotated(Vector3.RIGHT,-deg_to_rad(float(orbit.pitch)))
			camera.position = center + offset.rotated(Vector3.UP,deg_to_rad(float(orbit.yaw)))
			camera.look_at(center)
		light.light_energy = 0.42 if night else 1.0
		if expressive:
			env.ambient_light_color = Color("#c4d3f7") if night else Color("#fff1de")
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
			elif directed:
				x = (float(config.x)-0.5)*camera.size*aspect
			var profile: Dictionary = job.cast[shot.actors[j]]
			if directed and config.variant != "base":
				profile = profile.merged(profile.variants[config.variant],true)
			if not place_actor(profile, Vector3(x,0,-depth), yaw, config, expressive):
				push_error("GLTF/animation: " + str(shot.actors[j]))
				get_tree().quit(4)
				return
			if j == 0 and shot.prop != "tower" and shot.prop != "" and not viewport.transparent_bg:
				if shot.prop == "lantern":
					ball(stage,Vector3(x+0.4,0.76,0.32),Vector3(0.28,0.32,0.24),Color("#ffdc82"))
				else:
					shape(stage,BoxMesh.new(),Vector3(x+0.33,0.78,0.32),Vector3(0.44,0.27,0.04),Color("#ffe4ad"))
		if shot.prop == "tower" and not viewport.transparent_bg:
			shape(stage,CylinderMesh.new(),Vector3(1.8,1.1,-2),Vector3(0.52,1.1,0.52),Color("#edd3b5"))
			ball(stage,Vector3(1.8,2.32,-2),Vector3(0.47,0.42,0.47),Color("#ffe196"))
		viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
		if viewport.transparent_bg and not anchors.is_empty():
			var anchor_file := FileAccess.open(str(job.output).path_join("%03d.anchors.json" % (i+1)), FileAccess.WRITE)
			if anchor_file == null:
				get_tree().quit(3)
				return
			anchor_file.store_string(JSON.stringify(anchors))
			anchor_file.close()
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
	var metrics := FileAccess.open(str(job.output).path_join("worker.json"), FileAccess.WRITE)
	var glb_load_ms := 0.0
	for entry in inventory.values():
		glb_load_ms += float(entry.load_ms)
	metrics.store_string(JSON.stringify({"draw_seconds": draw_usec/1000000.0, "png_seconds": png_usec/1000000.0,
		"glb_load_ms": glb_load_ms,
		"renderer": RenderingServer.get_current_rendering_method(), "adapter": RenderingServer.get_video_adapter_name()}))
	metrics.close()
	if job.has("session"):
		var info := FileAccess.open(str(job.output).path_join("inventory.json"),FileAccess.WRITE)
		info.store_string(JSON.stringify(inventory))
		info.close()
		var done := FileAccess.open(str(job.output).path_join("done"),FileAccess.WRITE)
		done.close()
