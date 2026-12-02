# hit_feel_multi_hit.gd: production-hardened Godot 4 HitFeel manager.
# Extends the baseline hit_feel.gd with:
#   1. Per-fighter freeze counters (overlapping hits never end a second freeze early)
#   2. Additive camera shake offsets (preserves any existing camera.offset look-ahead)
#   3. Optional per-call stop_override for light/multi-hit vs. heavy attacks
#   4. Safe unfreeze even if one of the two fighters was freed mid-freeze
extends Node2D

@export var stop_ticks := 5
@export var stop_ticks_kill := 9
@export var flash_ticks := 2
@export var knock_px := 12.0
@export var knock_ticks := 8
@export var shake_px := 3.0
@export var shake_ticks := 10
@export var drops := 10
@export var drops_kill := 28
@export var drop_color := Color("7bd66a")
@export var spark_ticks := 4
@export var trail_ticks := 6
@export var trail_degrees := 100.0
@export var number_ticks := 46
@export var kill_slow := 0.3
@export var kill_slow_ticks := 12

const FLASH := preload("res://hit_flash.gdshader")
const SPARK_RAYS := [5, 9, 7, 3]
const WARM := Color(1.0, 0.93, 0.67)

var _hits: Array = []
var _freeze_counts: Dictionary = {}    # instance_id -> active freeze count
var _shake_age := -1
var _last_shake_delta := Vector2.ZERO

func _ready() -> void:
	process_physics_priority = -100
	z_index = 100

func hit(attacker: Node2D, target: Node2D, sprite: CanvasItem, at: Vector2, direction: Vector2, damage: int,
		kill := false, stop_override := -1) -> void:
	var stop_len: int = stop_override if stop_override >= 0 else (stop_ticks_kill if kill else stop_ticks)
	var h := {
		"age": 0,
		"stop": stop_len,
		"attacker": attacker,
		"target": target,
		"sprite": sprite,
		"at": at,
		"dir": direction.normalized(),
		"kill": kill,
		"label": null,
	}
	_hits.append(h)

	if h.stop > 0:
		_freeze_node(attacker)
		_freeze_node(target)

	if flash_ticks > 0 and is_instance_valid(sprite):
		if not sprite.material is ShaderMaterial:
			sprite.material = ShaderMaterial.new()
			sprite.material.shader = FLASH
		sprite.material.set_shader_parameter("flash", 1.0)

	if shake_px > 0.0 and shake_ticks > 0:
		_shake_age = 0
		_shake()

	if number_ticks > 0:
		var label := Label.new()
		label.text = str(damage)
		label.modulate = Color(1.0, 0.93, 0.47) if kill else Color.WHITE
		add_child(label)
		h.label = label
		_place_number(h)

	queue_redraw()

func _freeze_node(node: Node2D) -> void:
	if not is_instance_valid(node):
		return
	var id := node.get_instance_id()
	var count: int = _freeze_counts.get(id, 0)
	_freeze_counts[id] = count + 1
	if count == 0:
		node.process_mode = Node.PROCESS_MODE_DISABLED

func _unfreeze_node(node: Node2D) -> void:
	if not is_instance_valid(node):
		return
	var id := node.get_instance_id()
	if not _freeze_counts.has(id):
		return
	var next_count: int = _freeze_counts[id] - 1
	if next_count <= 0:
		_freeze_counts.erase(id)
		node.process_mode = Node.PROCESS_MODE_INHERIT
	else:
		_freeze_counts[id] = next_count

func _physics_process(_delta: float) -> void:
	for h in _hits:
		h.age += 1
		var target_live: bool = is_instance_valid(h.target)
		var attacker_live: bool = is_instance_valid(h.attacker)

		if h.age == flash_ticks and is_instance_valid(h.sprite):
			h.sprite.material.set_shader_parameter("flash", 0.0)

		if h.age == h.stop + 1:
			if h.stop > 0:
				_unfreeze_node(h.attacker)
				_unfreeze_node(h.target)
			if target_live or attacker_live:
				_burst(h)
			if h.kill and kill_slow < 1.0 and kill_slow_ticks > 0:
				Engine.time_scale = kill_slow

		var k: int = h.age - h.stop
		if k >= 1 and k <= knock_ticks and knock_px > 0.0 and target_live:
			var step: Vector2 = h.dir * knock_px * (_ease_out(float(k) / knock_ticks) - _ease_out(float(k - 1) / knock_ticks))
			if h.target is PhysicsBody2D:
				h.target.move_and_collide(step)
			else:
				h.target.global_position += step

		if h.kill and kill_slow_ticks > 0 and h.age == h.stop + 1 + kill_slow_ticks:
			Engine.time_scale = 1.0

		if h.label:
			if h.age >= number_ticks:
				h.label.queue_free()
				h.label = null
			else:
				_place_number(h)

	var tail := maxi(maxi(knock_ticks, trail_ticks), maxi(number_ticks, kill_slow_ticks))
	_hits = _hits.filter(func(h): return h.age < h.stop + 1 + tail)

	if _shake_age >= 0:
		_shake_age += 1
		_shake()

	queue_redraw()

func _ease_out(t: float) -> float:
	return 1.0 - pow(1.0 - t, 3.0)

func _shake() -> void:
	var camera := get_viewport().get_camera_2d()
	if camera == null:
		return
	camera.offset -= _last_shake_delta
	if _shake_age >= shake_ticks:
		_last_shake_delta = Vector2.ZERO
		_shake_age = -1
		return
	var amp := shake_px * pow(1.0 - float(_shake_age) / shake_ticks, 2.0)
	_last_shake_delta = Vector2(
		roundf(amp) * (1.0 if _shake_age % 2 == 0 else -1.0),
		roundf(amp * randf_range(-0.6, 0.6))
	)
	camera.offset += _last_shake_delta

func _burst(h: Dictionary) -> void:
	var count: int = drops_kill if h.kill else drops
	if count <= 0:
		return
	var p := CPUParticles2D.new()
	p.amount = count
	p.one_shot = true
	p.explosiveness = 1.0
	p.lifetime = 0.26
	p.direction = Vector2(-h.dir.x, -h.dir.y - 0.27).normalized()
	p.spread = 180.0 if h.kill else 70.0
	p.initial_velocity_min = 90.0
	p.initial_velocity_max = 200.0
	p.damping_min = 600.0
	p.damping_max = 700.0
	p.gravity = Vector2(0, 150)
	p.scale_amount_min = 2.0
	p.scale_amount_max = 3.0
	p.color = drop_color
	p.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	p.position = to_local(h.at)
	p.finished.connect(p.queue_free)
	add_child(p)
	p.emitting = true

func _place_number(h: Dictionary) -> void:
	var k: int = h.age
	var hop := minf(k / 10.0, 1.0)
	var rise := 8.0 * (1.0 - pow(1.0 - hop, 2.0)) + (2.0 * sin(PI * hop) if hop < 1.0 else 0.0) + k * 0.08
	var label: Label = h.label
	label.position = to_local(h.at) + Vector2(-label.size.x / 2.0, -24.0 - roundf(rise))
	label.visible = k < number_ticks - 6 or k % 2 == 0

func _draw() -> void:
	for h in _hits:
		var at := to_local(h.at)
		if spark_ticks > 0 and h.age < spark_ticks:
			var n: int = SPARK_RAYS[mini(h.age * SPARK_RAYS.size() / spark_ticks, SPARK_RAYS.size() - 1)]
			for d in [Vector2.RIGHT, Vector2.LEFT, Vector2.UP, Vector2.DOWN]:
				draw_line(at, at + d * n, WARM, 1.0)
			for d in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
				draw_line(at, at + d * (n * 0.5), Color.WHITE, 1.0)
			draw_rect(Rect2(at - Vector2(1, 1), Vector2(3, 3)), Color.WHITE)
		var fade: float = float(maxi(h.age - h.stop, 0)) / maxi(trail_ticks, 1)
		if trail_ticks > 0 and fade < 1.0 and is_instance_valid(h.attacker):
			var center := to_local(h.attacker.global_position)
			var end := (at - center).angle()
			var start := end - deg_to_rad(trail_degrees) * (1.0 if h.dir.x >= 0.0 else -1.0)
			draw_arc(center, center.distance_to(at), lerpf(start, end, fade), end, 16, Color.WHITE, 2.0)
