extends Node2D
## Drop this script onto a Node2D to preview the two flocks.

const Presets = preload("lake_presets.gd")
const Flock = preload("flock.gd")
const Facing = preload("facing.gd")

@export var swallow_sheet: Texture2D
@export var fish_sheet: Texture2D

var _birds: Flock
var _fish: Flock
var _clock := 0.0


func _ready() -> void:
	texture_filter = TEXTURE_FILTER_NEAREST
	_birds = Flock.new(Presets.swallows())
	_fish = Flock.new(Presets.fish())


func _physics_process(delta: float) -> void:
	var pointer := get_local_mouse_position()
	var threat: Variant = null
	if Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) and pointer.y >= 173.0:
		threat = pointer
	_birds.step(_clock, delta)
	_fish.step(_clock, delta, threat)
	_clock += delta
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(20, 30, 384, 216), Color("#79b5d3"))
	draw_rect(Rect2(20, 173, 384, 73), Color("#315c77"))
	if _birds != null:
		_draw_flock(_birds, _birds.facing, swallow_sheet, Color("#fbf2cc"))
		_draw_flock(_fish, _fish.facing, fish_sheet, Color("#ffab73"))


func _draw_flock(flock: Flock, animation: Facing, sheet: Texture2D, color: Color) -> void:
	for i in flock.positions.size():
		var point := flock.positions[i].round()
		var direction := animation.facing[i]
		if sheet == null:
			var tip := Vector2(direction * 5, animation.pitch[i] / 7.5).round()
			draw_colored_polygon(PackedVector2Array([
				point + tip, point + Vector2(-direction * 3, -2), point + Vector2(-direction * 3, 2)
			]), color)
			continue
		var cell := sheet.get_size() / Vector2(4, 3)
		var column := posmod(floori(_clock * 8.0) + i, 4)
		var row := floori((animation.pitch[i] + 15.0) / 15.0)
		draw_set_transform(point, 0.0, Vector2(direction, 1.0))
		draw_texture_rect_region(sheet, Rect2(-cell / 2.0, cell), Rect2(Vector2(column, row) * cell, cell))
		draw_set_transform(Vector2.ZERO)
