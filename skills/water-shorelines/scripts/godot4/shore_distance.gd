class_name ShoreDistance
extends RefCounted
## Bakes the land-distance map the water shader reads.
## Use once at level load: $Water.texture = ShoreDistance.bake(land_image)
## Python reference: tools/water_shorelines.py (bake_distance_map).

const MAX_DIST := 32.0
const FAR := 1.0e12


## Exact Euclidean distance (px) from every pixel to the nearest land pixel.
## `land` marks land with a non-zero byte, row by row.
static func distance(land: PackedByteArray, width: int, height: int) -> PackedFloat32Array:
	var squared := PackedFloat64Array()
	squared.resize(width * height)
	for i in squared.size():
		squared[i] = 0.0 if land[i] != 0 else FAR
	for x in width:
		_transform_line(squared, x, width, height)
	for y in height:
		_transform_line(squared, y * width, 1, width)
	var out := PackedFloat32Array()
	out.resize(squared.size())
	for i in squared.size():
		out[i] = sqrt(squared[i])
	return out


## One pass of the Felzenszwalb-Huttenlocher transform over `n` cells spaced `step` apart.
## Each cell q is a parabola (x - q)^2 + f[q]; the answer is their lower envelope.
static func _transform_line(data: PackedFloat64Array, first: int, step: int, n: int) -> void:
	var f := PackedFloat64Array()
	f.resize(n)
	for i in n:
		f[i] = data[first + i * step]
	var apex := PackedInt32Array()     # parabolas that make up the envelope, left to right
	apex.resize(n)
	var from := PackedFloat64Array()   # x where each one takes over
	from.resize(n)
	var top := 0
	apex[0] = 0
	from[0] = -INF
	for q in range(1, n):
		var cut := 0.0
		while true:
			var p := apex[top]
			cut = ((f[q] + q * q) - (f[p] + p * p)) / (2.0 * (q - p))
			if cut > from[top]:
				break
			top -= 1
		top += 1
		apex[top] = q
		from[top] = cut
	var k := 0
	for x in n:
		while k < top and from[k + 1] < x:
			k += 1
		var d := x - apex[k]
		data[first + x * step] = d * d + f[apex[k]]


## Distance map as an L8 texture. Opaque pixels of `land` are land.
## `wobble_px` bends the bands with world-position noise (0 = straight bands).
static func bake(land: Image, wobble_px: float = 4.0, seed_value: int = 1,
		world_offset: Vector2 = Vector2.ZERO) -> ImageTexture:
	return ImageTexture.create_from_image(bake_image(land, wobble_px, seed_value, world_offset))


static func bake_image(land: Image, wobble_px: float = 4.0, seed_value: int = 1,
		world_offset: Vector2 = Vector2.ZERO) -> Image:
	var width := land.get_width()
	var height := land.get_height()
	var mask := PackedByteArray()
	mask.resize(width * height)
	for y in height:
		for x in width:
			mask[y * width + x] = 1 if land.get_pixel(x, y).a > 0.0 else 0
	var dist := distance(mask, width, height)
	var noise := FastNoiseLite.new()
	noise.seed = seed_value
	noise.frequency = 0.03
	var bytes := PackedByteArray()
	bytes.resize(width * height)
	for y in height:
		for x in width:
			var i := y * width + x
			if mask[i] != 0:
				bytes[i] = 0
				continue
			var d := float(dist[i])
			if wobble_px != 0.0:
				d += wobble_px * noise.get_noise_2d(world_offset.x + x, world_offset.y + y)
			bytes[i] = int(round(clampf(d / MAX_DIST, 0.0, 1.0) * 255.0))
	return Image.create_from_data(width, height, false, Image.FORMAT_L8, bytes)
