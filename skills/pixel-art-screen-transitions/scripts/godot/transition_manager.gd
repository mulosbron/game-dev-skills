extends "transition.gd"
## Attach this script instead of transition.gd to choose among eight styles.

enum Style { FADE, STEPPED_FADE, BAYER_DITHER, PIXELATE, IRIS, DIAGONAL_WIPE, DIAMONDS, SHUTTERS }

const SHADERS := [
	preload("shaders/01_fade.gdshader"),
	preload("shaders/02_stepped_fade.gdshader"),
	preload("shaders/03_bayer_dither.gdshader"),
	preload("shaders/04_pixelate.gdshader"),
	preload("shaders/05_iris.gdshader"),
	preload("shaders/06_diagonal_wipe.gdshader"),
	preload("shaders/07_diamonds.gdshader"),
	preload("shaders/08_shutters.gdshader"),
]

@export var initial_style: Style = Style.BAYER_DITHER


func _ready() -> void:
	super._ready()
	set_style(initial_style)


func set_style(style: Style) -> bool:
	if not is_node_ready() or is_transitioning() or style < 0 or style >= SHADERS.size():
		return false
	if not _effect:
		_effect = ShaderMaterial.new()
		cover.material = _effect
	_effect.shader = SHADERS[style]
	_cache_uniforms()
	_show_cover(0.0, false)
	return true
