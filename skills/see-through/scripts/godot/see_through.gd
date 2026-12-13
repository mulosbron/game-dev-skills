extends Sprite2D
## Keeps the character visible while it stands behind this sprite.
##
## Put this on each occluder (tree, roof, pillar). Origins of this sprite and of
## `target` must be at the feet / base. Every occluder eases on its own, so a
## character behind one tree never opens another.
##
## Looks: FADE (hiding), DITHER (fog/smoke; keep 0.375 = dithered fade),
## CUTOUT (dark caves), SILHOUETTE (sensing through walls), OUTLINE.

const SeeMath := preload("see_through_math.gd")
const WINDOW := preload("see_through.gdshader")
const WINDOW_SCALED := preload("see_through_scaled.gdshader")
const FLAT := preload("flat_color.gdshader")
const EDGE := preload("outline.gdshader")

enum Mode { FADE, DITHER, CUTOUT, SILHOUETTE, OUTLINE }

@export var target: Node2D                     ## the character; origin at its feet
@export var target_sprite: Node2D              ## Sprite2D or AnimatedSprite2D copied by the ghost
@export var mode := Mode.DITHER
@export_group("Detection")
@export var char_size := Vector2(20, 36)       ## character box in world px
@export var cover_grid := Vector2i(3, 4)
@export_range(0.0, 1.0) var cover_needed := 0.25
@export var ease_time := 0.2
@export_group("Looks")
@export_range(0.0, 1.0) var fade_to := 0.4
@export var clear_radius := 18.0
@export var soft := 16.0
@export_range(0.0, 1.0) var keep := 0.0        ## 0.375 = dithered fade
@export var hole_radius := 22.0
@export var pixel_scale := 1.0                 ## world units per art pixel; read in _ready
@export var silhouette := Color8(118, 214, 255)
@export var silhouette_alert := Color8(239, 68, 68)
@export var outline_color := Color8(250, 250, 240)
@export_range(0.0, 1.0) var alert_ratio := 0.0 ## e.g. guard detection progress
@export_range(0.0, 1.0) var alert_threshold := 0.7

var amount := 0.0
var _window: ShaderMaterial
var _own_material: Material
var _ghost: Node2D
var _ghost_material := ShaderMaterial.new()


func _ready() -> void:
	_own_material = material
	_window = ShaderMaterial.new()
	_window.shader = WINDOW if is_equal_approx(pixel_scale, 1.0) else WINDOW_SCALED
	if _window.shader == WINDOW_SCALED:
		_window.set_shader_parameter("pixel_scale", pixel_scale)


func _process(delta: float) -> void:
	if target == null:
		return
	var goal := 1.0 if is_behind() else 0.0
	amount = SeeMath.ease_toward(amount, goal, delta, ease_time)
	_apply()


## Depth first, then the real pixels (box overlap for the ghost looks; the clip mask does the rest).
func is_behind() -> bool:
	var feet := target.global_position
	if feet.y >= global_position.y:
		return false
	if mode == Mode.SILHOUETTE or mode == Mode.OUTLINE:
		return _box_overlaps(feet)
	var hidden := 0
	for offset in SeeMath.cover_points(char_size, cover_grid):
		if is_pixel_opaque(to_local(feet + offset)):
			hidden += 1
	return SeeMath.cover_passes(hidden, cover_grid, cover_needed)


func _box_overlaps(feet: Vector2) -> bool:
	var me := get_global_transform() * get_rect()
	var char_box := Rect2(feet - Vector2(char_size.x * 0.5, char_size.y), char_size)
	return me.intersects(char_box)


func _apply() -> void:
	var on := amount > 0.0
	self_modulate.a = SeeMath.fade_opacity(amount, fade_to) if mode == Mode.FADE else 1.0
	var windowed := on and (mode == Mode.DITHER or mode == Mode.CUTOUT)
	if windowed:
		var cutout := mode == Mode.CUTOUT
		var center := SeeMath.center_from_feet(target.global_position, char_size.y)
		_window.set_shader_parameter("target", center)
		_window.set_shader_parameter("amount", amount)
		_window.set_shader_parameter("radius", hole_radius if cutout else clear_radius)
		_window.set_shader_parameter("soft", 0.0 if cutout else soft)
		_window.set_shader_parameter("keep", 0.0 if cutout else keep)
		if material != _window:
			material = _window
	elif material == _window:
		material = _own_material
	_update_ghost(on and (mode == Mode.SILHOUETTE or mode == Mode.OUTLINE))


func _update_ghost(show: bool) -> void:
	if not show or target_sprite == null:
		clip_children = CanvasItem.CLIP_CHILDREN_DISABLED
		if _ghost != null:
			_ghost.visible = false
		return
	if _ghost == null:
		_ghost = _make_ghost()
		add_child(_ghost)
	clip_children = CanvasItem.CLIP_CHILDREN_AND_DRAW
	_ghost.visible = true
	_ghost.global_transform = target_sprite.global_transform
	_copy_frame(target_sprite, _ghost)
	if mode == Mode.OUTLINE:
		_ghost_material.shader = EDGE
		_ghost_material.set_shader_parameter("color", outline_color)
	else:
		_ghost_material.shader = FLAT
		var alarmed := alert_ratio >= alert_threshold
		_ghost_material.set_shader_parameter("color", silhouette_alert if alarmed else silhouette)


func _make_ghost() -> Node2D:
	var g: Node2D
	if target_sprite is AnimatedSprite2D:
		g = AnimatedSprite2D.new()
	else:
		g = Sprite2D.new()
	g.name = "_ghost"
	g.material = _ghost_material
	return g


func _copy_frame(src: Node2D, dst: Node2D) -> void:
	if src is AnimatedSprite2D:
		var a := src as AnimatedSprite2D
		var b := dst as AnimatedSprite2D
		b.sprite_frames = a.sprite_frames
		b.animation = a.animation
		b.frame = a.frame
		b.flip_h = a.flip_h
		b.flip_v = a.flip_v
		b.offset = a.offset
		b.centered = a.centered
	elif src is Sprite2D:
		var s := src as Sprite2D
		var d := dst as Sprite2D
		d.texture = s.texture
		d.hframes = s.hframes
		d.vframes = s.vframes
		d.frame = s.frame
		d.region_enabled = s.region_enabled
		d.region_rect = s.region_rect
		d.flip_h = s.flip_h
		d.flip_v = s.flip_v
		d.offset = s.offset
		d.centered = s.centered


## Debug helper: fade -> dither -> dithered fade -> cutout -> silhouette -> outline.
func cycle_mode() -> void:
	if mode == Mode.FADE:
		mode = Mode.DITHER
		keep = 0.0
	elif mode == Mode.DITHER and keep == 0.0:
		keep = 0.375
	elif mode == Mode.DITHER:
		mode = Mode.CUTOUT
		keep = 0.0
	elif mode == Mode.CUTOUT:
		mode = Mode.SILHOUETTE
	elif mode == Mode.SILHOUETTE:
		mode = Mode.OUTLINE
	else:
		mode = Mode.FADE
