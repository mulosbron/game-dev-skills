extends Node2D
## Simulates each tuft at a fixed physics rate and renders its snapped silhouette.

signal touched(tuft: Dictionary)

@export var enabled := true
@export_range(0, 16) var sort_offset := 1
@export_range(0.1, 8.0) var pixel_scale := 1.0

var tufts: Array[Dictionary] = []


func add_tuft(base: Vector2i, art: Array, edge: bool, phase: float,
		flipped := false, sprite: Sprite2D = null) -> Dictionary:
	assert(art.size() == 3, "Supply normal, shaded, and fully pressed art")
	var layers: Array[Image] = []
	for source: Image in art:
		var layer := source.duplicate() as Image
		layer.convert(Image.FORMAT_RGBA8)
		if flipped:
			layer.flip_x()
		layers.append(layer)
	var tuft := {
		"x": base.x, "y": base.y, "art": layers, "edge": edge, "phase": phase,
		"lean": 0.0, "vel": 0.0, "press": 0.0, "cover": 0.0,
		"touch": -9.0, "side": 0, "sprite": sprite, "signature": [],
	}
	tufts.append(tuft)
	if sprite != null:
		sprite.centered = false
		sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		sprite.position = Vector2(base)
	return tuft


func step(time: float, player_feet: Vector2, delta: float = 1.0 / 60.0) -> void:
	var feet := Vector2i((player_feet + Vector2(0.5, 0.5)).floor())
	var scale_px := maxf(pixel_scale, 0.001)
	var omega := TAU * 2.6
	for tuft in tufts:
		var dx: float = (tuft.x - feet.x) / scale_px
		var dy: float = (tuft.y - feet.y) / scale_px
		if not enabled:
			tuft.lean = 0.0
			tuft.vel = 0.0
			tuft.press = 0.0
			tuft.cover = 0.0
			tuft.side = 0
			tuft.touch = -9.0
			continue

		var target := 0.0
		if absf(dx) < 12.0 and dy > -4.0 and dy < 10.0:
			if tuft.side == 0:
				tuft.side = 1 if dx > 0.0 or (dx == 0.0 and tuft.phase > 0.5) else -1
			var horizontal := minf(1.0, (12.0 - absf(dx)) / 6.0)
			var vertical := minf(1.0, (10.0 - absf(dy - 3.0)) / 5.0)
			target = tuft.side * 7.0 * horizontal * vertical
			if dy > -1.0 and absf(dx) < 9.0:
				target = clampf(target, -2.0, 2.0)
			if absf(target) > 1.5:
				var rustle := time - float(tuft.touch) > 0.7
				tuft.touch = time if rustle else maxf(tuft.touch, time - 0.5)
				if rustle:
					touched.emit(tuft)
		else:
			tuft.side = 0

		var trampled: bool = not tuft.edge and absf(dx) < 7.0 and dy > -10.0 and dy <= -sort_offset / scale_px
		var press_rate := 1.0 / 0.12 if trampled else -1.0 / 0.7
		tuft.press = clampf(tuft.press + press_rate * delta, 0.0, 1.0)
		var depth := dy + sort_offset / scale_px
		var cover := clampf((11.0 - absf(dx)) / 3.0, 0.0, 1.0)
		cover *= clampf((10.0 - depth) / 3.0, 0.0, 1.0) * clampf(depth / 3.0, 0.0, 1.0)
		tuft.cover = move_toward(tuft.cover, cover, delta / 0.35)
		var acceleration: float = omega * (omega * (target * scale_px - tuft.lean) - 0.44 * tuft.vel)
		tuft.vel += acceleration * delta
		tuft.lean = clampf(tuft.lean + tuft.vel * delta, -8.0 * scale_px, 8.0 * scale_px)


func tuft_image(tuft: Dictionary, time: float) -> Dictionary:
	var shade := 0
	if tuft.press > 0.6:
		shade = 2
	elif tuft.press > 0.3:
		shade = 1
	var source: Image = tuft.art[shade]
	var width := source.get_width()
	var height := source.get_height()
	var squeeze := 1.0 - 0.67 * smoothstep(0.0, 1.0, tuft.press)
	var rows := maxi(1, _pixel_round(height * squeeze * (1.0 - 0.1 * float(tuft.cover))))
	var age: float = time - tuft.touch
	var displacement: float = tuft.lean
	if age >= 0.0 and age < 0.35:
		displacement += 1.3 * pixel_scale * sin(55.0 * age + 6.0 * float(tuft.phase)) * (1.0 - age / 0.35)
	var padding := ceili(absf(displacement)) + 1 if absf(displacement) >= 0.5 else 0
	var shifts := PackedInt32Array()
	var offset := Vector2i(-floori(width / 2.0) - padding, -rows)
	var result := Image.create_empty(width + 2 * padding, rows, false, Image.FORMAT_RGBA8)
	for y in rows:
		var ratio := float(rows - 1 - y) / maxi(1, rows - 1)
		var shift := _pixel_round(displacement * pow(ratio, 1.6)) if padding > 0 else 0
		var source_row := height - 1
		if rows > 1:
			source_row = _pixel_round(float(y) * (height - 1) / (rows - 1))
		result.blit_rect(source, Rect2i(0, source_row, width, 1), Vector2i(padding + shift, y))
		shifts.append(shift)
	return {"image": result, "offset": offset, "signature": [shade, rows, padding, shifts]}


func update_sprites(time: float) -> void:
	for tuft in tufts:
		var sprite: Sprite2D = tuft.sprite
		if not is_instance_valid(sprite):
			continue
		var picture := tuft_image(tuft, time)
		if picture.signature != tuft.signature:
			sprite.texture = ImageTexture.create_from_image(picture.image)
			sprite.offset = Vector2(picture.offset)
			tuft.signature = picture.signature


static func _pixel_round(value: float) -> int:
	return floori(value + 0.5)
