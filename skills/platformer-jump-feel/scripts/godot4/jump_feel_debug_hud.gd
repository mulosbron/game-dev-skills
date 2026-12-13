extends CanvasLayer
## Toggle the nine jump-feel properties while playing a test scene.

const Controller = preload("platformer_jump_controller.gd")
const PROPERTIES := [
	&"var_jump_time", &"fall_factor", &"apex_speed", &"coyote_time", &"jump_buffer",
	&"corner_px", &"ledge_px", &"wall_reach_px", &"squash_enabled",
]
const DISABLED_VALUES := [0.0, 1.0, 0.0, 0.0, 0.0, 0, 0, 0.0, false]

@export var controller: Controller
var _saved := {}
var _label: Label


func _ready() -> void:
	_label = Label.new()
	_label.position = Vector2(8, 8)
	_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_label)


func _unhandled_key_input(event: InputEvent) -> void:
	if controller == null or not event is InputEventKey or not event.pressed or event.echo:
		return
	var index: int = event.keycode - KEY_1
	if index not in range(PROPERTIES.size()):
		return
	var property: StringName = PROPERTIES[index]
	if _saved.has(property):
		controller.set(property, _saved[property])
		_saved.erase(property)
	else:
		_saved[property] = controller.get(property)
		controller.set(property, DISABLED_VALUES[index])
	get_viewport().set_input_as_handled()


func _process(_delta: float) -> void:
	if controller == null:
		_label.text = "Assign the jump controller to inspect it."
		return
	var lines := PackedStringArray()
	for i in PROPERTIES.size():
		var property: StringName = PROPERTIES[i]
		lines.append("%d  %s  %s" % [i + 1, property, controller.get(property)])
	lines.append("Air %d   Buffer %d   Hold %d   Kick %d" % [
		controller.air_ticks, controller.press_ticks, controller.hold_ticks, controller.kick_ticks
	])
	_label.text = "\n".join(lines)
