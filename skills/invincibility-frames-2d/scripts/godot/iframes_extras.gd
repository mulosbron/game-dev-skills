# Draws the shield bubble and the sparkles for iframes.gd: small pixel-art images, painted once, drawn at whole pixels.
extends Node2D

const STAR_BIG := [[0, 0, 0, 1, 0, 0, 0], [0, 0, 0, 1, 0, 0, 0], [0, 0, 1, 2, 1, 0, 0], [1, 1, 2, 2, 2, 1, 1],
		[0, 0, 1, 2, 1, 0, 0], [0, 0, 0, 1, 0, 0, 0], [0, 0, 0, 1, 0, 0, 0]]
const STAR_SMALL := [[0, 0, 1, 0, 0], [0, 1, 2, 1, 0], [0, 0, 1, 0, 0]]

static var _cache := {}
var items := []                          # [texture, top-left] pairs, set by iframes.gd

func _draw() -> void:
	for item in items:
		draw_texture(item[0], item[1])

# The bubble of radius r: a (2r + 3) px square, centre pixel at (r + 1, r + 1).
static func bubble(r: int) -> Texture2D:
	if not _cache.has(r):
		var size := 2 * r + 3
		var img := Image.create(size, size, false, Image.FORMAT_RGBA8)
		for y in size:
			for x in size:
				var d := Vector2i(x - r - 1, y - r - 1)
				var dist := sqrt(d.x * d.x + d.y * d.y)
				var ang := fposmod(rad_to_deg(atan2(d.y, d.x)), 360.0)      # 180 to 270 is the top left
				var c := Color(0, 0, 0, 0)
				if dist < r - 1.5:
					c = Color8(170, 230, 255, 45)             # inside
				elif dist < r - 0.5:
					c = Color8(150, 220, 255, 150)            # inner ring
				elif dist < r + 0.5:
					c = Color8(240, 252, 255, 235)            # outer ring
				if absf(dist - (r - 4)) < 0.6 and ((ang > 200 and ang < 250) or (ang > 258 and ang < 266)):
					c = Color8(255, 255, 255, 220)            # highlight
				img.set_pixel(x, y, c)
		_cache[r] = ImageTexture.create_from_image(img)
	return _cache[r]

# A plus-shaped star, yellow with a white centre and a dark 1 px edge: 9 px square (big) or 7 px (small).
static func star(big: bool) -> Texture2D:
	var key := "big star" if big else "small star"
	if not _cache.has(key):
		var shape: Array = STAR_BIG if big else STAR_SMALL
		var size := 9 if big else 7
		var top := 1 if big else 2
		var img := Image.create(size, size, false, Image.FORMAT_RGBA8)
		for y in shape.size():
			for x in shape[y].size():
				if shape[y][x] == 0:
					continue
				for d: Vector2i in [Vector2i(-1, 0), Vector2i(1, 0), Vector2i(0, -1), Vector2i(0, 1)]:
					var p := Vector2i(x + 1, y + top) + d
					if img.get_pixelv(p).a == 0:
						img.set_pixelv(p, Color8(60, 40, 20))    # edge
		for y in shape.size():
			for x in shape[y].size():
				if shape[y][x] > 0:
					img.set_pixel(x + 1, y + top, Color8(255, 214, 64) if shape[y][x] == 1 else Color8(255, 255, 235))
		_cache[key] = ImageTexture.create_from_image(img)
	return _cache[key]
