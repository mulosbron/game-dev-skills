extends Node2D

## Drop-in Godot 4 demo scene with gray-box sprites.
## Controls:
##   - Hold Left Mouse Button in the water to scare the fish.
##   - Press Space to toggle the debug view for bird 0 (neighbors & steering arrows).

var birds: BoidsFlock
var bird_facing: BoidsFacing
var fish: BoidsFlock
var fish_facing: BoidsFacing

var sim_time: float = 0.0
var debug_mode: bool = false
var water_y: float = 173.0


func _ready() -> void:
	birds = BoidsFlock.new(LakePresets.swallows(), 42)
	fish = BoidsFlock.new(LakePresets.fish(), 42)
	sim_time = birds.warmup(18.0, 1.0 / 60.0)
	fish.warmup(18.0, 1.0 / 60.0)
	bird_facing = BoidsFacing.new(birds.n, birds.vx)
	fish_facing = BoidsFacing.new(fish.n, fish.vx)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_SPACE:
		debug_mode = not debug_mode
		queue_redraw()


func _physics_process(delta: float) -> void:
	var dt := 1.0 / 60.0
	var mouse_pos := get_local_mouse_position()
	var threat_active := Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) and mouse_pos.y >= water_y - 10.0

	birds.step(sim_time, dt, false, Vector2.ZERO)
	fish.step(sim_time, dt, threat_active, mouse_pos)
	bird_facing.update(birds.vx, birds.vy)
	fish_facing.update(fish.vx, fish.vy)
	sim_time += dt
	queue_redraw()


func _draw() -> void:
	# Sky and water backdrop (480x268 reference scene)
	draw_rect(Rect2(0, 0, 480, water_y), Color(0.55, 0.76, 0.90))
	draw_rect(Rect2(0, water_y, 480, 268 - water_y), Color(0.18, 0.36, 0.48))

	# Draw fish
	for i in fish.n:
		var pos := Vector2(fish.px[i], fish.py[i])
		var col := Color(0.95, 0.55, 0.35) if fish.scared[i] else Color(0.65, 0.86, 0.88)
		_draw_agent(pos, fish_facing.facing[i], fish_facing.pitch[i], 11.0, 4.0, col)

	# Draw birds
	for i in birds.n:
		var pos := Vector2(birds.px[i], birds.py[i])
		var col := Color(0.98, 0.85, 0.25) if (debug_mode and i == 0) else Color(0.12, 0.14, 0.22)
		_draw_agent(pos, bird_facing.facing[i], bird_facing.pitch[i], 10.0, 4.0, col)

	if debug_mode:
		_draw_debug_bird0()


func _draw_agent(pos: Vector2, dir: int, pitch_deg: int, length: float, height: float, color: Color) -> void:
	var rad := deg_to_rad(float(pitch_deg)) * float(dir)
	var fwd := Vector2(cos(rad) * float(dir), sin(rad) * float(dir))
	var up := Vector2(-fwd.y, fwd.x)
	var nose := pos + fwd * (length * 0.5)
	var tail_top := pos - fwd * (length * 0.5) + up * (height * 0.5)
	var tail_bot := pos - fwd * (length * 0.5) - up * (height * 0.5)
	draw_colored_polygon(PackedVector2Array([nose, tail_top, tail_bot]), color)


func _draw_debug_bird0() -> void:
	var p0 := Vector2(birds.px[0], birds.py[0])
	draw_arc(p0, birds.cfg["radius"], 0.0, TAU, 48, Color(1, 1, 1, 0.5), 1.0)
	draw_arc(p0, birds.cfg["sep_radius"] * birds.space[0], 0.0, TAU, 32, Color(1, 0.3, 0.3, 0.6), 1.0)
	for j in birds.debug_neighbors:
		draw_circle(Vector2(birds.px[j], birds.py[j]), 2.5, Color(1, 1, 1, 0.85))
	var s := 0.04
	draw_line(p0, p0 + birds.debug_sep * s, Color(0.95, 0.25, 0.25), 1.5) # Red: Separation
	draw_line(p0, p0 + birds.debug_ali * s, Color(0.25, 0.55, 1.00), 1.5) # Blue: Alignment
	draw_line(p0, p0 + birds.debug_coh * s, Color(0.25, 0.85, 0.40), 1.5) # Green: Cohesion
	draw_line(p0, p0 + birds.debug_goal * s, Color(1.00, 0.80, 0.20), 1.5) # Yellow: Goal
	draw_circle(birds.debug_goal_pos, 2.5, Color(1.0, 0.8, 0.2))
