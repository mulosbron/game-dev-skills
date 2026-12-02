extends CanvasLayer
class_name JumpFeelDebugHUD
## Live debug overlay for Godot 4: press keys 1-9 to toggle each jump feel trick on/off, 0 to toggle all.

@export var player: PlatformerJumpController

var _defaults := {}
var _enabled := [true, true, true, true, true, true, true, true, true]
var _label: Label


func _ready() -> void:
	_label = Label.new()
	_label.position = Vector2(8, 8)
	add_child(_label)
	if player:
		_defaults = {
			"var_jump_time": player.var_jump_time,
			"fall_gravity": player.fall_gravity,
			"apex_speed": player.apex_speed,
			"coyote_time": player.coyote_time,
			"jump_buffer": player.jump_buffer,
			"corner_px": player.corner_px,
			"ledge_px": player.ledge_px,
			"wall_reach_px": player.wall_reach_px,
			"wall_kick_time": player.wall_kick_time,
			"squash_enabled": player.squash_enabled,
		}
	_refresh_text()


func _unhandled_key_input(event: InputEvent) -> void:
	if not player or not (event is InputEventKey) or not event.pressed or event.echo:
		return
	var k := event.keycode
	if k >= KEY_1 and k <= KEY_9:
		var idx := k - KEY_1
		_enabled[idx] = not _enabled[idx]
		_apply_toggles()
		_refresh_text()
	elif k == KEY_0:
		var any_on := _enabled.any(func(v): return v)
		for i in range(9):
			_enabled[i] = not any_on
		_apply_toggles()
		_refresh_text()


func _apply_toggles() -> void:
	player.var_jump_time = _defaults["var_jump_time"] if _enabled[0] else 0.0
	player.fall_gravity = _defaults["fall_gravity"] if _enabled[1] else 1.0
	player.apex_speed = _defaults["apex_speed"] if _enabled[2] else 0.0
	player.coyote_time = _defaults["coyote_time"] if _enabled[3] else 0.0
	player.jump_buffer = _defaults["jump_buffer"] if _enabled[4] else 0.0
	player.corner_px = _defaults["corner_px"] if _enabled[5] else 0
	player.ledge_px = _defaults["ledge_px"] if _enabled[6] else 0
	player.wall_reach_px = _defaults["wall_reach_px"] if _enabled[7] else 0.0
	player.wall_kick_time = _defaults["wall_kick_time"] if _enabled[7] else 0.0
	player.squash_enabled = _defaults["squash_enabled"] if _enabled[8] else false


func _refresh_text() -> void:
	var names := [
		"1: Variable Jump",
		"2: Fast Fall",
		"3: Apex Hang",
		"4: Coyote Time",
		"5: Jump Buffer",
		"6: Corner Correction",
		"7: Ledge Correction",
		"8: Wall Jump Reach",
		"9: Squash & Dust",
	]
	var lines: PackedStringArray = ["Jump Feel Debug (0 = All On/Off)"]
	for i in range(9):
		lines.append("[%s] %s" % ["ON " if _enabled[i] else "OFF", names[i]])
	_label.text = "\n".join(lines)
