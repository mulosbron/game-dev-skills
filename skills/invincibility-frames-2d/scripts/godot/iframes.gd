# Invincibility frames: after a hit, the sprite can't be hurt for 1.5 s and shows it.
# Add this node to the player, point sprite_path at the Sprite2D or AnimatedSprite2D, and call hit():
#     if $IFrames.hit():
#         health -= 1
extends Node

enum Look { NONE, BLINK, FLASH_RED, FLASH_WHITE, DARK, SEE_THROUGH, FADE, JITTER, RAINBOW, OUTLINE, BUBBLE, SPARKLES, ECHO, SQUASH }

const SHADER = preload("res://iframes.gdshader")
const EXTRAS = preload("res://iframes_extras.gd")
const OFF := 0
const TINT := 1
const FILL := 2
const RING := 3
const RAINBOW := [Color8(255, 70, 70), Color8(255, 170, 50), Color8(250, 230, 60), Color8(90, 220, 90), Color8(70, 170, 255), Color8(190, 110, 255)]

@export var look := Look.BLINK           # NONE turns i-frames off: every hit lands
@export var duration_ticks := 90         # 1.5 s at 60 physics ticks a second
@export var hit_stop_ticks := 4          # the game freezes this long at the hit (0 = no freeze)
@export var sprite_path: NodePath

var k := -1                              # ticks since the hit, -1 when the player can be hurt
var sprite: Node2D
var _saved := {}
var _material := ShaderMaterial.new()
var _front: Node2D                       # draws the bubble and the stars in front of the sprite
var _back: Node2D                        # and the stars behind it

func _ready() -> void:
	process_physics_priority = -1000          # count first, so a hit later in the same tick sees the new count
	sprite = get_node(sprite_path)
	_material.shader = SHADER
	_back = EXTRAS.new()
	_back.show_behind_parent = true
	_front = EXTRAS.new()
	sprite.add_child(_back)
	sprite.add_child(_front)

func is_invincible() -> bool:
	return k >= 0

# Returns true when the hit counts. During the window it returns false and the timer keeps running.
func hit() -> bool:
	if is_invincible():
		return false
	if look == Look.NONE or duration_ticks <= 0:
		return true
	_saved = {"visible": sprite.visible, "modulate": sprite.modulate, "offset": sprite.offset,
			"scale": sprite.scale, "material": sprite.material}
	k = 0
	if hit_stop_ticks > 0:
		get_tree().paused = true
		process_mode = Node.PROCESS_MODE_ALWAYS     # keep counting while the game is frozen
	_show()
	return true

func _physics_process(_delta: float) -> void:
	if k < 0:
		return
	k += 1
	if k == hit_stop_ticks:
		get_tree().paused = false
		process_mode = Node.PROCESS_MODE_INHERIT
	if k >= duration_ticks:
		k = -1
	_show()

# Puts the sprite back as it was, then applies the look for tick k.
func _show() -> void:
	for key in _saved:
		sprite.set(key, _saved[key])
	_front.items = []
	_back.items = []
	if k >= 0:
		_apply()
	_front.queue_redraw()
	_back.queue_redraw()

func _apply() -> void:
	var rect := _rect()
	var w := int(rect.size.x)
	var h := int(rect.size.y)
	var flash := (k / 5) % 2 == 0
	match look:
		Look.BLINK:
			sprite.visible = _saved.visible and (k / 4) % 2 == 0
		Look.FLASH_RED:
			_shade(TINT if flash else OFF, Color8(240, 46, 46))
		Look.FLASH_WHITE:
			_shade(FILL if flash else OFF, Color8(255, 255, 250))
		Look.DARK:
			_shade(FILL if flash else OFF, Color8(28, 22, 44))
		Look.SEE_THROUGH:
			sprite.modulate.a *= 0.45
		Look.FADE:                               # 4 pulses a second, from 100% down to 25%
			sprite.modulate.a *= 0.25 + 0.75 * (0.5 + 0.5 * cos(TAU * k / 15.0))
		Look.JITTER:
			sprite.offset.x += [-1, 1, 0, 1, -1, 0][(k / 2) % 6]
		Look.RAINBOW:
			_shade(TINT, RAINBOW[(k / 3) % 6])
		Look.OUTLINE:
			_shade(RING, Color8(236, 52, 52) if flash else Color8(255, 210, 64))
		Look.ECHO:                               # a new ring every 12 ticks, moving out 1 px every 2 ticks
			var age := k % 12
			_shade(RING, Color(1, 1, 240 / 255.0, pow(1 - age / 12.0, 0.7)), 1 + age / 2)
		Look.SQUASH:                             # s px wider and s px shorter, 3 bounces a second
			var s := roundi(2 * sin(TAU * k / 20.0))
			var f := Vector2(float(w + s) / w, float(h - s) / h)
			sprite.scale *= f
			sprite.offset.y += rect.end.y / f.y - rect.end.y   # keep the feet on the ground
		Look.BUBBLE:
			var big := maxi(w, h) / 2 + 3
			var r := roundi(big * (0.6 + 0.4 * smoothstep(0.0, 7.0, k)))
			if k < duration_ticks - 24 or (k / 4) % 2 == 0:       # blinks in the last 0.4 s
				var center := rect.position + Vector2(w / 2, h + 1 - big)
				_front.items = [[EXTRAS.bubble(r), center - Vector2(r + 1, r + 1)]]
		Look.SPARKLES:                           # 4 stars on a 25 x 9 px ellipse, one lap per 0.8 s
			for j in 4:
				var ang := TAU * k / 48.0 + j * PI / 2.0
				var at := Vector2(floor(w / 2.0 + 25 * cos(ang)), floor(h / 2.0 + 9 * sin(ang)))
				var star: Texture2D = EXTRAS.star((k / 6 + j) % 2 == 0)
				var half := float(star.get_width() / 2)
				(_front if sin(ang) > 0 else _back).items.append([star, rect.position + at - Vector2(half, half)])

func _shade(mode: int, color: Color, ring := 1) -> void:
	_material.set_shader_parameter("mode", mode)
	_material.set_shader_parameter("color", color)
	_material.set_shader_parameter("ring", ring)
	_material.set_shader_parameter("center", _rect().get_center())
	_material.set_shader_parameter("flip", Vector2(-1 if sprite.flip_h else 1, -1 if sprite.flip_v else 1))
	sprite.material = _material

# The sprite's current frame, in its own pixels.
func _rect() -> Rect2:
	if sprite is Sprite2D:
		return sprite.get_rect()
	var size: Vector2 = sprite.sprite_frames.get_frame_texture(sprite.animation, sprite.frame).get_size()
	return Rect2(sprite.offset - (size / 2 if sprite.centered else Vector2.ZERO), size)
