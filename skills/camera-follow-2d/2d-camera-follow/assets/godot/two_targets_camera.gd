# Two targets: frames the player and a second target, zooming out as they move apart.
extends Camera2D

@export var target: Node2D
@export var second: Node2D
@export var padding := 104.0     # px of view around the gap
@export var min_view := 128.0    # normal view; never zoom in past it
@export var max_view := 240.0    # never zoom out past this
@export var move_rate := 4.5     # per second; 0 snaps
@export var zoom_rate := 3.5     # per second; 0 snaps
@export var drop_distance := 0.0 # > 0 drops second target if farther than this (px)

var _view := 128.0

func _ready() -> void:
	process_callback = CAMERA2D_PROCESS_PHYSICS
	global_position = target.global_position
	_view = min_view

func _physics_process(delta: float) -> void:
	var a := target.global_position
	var b := a
	if second != null:
		var cand := second.global_position
		if drop_distance <= 0.0 or a.distance_to(cand) <= drop_distance:
			b = cand
	var gap := (b - a).abs()
	var need := clampf(maxf(gap.x, gap.y) + padding, min_view, max_view)
	var a_zoom := 1.0 if zoom_rate <= 0.0 else (1.0 - exp(-zoom_rate * delta))
	var a_move := 1.0 if move_rate <= 0.0 else (1.0 - exp(-move_rate * delta))
	_view += (need - _view) * a_zoom
	global_position += ((a + b) / 2.0 - global_position) * a_move
	zoom = Vector2.ONE * get_viewport_rect().size.x / _view
