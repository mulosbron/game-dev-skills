class_name HitFeel
extends Node2D

const FLASH_SHADER = preload("hit_flash.gdshader")

@export_group("Timing in physics ticks")
@export var stop_ticks := 5
@export var stop_ticks_kill := 9
@export var flash_ticks := 2
@export var knock_ticks := 8
@export var shake_ticks := 10
@export var spark_ticks := 4
@export var trail_ticks := 6
@export var number_ticks := 46
@export var kill_slow_ticks := 12

@export_group("Visuals and distance")
@export var knock_px := 12.0
@export var shake_px := 3.0
@export var drops := 10
@export var drops_kill := 28
@export var drop_color := Color(0.87, 0.24, 0.18)
@export var drop_speed_min := 90.0
@export var drop_speed_max := 200.0
@export var drop_gravity := 150.0
@export var drop_lifetime := 0.26
@export var spark_scale := 1.0
@export var trail_degrees := 100.0
@export var kill_slow := 0.3
@export var camera: Camera2D

class Reaction:
	var age := 0
	var stop := 0
	var target: Node2D
	var origin := Vector2.ZERO
	var contact := Vector2.ZERO
	var direction := Vector2.ZERO
	var damage := 0
	var killing_blow := false
	var push_step := 0

var _clock := 0
var _reactions: Array[Reaction] = []
var _frozen := {}
var _flashing := {}
var _shake_camera: Camera2D
var _shake := Vector2.ZERO
var _previous_time_scale := -1.0


func _ready() -> void:
	process_physics_priority = -100
	z_index = 100


func hit(attacker: Node2D, target: Node2D, sprite: CanvasItem, contact_point: Vector2,
		direction: Vector2, damage: int, is_kill := false) -> void:
	var reaction := Reaction.new()
	reaction.target = target
	reaction.contact = contact_point
	reaction.origin = attacker.global_position if is_instance_valid(attacker) else contact_point
	reaction.direction = direction.normalized()
	reaction.damage = damage
	reaction.killing_blow = is_kill
	reaction.stop = maxi(0, stop_ticks_kill if is_kill else stop_ticks)
	_reactions.append(reaction)
	_freeze(attacker, reaction.stop)
	_freeze(target, reaction.stop)
	_flash(sprite)
	_update_shake()
	queue_redraw()


func _freeze(fighter: Node2D, ticks: int) -> void:
	if ticks == 0 or not is_instance_valid(fighter):
		return
	var key := fighter.get_instance_id()
	var release := _clock + ticks + 1
	if _frozen.has(key):
		_frozen[key].release = maxi(_frozen[key].release, release)
		return
	_frozen[key] = {"node": fighter, "mode": fighter.process_mode, "release": release}
	fighter.process_mode = Node.PROCESS_MODE_DISABLED


func _flash(sprite: CanvasItem) -> void:
	if flash_ticks <= 0 or not is_instance_valid(sprite):
		return
	var key := sprite.get_instance_id()
	if _flashing.has(key):
		_flashing[key].release = _clock + flash_ticks
		return
	var original := sprite.material
	var display := ShaderMaterial.new()
	display.shader = FLASH_SHADER
	display.set_shader_parameter("flash", 1.0)
	sprite.material = display
	_flashing[key] = {
		"sprite": sprite, "original": original, "display": display, "release": _clock + flash_ticks
	}


func _release_due(force := false) -> void:
	for key in _frozen.keys():
		var state: Dictionary = _frozen[key]
		if not is_instance_valid(state.node):
			_frozen.erase(key)
		elif force or _clock >= state.release:
			state.node.process_mode = state.mode
			_frozen.erase(key)
	for key in _flashing.keys():
		var state: Dictionary = _flashing[key]
		if not is_instance_valid(state.sprite):
			_flashing.erase(key)
		elif force or _clock >= state.release:
			if state.sprite.material == state.display:
				if state.original:
					state.sprite.material = state.original
				else:
					state.display.set_shader_parameter("flash", 0.0)
			_flashing.erase(key)


func _physics_process(_delta: float) -> void:
	_clock += 1
	_release_due()
	var slow_active := false
	for index in range(_reactions.size() - 1, -1, -1):
		var reaction := _reactions[index]
		reaction.age += 1
		var after_stop := reaction.age - reaction.stop
		if after_stop == 1:
			_spawn_drops(reaction)
		var pushing := (knock_ticks > reaction.push_step and knock_px > 0.0
				and is_instance_valid(reaction.target))
		if pushing and after_stop > 0 and not _frozen.has(reaction.target.get_instance_id()):
			_push(reaction)
		var slow := reaction.killing_blow and kill_slow_ticks > 0 and kill_slow > 0.0
		slow_active = slow_active or (slow and after_stop > 0 and after_stop <= kill_slow_ticks)
		var visual_end := maxi(maxi(number_ticks, shake_ticks), maxi(spark_ticks, reaction.stop + trail_ticks))
		var last_tick := maxi(visual_end, reaction.stop + (kill_slow_ticks if slow else 0) + 1)
		if reaction.age >= last_tick and not pushing:
			_reactions.remove_at(index)
	_set_slow_motion(slow_active)
	_update_shake()
	queue_redraw()


func _push(reaction: Reaction) -> void:
	var previous := 1.0 - float(reaction.push_step) / knock_ticks
	reaction.push_step += 1
	var remaining := 1.0 - float(reaction.push_step) / knock_ticks
	var motion := reaction.direction * knock_px * (previous * previous * previous - remaining * remaining * remaining)
	if reaction.target is PhysicsBody2D:
		reaction.target.move_and_collide(motion)
	else:
		reaction.target.global_position += motion


func _update_shake() -> void:
	_clear_shake()
	_shake_camera = camera if is_instance_valid(camera) else get_viewport().get_camera_2d()
	if _shake_camera == null or shake_ticks <= 0:
		return
	for reaction in _reactions:
		if reaction.age >= shake_ticks:
			continue
		var fade := 1.0 - float(reaction.age) / shake_ticks
		var magnitude := shake_px * fade * fade
		var side := 1.0 if reaction.age % 2 == 0 else -1.0
		_shake += Vector2(side * roundf(magnitude), roundf(magnitude * randf_range(-0.6, 0.6)))
	_shake_camera.offset += _shake


func _clear_shake() -> void:
	if is_instance_valid(_shake_camera):
		_shake_camera.offset -= _shake
	_shake = Vector2.ZERO


func _set_slow_motion(active: bool) -> void:
	if active and _previous_time_scale < 0.0:
		_previous_time_scale = Engine.time_scale
		Engine.time_scale = kill_slow
	elif not active and _previous_time_scale >= 0.0:
		Engine.time_scale = _previous_time_scale
		_previous_time_scale = -1.0


func _spawn_drops(reaction: Reaction) -> void:
	var amount := drops_kill if reaction.killing_blow else drops
	if amount <= 0 or drop_lifetime <= 0.0:
		return
	var particles := CPUParticles2D.new()
	particles.emitting = false
	particles.one_shot = true
	particles.amount = amount
	particles.lifetime = drop_lifetime
	particles.explosiveness = 1.0
	particles.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	particles.direction = (-reaction.direction + Vector2(0.0, -0.27)).normalized()
	particles.spread = 180.0 if reaction.killing_blow else 70.0
	particles.gravity = Vector2(0.0, drop_gravity)
	particles.initial_velocity_min = drop_speed_min
	particles.initial_velocity_max = drop_speed_max
	particles.damping_min = 600.0
	particles.damping_max = 700.0
	particles.scale_amount_min = 2.0
	particles.scale_amount_max = 3.0
	particles.color = drop_color
	add_child(particles)
	particles.global_position = reaction.contact
	particles.finished.connect(particles.queue_free)
	particles.emitting = true


func _draw() -> void:
	for reaction in _reactions:
		var contact := to_local(reaction.contact)
		if reaction.age < spark_ticks:
			_draw_spark(contact, reaction.age)
		if trail_ticks > 0 and reaction.age < reaction.stop + trail_ticks:
			var radial := contact - to_local(reaction.origin)
			var end := radial.angle()
			var decay := maxf(0.0, float(reaction.age - reaction.stop) / trail_ticks)
			draw_arc(contact - radial, radial.length(), end - deg_to_rad(trail_degrees) * (1.0 - decay),
					end, 16, Color(1.0, 1.0, 1.0, 1.0 - decay), 1.0)
		var blink_from := maxi(0, number_ticks - 6)
		if reaction.age < number_ticks and (reaction.age < blink_from or reaction.age % 2 == 0):
			var age := float(reaction.age)
			var climb := minf(age / 10.0, 1.0)
			var rise := 8.0 * climb * (2.0 - climb) + 2.0 * sin(PI * climb) + age * 0.08
			var color := Color.YELLOW if reaction.killing_blow else Color.WHITE
			draw_string(ThemeDB.fallback_font, (contact - Vector2(0.0, rise)).round(),
					str(reaction.damage), HORIZONTAL_ALIGNMENT_LEFT, -1, 12, color)


func _draw_spark(contact: Vector2, age: int) -> void:
	var lengths := [5.0, 9.0, 7.0, 3.0]
	var scale_now := spark_scale * (1.0 - float(age) / spark_ticks)
	for index in range(4):
		var cardinal := Vector2.RIGHT.rotated(index * PI / 2.0)
		var length: float = lengths[index] * scale_now
		draw_line(contact, contact + cardinal * length, Color.WHITE)
		draw_line(contact, contact + cardinal.rotated(PI / 4.0) * (length * 0.5), Color.WHITE)
	draw_rect(Rect2(contact - Vector2.ONE, Vector2(3.0, 3.0)), Color.WHITE)


func _exit_tree() -> void:
	_release_due(true)
	_clear_shake()
	_set_slow_motion(false)
	_reactions.clear()
