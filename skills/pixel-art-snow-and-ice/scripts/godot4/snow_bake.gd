extends RefCounted
## Data maps are RGBA8. Use a nearest-filtered, lossless import with no mipmaps.

const LUMA := Vector3(0.30, 0.59, 0.11)
const WOODS := 0.5
const BASE_PIXELS := 57600.0

class GroundData:
	var size: Vector2i
	var flags := PackedByteArray()
	var brightness := PackedFloat32Array()
	var texture := PackedFloat32Array()
	var edges := PackedFloat32Array()
	var shelter := PackedFloat32Array()
	var path := PackedFloat32Array()


static func bake_ground(
		ground: Image, mask: Image = null, seed: int = 42, origin := Vector2i.ZERO
) -> Image:
	if not ground or ground.is_empty() or (mask and mask.get_size() != ground.get_size()):
		return null

	var data := _read_ground(ground, mask)
	var valid_luma := PackedFloat32Array()
	for index in range(data.brightness.size()):
		if data.flags[index] < 200:
			valid_luma.append(data.brightness[index])
	valid_luma.sort()
	var reference := _quantile(valid_luma, 0.45)
	for index in range(data.shelter.size()):
		data.shelter[index] = clampf(data.shelter[index] * 0.7 +
			(reference - data.brightness[index]) / 40.0, 0.0, 1.0)
	data.shelter = _blur(data.shelter, data.size, 2)
	var lo := _quantile(valid_luma, 0.05)
	var hi := _quantile(valid_luma, 0.97)

	var rng := RandomNumberGenerator.new()
	rng.seed = seed ^ hash(origin)
	var growth := [
		_clusters(data, rng, 55, Vector2(0.7, 2.6), 5.2, false),
		_clusters(data, rng, 90, Vector2(0.8, 2.8), 3.8, false),
		_clusters(data, rng, 25, Vector2(0.6, 1.8), 2.0, true),
		_clusters(data, rng, 70, Vector2(1.0, 3.2), 2.0, true),
	]
	var output := Image.create_empty(data.size.x, data.size.y, false, Image.FORMAT_RGBA8)
	for y in range(data.size.y):
		for x in range(data.size.x):
			var index := y * data.size.x + x
			var coord := origin + Vector2i(x, y)
			var stage := _ground_stage(data, index, coord, growth, seed)
			output.set_pixel(x, y, Color8(stage, _tone(data.brightness[index], lo, hi), 0))
	return output


static func _read_ground(ground: Image, mask: Image) -> GroundData:
	var data := GroundData.new()
	data.size = ground.get_size()
	for y in range(data.size.y):
		for x in range(data.size.x):
			var mask_color := mask.get_pixel(x, y) if mask else Color.BLACK
			data.flags.append(mask_color.b8)
			data.shelter.append(mask_color.r)
			data.path.append(mask_color.g)
			data.brightness.append(_luma(ground.get_pixel(x, y)))
	var average := _blur(data.brightness, data.size, 1)
	for y in range(data.size.y):
		for x in range(data.size.x):
			var index := y * data.size.x + x
			var dx := average[index + int(x + 1 < data.size.x)] - average[index - int(x > 0)]
			var dy := average[index + data.size.x * int(y + 1 < data.size.y)] - average[index - data.size.x * int(y > 0)]
			var edge := clampf(Vector2(dx, dy).length() / 40.0, 0.0, 1.0)
			var local_contrast := clampf((data.brightness[index] - average[index]) / 25.0 + 0.5, 0.0, 1.0)
			data.edges.append(edge)
			data.texture.append(local_contrast * (1.0 - 0.8 * edge))
	return data


static func _clusters(data: GroundData, rng: RandomNumberGenerator, baseline: int,
		radius_range: Vector2, reach: float, in_woods: bool) -> PackedFloat32Array:
	var result := PackedFloat32Array()
	result.resize(data.size.x * data.size.y)
	result.fill(INF)
	var points := PackedInt32Array()
	var cumulative := PackedFloat64Array()
	var total_weight := 0.0
	for index in range(result.size()):
		if data.flags[index] >= 200:
			continue
		if in_woods:
			if data.shelter[index] >= WOODS:
				points.append(index)
				total_weight += 1.0
				cumulative.append(total_weight)
		elif data.path[index] < 0.3 and data.edges[index] < 0.7:
			points.append(index)
			total_weight += pow(1.0 - data.shelter[index], 2) + 0.03
			cumulative.append(total_weight)
	if points.is_empty():
		return result
	var count := maxi(1, roundi(baseline * result.size() / BASE_PIXELS))
	for n in range(count):
		var sample := cumulative.bsearch(rng.randf() * total_weight)
		var picked := points[mini(sample, points.size() - 1)]
		@warning_ignore("integer_division")
		var center := Vector2i(picked % data.size.x, picked / data.size.x)
		var radius := rng.randf_range(radius_range.x, radius_range.y)
		var axes := radius * Vector2(rng.randf_range(0.55, 1.0), rng.randf_range(0.85, 1.25))
		var extent := Vector2i((axes * reach).ceil())
		var lower := (center - extent).max(Vector2i.ZERO)
		var upper := (center + extent + Vector2i.ONE).min(data.size)
		for y in range(lower.y, upper.y):
			for x in range(lower.x, upper.x):
				var index := y * data.size.x + x
				var dist := (Vector2(Vector2i(x, y) - center) / axes).length()
				result[index] = minf(result[index], dist)
	return result


static func _ground_stage(data: GroundData, index: int, coord: Vector2i,
		growth: Array, seed: int) -> int:
	if data.flags[index] >= 200:
		return 0
	var cluster_only := data.flags[index] >= 100
	var open := data.shelter[index] < 0.45 and data.path[index] < 0.55
	var noise := 0.35 * (_noise(coord, seed) - 0.5) + 0.25 * (_noise(_cell(coord, 4.0), seed + 13) - 0.5)
	var first: float = growth[0][index] + noise
	var second := minf(first / 1.8, minf(growth[1][index], growth[2][index]) + noise)
	var third := minf(first / 2.6, minf(growth[1][index] / 1.9, growth[3][index]) + noise)
	var dim := data.texture[index] < 0.45
	var specks := _noise(coord, seed + 19)
	if _blob(first, dim, coord, seed + 27) or (open and not cluster_only and specks < 0.004):
		return 1
	if _blob(second, dim, coord, seed + 41) or (open and not cluster_only and specks < 0.012):
		return 2
	if cluster_only:
		return 0
	# Open ground fills in nonuniform patches before the universal final stage.
	if _blob(third, dim, coord, seed + 61) or (open and _noise(_cell(coord, 8.0), seed + 17) < 0.42):
		return 3
	return 4


static func _blob(distance: float, dim: bool, coord: Vector2i, seed: int) -> bool:
	var random := _noise(coord, seed)
	if distance <= 1.0:
		return not dim or random >= 0.22
	return distance < 1.9 and random < 0.35 * (1.9 - distance) / 0.9


static func bake_caps(sprite: Image, depth: float = 4.5, seed: int = 42) -> Image:
	if not sprite or sprite.is_empty():
		return null
	var size := sprite.get_size()
	var result := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	var sorted_luma := PackedFloat32Array()
	for y in range(size.y):
		for x in range(size.x):
			var color := sprite.get_pixel(x, y)
			if color.a > 0.0:
				sorted_luma.append(_luma(color))
	sorted_luma.sort()
	var lo := _quantile(sorted_luma, 0.10)
	var hi := _quantile(sorted_luma, 0.95)
	var candidates: Array[int] = []
	var rank := PackedFloat32Array()
	rank.resize(size.x * size.y)
	for x in range(size.x):
		var depth_below := INF
		for y in range(size.y):
			var color := sprite.get_pixel(x, y)
			result.set_pixel(x, y, Color8(0, 0, 0, color.a8))
			if color.a <= 0.0:
				depth_below = INF
				continue
			var lit_rise := false
			if y >= 2 and depth_below < INF:
				var previous := sprite.get_pixel(x, y - 2)
				lit_rise = previous.a > 0.0 and _luma(color) - _luma(previous) > 28.0
			if depth_below == INF:
				depth_below = 0.0
			elif lit_rise and depth_below >= 2.0:
				depth_below = 1.0
			else:
				depth_below += 1.0
			var jitter := _noise(Vector2i(x, y), seed)
			var luma := _luma(color)
			if depth_below >= 1.0 and depth_below <= depth + jitter * 0.6 and luma >= lo:
				var index := y * size.x + x
				candidates.append(index)
				rank[index] = depth_below + 0.8 * jitter - luma / 255.0
	candidates.sort_custom(func(a: int, b: int) -> bool: return rank[a] < rank[b])
	for n in range(candidates.size()):
		var index := candidates[n]
		var x := index % size.x
		@warning_ignore("integer_division")
		var y := index / size.x
		var fraction := float(n) / candidates.size()
		var stage := 1 if fraction < 0.22 else (2 if fraction < 0.58 else 3)
		var color := sprite.get_pixel(x, y)
		result.set_pixel(x, y, Color8(stage, _tone(_luma(color), lo, hi), 0, color.a8))
	return result


static func bake_ice(still_water: Image, seed: int = 42) -> Image:
	if not still_water or still_water.is_empty():
		return null
	var size := still_water.get_size()
	var result := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	result.fill(Color.BLACK)
	var water: Array[int] = []
	var shore := PackedFloat32Array()
	shore.resize(size.x * size.y)
	for y in range(size.y):
		for x in range(size.x):
			var index := y * size.x + x
			if still_water.get_pixel(x, y).a >= 0.5:
				water.append(index)
				shore[index] = INF
	if water.is_empty():
		return result
	_distance_sweep(shore, size, 1, [Vector2i(-1, 0), Vector2i(0, -1), Vector2i(-1, -1), Vector2i(1, -1)])
	_distance_sweep(shore, size, -1, [Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1), Vector2i(-1, 1)])
	var deepest := 1.0
	var deep: Array[int] = []
	for index in water:
		deepest = maxf(deepest, shore[index])
		if shore[index] > 5.0:
			deep.append(index)

	var scores := PackedFloat32Array()
	scores.resize(shore.size())
	for index in water:
		@warning_ignore("integer_division")
		var point := Vector2i(index % size.x, index / size.x)
		scores[index] = 0.55 * shore[index] / deepest + 0.40 * _noise(_cell(point, 4.0), seed + 11) + 0.10 * _noise(point, seed + 13)
	water.sort_custom(func(a: int, b: int) -> bool: return scores[a] < scores[b])
	var cracks := _ice_cracks(size, shore, deep, seed)
	for n in range(water.size()):
		var index := water[n]
		@warning_ignore("integer_division")
		var point := Vector2i(index % size.x, index / size.x)
		var rank := float(n) / water.size()
		var drift := _drift_stage(rank)
		var diagonal := fposmod(point.x - 1.4 * point.y, 46.0)
		var glare := shore[index] > 3.0 and (diagonal < 1.5 or (diagonal >= 41.0 and diagonal < 41.8))
		var jitter := 1.2 * (_noise(_cell(point, 2.0), seed + 17) * 2.0 - 1.0)
		var distance_byte := clampi(roundi((shore[index] + jitter) / (deepest + 3.0) * 254.0) + 1, 1, 255)
		var tone := clampi(floori((_luma(still_water.get_pixelv(point)) - 50.0) / 30.0) + 1, 1, 4)
		result.set_pixelv(point, Color8(distance_byte, tone | (drift << 3) | (int(glare) << 5), cracks[index]))
	return result


static func _distance_sweep(distances: PackedFloat32Array, size: Vector2i, step: int, neighbors: Array) -> void:
	var begin := Vector2i.ZERO if step > 0 else size - Vector2i.ONE
	var end := size if step > 0 else -Vector2i.ONE
	var bounds := Rect2i(Vector2i.ZERO, size)
	for y in range(begin.y, end.y, step):
		for x in range(begin.x, end.x, step):
			var point := Vector2i(x, y)
			var index := y * size.x + x
			if distances[index] <= 0.0:
				continue
			for offset: Vector2i in neighbors:
				var diagonal := offset.x != 0 and offset.y != 0
				var cost := 1.41421356 if diagonal else 1.0
				var neighbor := point + offset
				var source := distances[neighbor.y * size.x + neighbor.x] if bounds.has_point(neighbor) else 0.0
				distances[index] = minf(distances[index], source + cost)


static func _drift_stage(rank: float) -> int:
	if rank < 0.15:
		return 1
	if rank < 0.42:
		return 2
	if rank < 0.68:
		return 3
	return 0


static func _ice_cracks(size: Vector2i, dist: PackedFloat32Array, deep: Array[int],
		seed: int) -> PackedByteArray:
	var cracks := PackedByteArray()
	cracks.resize(size.x * size.y)
	if deep.is_empty():
		return cracks
	var rng := RandomNumberGenerator.new()
	rng.seed = seed + 777
	var bounds := Rect2i(Vector2i.ZERO, size)
	for crack in range(5):
		var index := deep[rng.randi_range(0, deep.size() - 1)]
		@warning_ignore("integer_division")
		var tip := Vector2(index % size.x, index / size.x)
		var angle := rng.randf() * TAU
		var segments := rng.randi_range(12, 25)
		for segment in range(segments):
			var onset := roundi(lerpf(1.0, 255.0, float(segment) / segments))
			_mark_ice(cracks, dist, bounds, tip, onset)
			if rng.randf() < 0.12:
				var branch := tip
				var direction := Vector2.from_angle(angle + (-1.1 if rng.randf() < 0.5 else 1.1))
				for twig in range(rng.randi_range(3, 6)):
					branch += direction * Vector2(1.0, 0.5)
					_mark_ice(cracks, dist, bounds, branch, mini(onset + twig * 3, 255))
			angle += rng.randf_range(-0.6, 0.6)
			tip += Vector2.from_angle(angle) * Vector2(1.0, 0.5)
	return cracks


static func _mark_ice(cracks: PackedByteArray, dist: PackedFloat32Array, bounds: Rect2i,
		tip: Vector2, onset: int) -> void:
	var point := Vector2i(tip.round())
	if not bounds.has_point(point):
		return
	var index := point.y * bounds.size.x + point.x
	if dist[index] > 0.0 and (cracks[index] == 0 or onset < cracks[index]):
		cracks[index] = onset


static func _blur(pixels: PackedFloat32Array, size: Vector2i, radius: int) -> PackedFloat32Array:
	var result := PackedFloat32Array()
	result.resize(pixels.size())
	for y in range(size.y):
		for x in range(size.x):
			var sum := 0.0
			for row in range(y - radius, y + radius + 1):
				for col in range(x - radius, x + radius + 1):
					var point := Vector2i(col, row).clamp(Vector2i.ZERO, size - Vector2i.ONE)
					sum += pixels[point.y * size.x + point.x]
			result[y * size.x + x] = sum / pow(2 * radius + 1, 2)
	return result


static func _luma(color: Color) -> float:
	return Vector3(color.r, color.g, color.b).dot(LUMA) * 255.0


static func _quantile(sorted: PackedFloat32Array, fraction: float) -> float:
	if sorted.is_empty():
		return 0.0
	var position := (sorted.size() - 1) * fraction
	return lerpf(sorted[floori(position)], sorted[ceili(position)], fposmod(position, 1.0))


static func _tone(brightness: float, low: float, high: float) -> int:
	if high - low < 0.001:
		return 2
	return clampi(floori(inverse_lerp(low, high, brightness) * 5.0), 0, 4)


static func _cell(point: Vector2i, width: float) -> Vector2i:
	return Vector2i((Vector2(point) / width).floor())


static func _noise(point: Vector2i, seed: int) -> float:
	var h := (point.x * 374761393 + point.y * 668265263 + seed * 1442695041) & 0xffffffff
	h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
	return float(h ^ (h >> 16)) / 4294967296.0
