# hit_feel.gd: everything that makes a hit feel heavy, behind one call.
# Add one of these to your scene (or make it an autoload) and call, on the tick the weapon connects:
#   hit_feel.hit(attacker, target, target_sprite, contact_point, direction, damage, is_kill)
# Set any number below to 0 to turn that effect off.
# Source: SpriteCook (tested in Godot 4.6)
extends Node2D

@export var stop_ticks := 5            # hit stop: both fighters freeze for this many ticks
@export var stop_ticks_kill := 9       # and for this many on the killing blow
@export var flash_ticks := 2           # hit flash: the target is pure white
@export var knock_px := 12.0           # knockback: how far the target is pushed
@export var knock_ticks := 8           # and how long the push takes (cubic ease-out)
@export var shake_px := 3.0            # screen shake: size of the first jolt
@export var shake_ticks := 10          # and how long it takes to settle
@export var drops := 10                # particles per hit
@export var drops_kill := 28           # and in the burst on the killing blow
@export var drop_color := Color("7bd66a")
@export var spark_ticks := 4           # impact spark: a star on the contact point
@export var trail_ticks := 6           # slash trail: how long the arc takes to fade after the freeze
@export var trail_degrees := 100.0     # and how much of the swing it covers
@export var number_ticks := 46         # damage numbers: how long one stays up
@export var kill_slow := 0.3           # killing blow: time scale after the freeze (1 = off)
@export var kill_slow_ticks := 12      # and for how many ticks

const FLASH := preload("res://hit_flash.gdshader")
const SPARK_RAYS := [5, 9, 7, 3]       # ray length in px on each tick of the spark
const WARM := Color(1.0, 0.93, 0.67)

var _hits: Array = []                  # every hit that is still playing
var _shake_age := -1                   # ticks since the last hit, -1 when the camera is at rest

func _ready() -> void:
	process_physics_priority = -100    # run before the fighters, so the freeze is the same length every time
	z_index = 100

func hit(attacker: Node2D, target: Node2D, sprite: CanvasItem, at: Vector2, direction: Vector2, damage: int,
		kill := false) -> void:
	var h := {"age": 0, "stop": stop_ticks_kill if kill else stop_ticks, "attacker": attacker, "target": target,
			"sprite": sprite, "at": at, "dir": direction.normalized(), "kill": kill, "label": null}
	_hits.append(h)
	if h.stop > 0:                     # 1. hit stop: only the two fighters freeze, the effects below keep running
		attacker.process_mode = Node.PROCESS_MODE_DISABLED
		target.process_mode = Node.PROCESS_MODE_DISABLED
	if flash_ticks > 0:                # 2. hit flash
		if not sprite.material is ShaderMaterial:
			sprite.material = ShaderMaterial.new()
			sprite.material.shader = FLASH
		sprite.material.set_shader_parameter("flash", 1.0)
	if shake_px > 0.0:                 # 4. screen shake
		_shake_age = 0
		_shake()
	if number_ticks > 0:               # 8. damage number
		var label := Label.new()
		label.text = str(damage)
		label.modulate = Color(1.0, 0.93, 0.47) if kill else Color.WHITE
		add_child(label)
		h.label = label
		_place_number(h)
	queue_redraw()

func _physics_process(_delta: float) -> void:
	for h in _hits:
		h.age += 1
		var live: bool = is_instance_valid(h.target) and is_instance_valid(h.attacker)
		if h.age == flash_ticks and is_instance_valid(h.sprite):
			h.sprite.material.set_shader_parameter("flash", 0.0)
		if h.age == h.stop + 1 and live:           # the freeze is over
			if h.stop > 0:
				h.attacker.process_mode = Node.PROCESS_MODE_INHERIT
				h.target.process_mode = Node.PROCESS_MODE_INHERIT
			_burst(h)                              # 5. particles
			if h.kill and kill_slow < 1.0:
				Engine.time_scale = kill_slow
		var k: int = h.age - h.stop                # 3. knockback, on the ticks after the freeze
		if k >= 1 and k <= knock_ticks and knock_px > 0.0 and live:
			var step: Vector2 = h.dir * knock_px * (_ease_out(float(k) / knock_ticks) - _ease_out(float(k - 1) / knock_ticks))
			if h.target is PhysicsBody2D:
				h.target.move_and_collide(step)    # stops at walls
			else:
				h.target.global_position += step
		if h.kill and h.age == h.stop + 1 + kill_slow_ticks:
			Engine.time_scale = 1.0
		if h.label:
			if h.age >= number_ticks:
				h.label.queue_free()
				h.label = null
			else:
				_place_number(h)
	var tail := maxi(maxi(knock_ticks, trail_ticks), maxi(number_ticks, kill_slow_ticks))
	_hits = _hits.filter(func(h): return h.age < h.stop + 1 + tail)   # forget hits that have played out
	if _shake_age >= 0:
		_shake_age += 1
		_shake()
	queue_redraw()

func _ease_out(t: float) -> float:
	return 1.0 - pow(1.0 - t, 3.0)

# Screen shake: whole pixels, left and right in turn, smaller every tick. It runs through the hit stop.
func _shake() -> void:
	var camera := get_viewport().get_camera_2d()
	if camera == null:
		return
	if _shake_age >= shake_ticks:
		camera.offset = Vector2.ZERO
		_shake_age = -1
		return
	var amp := shake_px * pow(1.0 - float(_shake_age) / shake_ticks, 2.0)
	camera.offset = Vector2(roundf(amp) * (1.0 if _shake_age % 2 == 0 else -1.0), roundf(amp * randf_range(-0.6, 0.6)))

# Particles: a one-shot burst out of the cut, back toward the attacker and a little up.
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

# Damage number: pops up 8 px in 10 ticks with a small hop, drifts, then blinks out over its last 6 ticks.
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
		if h.age < spark_ticks:                    # 6. impact spark: a four-ray star that grows, then shrinks
			var n: int = SPARK_RAYS[mini(h.age * SPARK_RAYS.size() / spark_ticks, SPARK_RAYS.size() - 1)]
			for d in [Vector2.RIGHT, Vector2.LEFT, Vector2.UP, Vector2.DOWN]:
				draw_line(at, at + d * n, WARM, 1.0)
			for d in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
				draw_line(at, at + d * (n * 0.5), Color.WHITE, 1.0)
			draw_rect(Rect2(at - Vector2(1, 1), Vector2(3, 3)), Color.WHITE)
		var fade: float = float(maxi(h.age - h.stop, 0)) / maxi(trail_ticks, 1)
		if trail_ticks > 0 and fade < 1.0 and is_instance_valid(h.attacker):   # 7. slash trail
			var center := to_local(h.attacker.global_position)
			var end := (at - center).angle()       # the arc ends on the contact point
			var start := end - deg_to_rad(trail_degrees) * (1.0 if h.dir.x >= 0.0 else -1.0)
			draw_arc(center, center.distance_to(at), lerpf(start, end, fade), end, 16, Color.WHITE, 2.0)
