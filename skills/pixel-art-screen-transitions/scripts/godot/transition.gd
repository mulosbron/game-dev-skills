# Screen transition. Put it on a CanvasLayer (layer 100) with a full-screen ColorRect child named Cover that has one
# of the transition shaders, and make the scene an autoload. Then call Transition.change_scene("res://dungeon.tscn").
# The game is paused from the call until wait_ticks after the new room is in, so the player can't move meanwhile.
extends CanvasLayer

@export var out_ticks := 33        # 0.55 s at 60 ticks a second to cover the screen
@export var hold_ticks := 9        # all black; the new scene loads here
@export var in_ticks := 33         # to uncover the new room
@export var wait_ticks := 9        # input stays blocked a moment after it is in
@export var player_group := &"player"   # the iris closes on the first node in this group

@onready var cover: ColorRect = $Cover
var _t := -1
var _path := ""
var _start := -1                   # physics frame of the request: the count starts on the next one


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS        # keeps running while the game is paused
	_show(0.0, false)


func change_scene(path: String) -> bool:
	if _t >= 0:
		return false                                # already changing
	_path = path
	_t = 0
	_start = Engine.get_physics_frames()
	_aim()
	get_tree().paused = true
	return true


func _physics_process(_delta: float) -> void:
	if _t < 0 or Engine.get_physics_frames() == _start:
		return                                      # (a door may call this before or after our tick, same frame)
	_t += 1
	var t_in := _t - out_ticks - hold_ticks         # ticks into the fade-in
	if _t <= out_ticks:
		_show(float(_t) / out_ticks, false)
	elif t_in <= 0:
		_show(1.0, false)
		if _t == out_ticks + 1:
			get_tree().change_scene_to_file(_path)
	elif t_in <= in_ticks:
		if t_in == 1:
			_aim()                                  # the new room's player
		_show(1.0 - float(t_in) / in_ticks, true)
	elif t_in == in_ticks + wait_ticks:
		_t = -1
		_show(0.0, false)
		get_tree().paused = false


func _show(progress: float, reverse: bool) -> void:
	var m := cover.material as ShaderMaterial
	m.set_shader_parameter("progress", progress)
	m.set_shader_parameter("reverse", reverse)
	cover.visible = progress > 0.0


func _aim() -> void:
	var player := get_tree().get_first_node_in_group(player_group) as CanvasItem
	if player:
		var on_screen := player.get_global_transform_with_canvas().origin
		(cover.material as ShaderMaterial).set_shader_parameter("center", on_screen / get_viewport().get_visible_rect().size)
