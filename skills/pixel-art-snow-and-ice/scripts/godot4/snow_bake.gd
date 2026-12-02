class_name SnowBake
extends RefCounted
## Load-time deterministic baker for Godot 4.x (ground snow, prop snow caps, pond ice).
## Produces nearest-filtered RGBA8 lookup Images consumed by snow.gdshader and ice.gdshader.

const BASE_AREA := 57600.0 # 320 x 180 baseline

static func hash2d(x: int, y: int, seed_val: int) -> float:
	var h: int = (x * 374761393 + y * 668265263 + seed_val * 1442695041) & 0xFFFFFFFF
	h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
	h = (h ^ (h >> 16)) & 0xFFFFFFFF
	return float(h) / 4294967296.0

static func _box_blur(src: PackedFloat32Array, w: int, h: int, radius: int) -> PackedFloat32Array:
	var tmp := PackedFloat32Array()
	tmp.resize(w * h)
	var dst := PackedFloat32Array()
	dst.resize(w * h)
	var k := float(2 * radius + 1)
	for y in range(h):
		var row := y * w
		for x in range(w):
			var acc := 0.0
			for dx in range(-radius, radius + 1):
				var sx := clampi(x + dx, 0, w - 1)
				acc += src[row + sx]
			tmp[row + x] = acc / k
	for y in range(h):
		for x in range(w):
			var acc := 0.0
			for dy in range(-radius, radius + 1):
				var sy := clampi(y + dy, 0, h - 1)
				acc += tmp[sy * w + x]
			dst[y * w + x] = acc / k
	return dst

static func _smooth_noise(w: int, h: int, radius: int, seed_val: int) -> PackedFloat32Array:
	var raw := PackedFloat32Array()
	raw.resize(w * h)
	for y in range(h):
		for x in range(w):
			raw[y * w + x] = hash2d(x, y, seed_val) - 0.5
	var sm := _box_blur(raw, w, h, radius)
	var mean := 0.0
	for v in sm:
		mean += v
	mean /= float(w * h)
	var var_acc := 0.0
	for v in sm:
		var d := v - mean
		var_acc += d * d
	var std := sqrt(var_acc / float(w * h))
	if std > 0.00001:
		for i in range(sm.size()):
			sm[i] = (sm[i] - mean) / std
	return sm

static func _percentile(vals: PackedFloat32Array, p: float) -> float:
	if vals.is_empty():
		return 0.0
	var s := vals.duplicate()
	s.sort()
	var idx := clampi(int(round(p / 100.0 * float(s.size() - 1))), 0, s.size() - 1)
	return s[idx]

static func bake_caps(sprite_img: Image, depth: float = 4.5, seed_val: int = 42) -> Image:
	## Bake 3-stage snow caps for any transparent-background prop sprite.
	var w := sprite_img.get_width()
	var h := sprite_img.get_height()
	var n := w * h
	var b_int := PackedFloat32Array()
	b_int.resize(n)
	var opaque := PackedByteArray()
	opaque.resize(n)
	var valid_b := PackedFloat32Array()

	for y in range(h):
		for x in range(w):
			var c := sprite_img.get_pixel(x, y)
			var idx := y * w + x
			var lum := 30.0 * (c.r * 255.0) + 59.0 * (c.g * 255.0) + 11.0 * (c.b * 255.0)
			b_int[idx] = lum
			if c.a > 0.5:
				opaque[idx] = 1
				valid_b.append(lum)

	var out := Image.create(w, h, false, Image.FORMAT_RGBA8)
	if valid_b.is_empty():
		return out

	var min_b := valid_b[0]
	var max_b := valid_b[0]
	for v in valid_b:
		min_b = minf(min_b, v)
		max_b = maxf(max_b, v)
	var lo := _percentile(valid_b, 10.0)
	var hi := _percentile(valid_b, 95.0)
	var bright_floor := min_b + 0.10 * (max_b - min_b)
	var noise := _smooth_noise(w, h, 1, seed_val + 501)

	var max_d := maxf(depth, 1.0)
	var elig_indices := PackedInt32Array()
	var elig_scores := PackedFloat32Array()

	for x in range(w):
		var cur_d := 999.0
		for y in range(h):
			var idx := y * w + x
			if opaque[idx] == 0:
				cur_d = 999.0
				continue
			if y == 0 or opaque[(y - 1) * w + x] == 0:
				# Preserve top outline
				cur_d = 0.0
				continue
			if y >= 2 and opaque[(y - 2) * w + x] == 1 and ((b_int[idx] - b_int[(y - 2) * w + x]) / 100.0 > 28.0):
				cur_d = 1.0
			else:
				cur_d += 1.0
			if cur_d >= 1.0 and cur_d <= minf(max_d, 6.0) and b_int[idx] >= bright_floor:
				var norm_b := clampf((b_int[idx] - min_b) / maxf(max_b - min_b, 1.0), 0.0, 1.0)
				var n01 := clampf(noise[idx] * 0.25 + 0.5, 0.0, 1.0)
				var score := 0.35 * (cur_d / max_d) + 0.25 * (1.0 - norm_b) + 0.40 * n01
				elig_indices.append(idx)
				elig_scores.append(score)

	var t1 := _percentile(elig_scores, 22.0)
	var t2 := _percentile(elig_scores, 58.0)
	var stage := PackedByteArray()
	stage.resize(n)
	for i in range(elig_indices.size()):
		var sc := elig_scores[i]
		stage[elig_indices[i]] = 1 if sc <= t1 else (2 if sc <= t2 else 3)

	var span := maxf(hi - lo, 1.0)
	for y in range(h):
		for x in range(w):
			var idx := y * w + x
			var tone := int(floor(clampf((b_int[idx] - lo) / span * 5.0, 0.0, 4.999)))
			var a := sprite_img.get_pixel(x, y).a
			out.set_pixel(x, y, Color(float(stage[idx]) / 255.0, float(tone) / 255.0, 0.0, a))
	return out

static func bake_ground(ground_img: Image, mask_img: Image = null, seed_val: int = 42) -> Image:
	## Bake 4-stage ground snow lookup map.
	## For large maps or offline asset pipelines, you can also pre-bake with tools/snow_ice_baker.py
	## and load the resulting PNG with nearest filtering.
	var w := ground_img.get_width()
	var h := ground_img.get_height()
	var n := w * h
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val

	var b_int := PackedFloat32Array()
	var b := PackedFloat32Array()
	b_int.resize(n)
	b.resize(n)
	var canopy := PackedFloat32Array()
	var path := PackedFloat32Array()
	var never := PackedByteArray()
	var clusters_only := PackedByteArray()
	canopy.resize(n)
	path.resize(n)
	never.resize(n)
	clusters_only.resize(n)

	var valid_b := PackedFloat32Array()
	var valid_b255 := PackedFloat32Array()
	for y in range(h):
		for x in range(w):
			var idx := y * w + x
			var c := ground_img.get_pixel(x, y)
			var lum := 30.0 * (c.r * 255.0) + 59.0 * (c.g * 255.0) + 11.0 * (c.b * 255.0)
			b_int[idx] = lum
			b[idx] = lum / 100.0
			if mask_img != null:
				var mc := mask_img.get_pixel(x, y)
				canopy[idx] = mc.r
				path[idx] = mc.g
				var fl := int(round(mc.b * 255.0))
				if fl >= 200:
					never[idx] = 1
				elif fl >= 100:
					clusters_only[idx] = 1
			if never[idx] == 0:
				valid_b.append(lum)
				valid_b255.append(lum / 100.0)

	var m := _box_blur(b, w, h, 1)
	var p45 := _percentile(valid_b255, 45.0)
	var raw_sh := PackedFloat32Array()
	raw_sh.resize(n)
	for i in range(n):
		var ds := clampf((p45 - b[i]) / 40.0, 0.0, 1.0)
		raw_sh[i] = canopy[i] * 0.7 + ds
	var shelter := _box_blur(raw_sh, w, h, 2)

	var sm3 := _smooth_noise(w, h, 1, seed_val + 11)
	var sm5 := _smooth_noise(w, h, 2, seed_val + 23)
	var noise := PackedFloat32Array()
	noise.resize(n)
	for i in range(n):
		noise[i] = 0.28 * sm3[i] + 0.12 * sm5[i]

	var darker := PackedByteArray()
	var open_mask := PackedByteArray()
	darker.resize(n)
	open_mask.resize(n)
	var open_w := PackedFloat32Array()
	var wood_w := PackedFloat32Array()
	open_w.resize(n)
	wood_w.resize(n)

	for y in range(h):
		for x in range(w):
			var idx := y * w + x
			var gx := (m[y * w + mini(x + 1, w - 1)] - m[y * w + maxi(x - 1, 0)]) * 0.5
			var gy := (m[mini(y + 1, h - 1) * w + x] - m[maxi(y - 1, 0) * w + x]) * 0.5
			var edge := clampf(sqrt(gx * gx + gy * gy) / 20.0, 0.0, 1.0)
			var tex := clampf((b[idx] - m[idx]) / 25.0 + 0.5, 0.0, 1.0) * (1.0 - 0.8 * edge)
			if tex < 0.45:
				darker[idx] = 1
			if never[idx] == 0 and path[idx] < 0.3 and edge < 0.7:
				open_mask[idx] = 1
				var s_inv := 1.0 - clampf(shelter[idx], 0.0, 1.0)
				open_w[idx] = s_inv * s_inv + 0.03
			if never[idx] == 0 and shelter[idx] >= 0.5:
				wood_w[idx] = 1.0

	var area_scale := float(n) / BASE_AREA
	var d1 := _seed_dist(w, h, open_w, maxi(1, int(round(55.0 * area_scale))), 0.7, 2.6, noise, rng)
	var d2 := _seed_dist(w, h, open_w, maxi(1, int(round(90.0 * area_scale))), 0.8, 2.8, noise, rng)
	var d2w := _seed_dist(w, h, wood_w, maxi(1, int(round(25.0 * area_scale))), 0.6, 1.8, noise, rng)
	var d3w := _seed_dist(w, h, wood_w, maxi(1, int(round(70.0 * area_scale))), 1.0, 3.2, noise, rng)

	var stage := PackedByteArray()
	stage.resize(n)
	var lo := _percentile(valid_b, 5.0)
	var hi := _percentile(valid_b, 97.0)
	var span := maxf(hi - lo, 1.0)

	var out := Image.create(w, h, false, Image.FORMAT_RGBA8)
	for y in range(h):
		for x in range(w):
			var idx := y * w + x
			var st := 0
			if never[idx] == 0:
				var dn3 := minf(minf(d1[idx] / 2.6, d2[idx] / 1.9), d3w[idx])
				var dn2 := minf(minf(d1[idx] / 1.8, d2[idx]), d2w[idx])
				var dn1 := d1[idx]

				var s3 := _eval_blob(dn3, 0.32, 0.15, darker[idx] == 1, x, y, seed_val + 301)
				var s2 := _eval_blob(dn2, 0.32, 0.22, darker[idx] == 1, x, y, seed_val + 201)
				var s1 := _eval_blob(dn1, 0.38, 0.22, darker[idx] == 1, x, y, seed_val + 101)

				var sp2 := open_mask[idx] == 1 and hash2d(x, y, seed_val + 402) < 0.012
				var sp1 := open_mask[idx] == 1 and hash2d(x, y, seed_val + 401) < 0.004

				if s3[0] or (shelter[idx] < 0.45 and path[idx] < 0.55):
					st = 3
				if s2[0] or sp2:
					st = 2
				if s1[0] or sp1:
					st = 1
				if s3[1] and st == 0:
					st = 4
				if s2[1] and st != 1:
					st = 3 if st == 0 else mini(st, 3)
				if s1[1] and st == 0:
					st = 2
				if st == 0 and clusters_only[idx] == 0:
					st = 4
				if clusters_only[idx] == 1 and not s1[0] and not s2[0]:
					st = 0

			var tone := int(floor(clampf((b_int[idx] - lo) / span * 5.0, 0.0, 4.999)))
			out.set_pixel(x, y, Color(float(st) / 255.0, float(tone) / 255.0, 0.0, 1.0))
	return out

static func _eval_blob(dn: float, ring_p: float, hole_p: float, is_dark: bool, x: int, y: int, s: int) -> Array[bool]:
	var core := dn <= 1.0
	var ring := dn > 1.0 and dn < 1.9 and hash2d(x, y, s) < ring_p * (1.9 - dn) / 0.9
	var hole := core and is_dark and hash2d(x, y, s + 100) < hole_p
	return [(core and not hole) or ring, hole]

static func _seed_dist(w: int, h: int, weights: PackedFloat32Array, count: int, r_min: float, r_max: float, noise: PackedFloat32Array, rng: RandomNumberGenerator) -> PackedFloat32Array:
	var n := w * h
	var dist := PackedFloat32Array()
	dist.resize(n)
	dist.fill(1e6)
	var total := 0.0
	for v in weights:
		total += v
	if total <= 0.0 or count <= 0:
		return dist

	var cdf := PackedFloat32Array()
	cdf.resize(n)
	var acc := 0.0
	for i in range(n):
		acc += weights[i]
		cdf[i] = acc

	for _k in range(count):
		var target := rng.randf() * total
		var lo := 0
		var hi := n - 1
		while lo < hi:
			var mid := (lo + hi) >> 1
			if cdf[mid] < target:
				lo = mid + 1
			else:
				hi = mid
		var sx := float(lo % w)
		var sy := float(lo / w)
		var r := rng.randf_range(r_min, r_max)
		var rx := maxf(r * rng.randf_range(0.55, 1.0), 0.25)
		var ry := maxf(r * rng.randf_range(0.85, 1.25), 0.25)
		var px := int(ceil(rx * 6.0)) + 2
		var py := int(ceil(ry * 6.0)) + 2
		for y in range(maxi(0, int(sy) - py), mini(h, int(sy) + py + 1)):
			for x in range(maxi(0, int(sx) - px), mini(w, int(sx) + px + 1)):
				var dx := (float(x) - sx) / rx
				var dy := (float(y) - sy) / ry
				var d := sqrt(dx * dx + dy * dy)
				var idx := y * w + x
				if d < dist[idx]:
					dist[idx] = d

	for i in range(n):
		dist[i] += noise[i]
	return dist
