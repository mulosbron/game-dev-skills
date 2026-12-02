class_name BoidsFlock
extends RefCounted

## 2D Boids flock/school solver (Reynolds steering + pendulum goal + soft walls + oval flee).
## Reference tick rate: 60 Hz (dt = 1.0 / 60.0), y-down art pixel coordinates.

var cfg: Dictionary
var n: int = 0

var px: PackedFloat64Array
var py: PackedFloat64Array
var vx: PackedFloat64Array
var vy: PackedFloat64Array
var fx_arr: PackedFloat64Array
var fy_arr: PackedFloat64Array

var top_speed: PackedFloat64Array
var space: PackedFloat64Array
var lag: PackedFloat64Array
var wob_k: PackedInt32Array
var wob_px: PackedFloat64Array
var wob_py: PackedFloat64Array
var scared: Array[bool] = []

# Debug snapshot for agent 0
var debug_neighbors: PackedInt32Array = PackedInt32Array()
var debug_sep := Vector2.ZERO
var debug_ali := Vector2.ZERO
var debug_coh := Vector2.ZERO
var debug_goal := Vector2.ZERO
var debug_flee := Vector2.ZERO
var debug_goal_pos := Vector2.ZERO

# Internal scratchpad to avoid per-tick allocations
var _gx: float = 0.0
var _gy: float = 0.0
var _gvx: float = 0.0
var _gvy: float = 0.0
var _ox: float = 0.0
var _oy: float = 0.0


func _init(config: Dictionary, seed_val: int = 1) -> void:
	cfg = config.duplicate(true)
	n = int(cfg["count"])
	px.resize(n)
	py.resize(n)
	vx.resize(n)
	vy.resize(n)
	fx_arr.resize(n)
	fy_arr.resize(n)
	top_speed.resize(n)
	space.resize(n)
	lag.resize(n)
	wob_k.resize(n)
	wob_px.resize(n)
	wob_py.resize(n)
	scared.resize(n)

	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val

	var vmax: float = cfg["vmax"]
	var lag_l: float = cfg["lag_l"]

	for i in n:
		top_speed[i] = vmax * (0.8 + 0.4 * rng.randf())
		space[i] = 0.7 + 0.6 * rng.randf()
		lag[i] = minf(pow(rng.randf(), 1.6), 0.8) * lag_l
		wob_k[i] = rng.randi_range(2, 4)
		wob_px[i] = rng.randf() * TAU
		wob_py[i] = rng.randf() * TAU
		scared[i] = false

		_goal(i, 0.0)
		px[i] = _gx + (rng.randf() - 0.5) * 16.0
		py[i] = _gy + (rng.randf() - 0.5) * 16.0
		var ang := rng.randf() * TAU
		var spd: float = maxf(cfg["vmin"], vmax * 0.5)
		vx[i] = cos(ang) * spd
		vy[i] = sin(ang) * spd


func warmup(seconds: float = 18.0, dt: float = 1.0 / 60.0) -> float:
	var ticks := int(round(seconds / dt))
	var t := 0.0
	for _k in ticks:
		step(t, dt, false, Vector2.ZERO)
		t += dt
	return t


func _goal(i: int, t: float) -> void:
	var period: float = cfg["period"]
	var w: float = TAU / period
	var u: float = w * fposmod(t - lag[i], period)
	var c := cos(u)
	var s := sin(u)
	var wob: float = TAU * float(wob_k[i]) * fposmod(t, 12.0) / 12.0
	var a: float = cfg["a"]
	var b: float = cfg["b"]
	var c_lift: float = cfg["c"]
	var wander: float = cfg["wander"]
	_gx = cfg["cx"] + a * c + wander * sin(wob + wob_px[i])
	_gy = cfg["cy"] + b * s - c_lift * c * c + wander * sin(wob + wob_py[i])
	_gvx = -a * s * w
	_gvy = (b * c + 2.0 * c_lift * c * s) * w


func _cap(x: float, y: float, m: float) -> void:
	var l := sqrt(x * x + y * y)
	var k := m / l if l > m else 1.0
	_ox = x * k
	_oy = y * k


func _steer(i: int, dx: float, dy: float, speed: float, acc: float) -> void:
	var l := sqrt(dx * dx + dy * dy)
	var inv := 1.0 / maxf(l, 1e-9)
	_cap(dx * inv * speed - vx[i], dy * inv * speed - vy[i], acc)


func step(t: float, dt: float, has_threat: bool = false, threat: Vector2 = Vector2.ZERO) -> void:
	var r: float = cfg["radius"]
	var r2: float = r * r
	var sep_r: float = cfg["sep_radius"]
	var vmax: float = cfg["vmax"]
	var vmin: float = cfg["vmin"]
	var acc: float = cfg["acc"]
	var slack: float = cfg["slack"]
	var w_sep: float = cfg["w_sep"]
	var w_ali: float = cfg["w_ali"]
	var w_coh: float = cfg["w_coh"]
	var w_goal: float = cfg["w_goal"]
	var w_walls: float = cfg["w_walls"]
	var w_flee: float = cfg.get("w_flee", 0.0)
	var flee_r: float = cfg.get("flee_radius", 40.0)
	var margin: float = cfg["margin"]

	var has_x_min: bool = cfg.has("wall_x_min")
	var has_x_max: bool = cfg.has("wall_x_max")
	var has_y_min: bool = cfg.has("wall_y_min")
	var has_y_max: bool = cfg.has("wall_y_max")
	var wx_min: float = cfg.get("wall_x_min", 0.0)
	var wx_max: float = cfg.get("wall_x_max", 0.0)
	var wy_min: float = cfg.get("wall_y_min", 0.0)
	var wy_max: float = cfg.get("wall_y_max", 0.0)

	# Optional uniform spatial grid when scaling to 100+ agents
	var use_grid := n >= 100
	var grid := {}
	if use_grid:
		for i in n:
			var key := Vector2i(int(floor(px[i] / r)), int(floor(py[i] / r)))
			if not grid.has(key):
				grid[key] = PackedInt32Array()
			grid[key].append(i)

	debug_neighbors.clear()

	# Pass 1: compute all forces
	for i in n:
		var cnt := 0
		var avx := 0.0
		var avy := 0.0
		var mx := 0.0
		var my := 0.0
		var sx := 0.0
		var sy := 0.0
		var close := false
		scared[i] = false
		var rs := sep_r * space[i]
		var rs2 := rs * rs

		if use_grid:
			var cx_i := int(floor(px[i] / r))
			var cy_i := int(floor(py[i] / r))
			for gx_off in range(-1, 2):
				for gy_off in range(-1, 2):
					var cell_key := Vector2i(cx_i + gx_off, cy_i + gy_off)
					if not grid.has(cell_key):
						continue
					for j in grid[cell_key]:
						if j == i:
							continue
						var dx := px[i] - px[j]
						var dy := py[i] - py[j]
						var d2 := dx * dx + dy * dy
						if d2 < r2:
							cnt += 1
							avx += vx[j]
							avy += vy[j]
							mx += px[j]
							my += py[j]
							if i == 0:
								debug_neighbors.append(j)
						if d2 < rs2 and d2 > 1e-12:
							close = true
							sx += dx / d2
							sy += dy / d2
		else:
			for j in n:
				if j == i:
					continue
				var dx := px[i] - px[j]
				var dy := py[i] - py[j]
				var d2 := dx * dx + dy * dy
				if d2 < r2:
					cnt += 1
					avx += vx[j]
					avy += vy[j]
					mx += px[j]
					my += py[j]
					if i == 0:
						debug_neighbors.append(j)
				if d2 < rs2 and d2 > 1e-12:
					close = true
					sx += dx / d2
					sy += dy / d2

		var fx := 0.0
		var fy := 0.0
		var d_sep := Vector2.ZERO
		var d_ali := Vector2.ZERO
		var d_coh := Vector2.ZERO
		var d_goal := Vector2.ZERO
		var d_flee := Vector2.ZERO

		if close and w_sep > 0.0:
			_steer(i, sx, sy, vmax, acc)
			d_sep = Vector2(w_sep * _ox, w_sep * _oy)
			fx += d_sep.x
			fy += d_sep.y

		if cnt > 0:
			if w_ali > 0.0:
				_steer(i, avx, avy, vmax, acc)
				d_ali = Vector2(w_ali * _ox, w_ali * _oy)
				fx += d_ali.x
				fy += d_ali.y
			if w_coh > 0.0:
				_steer(i, mx / cnt - px[i], my / cnt - py[i], vmax, acc)
				d_coh = Vector2(w_coh * _ox, w_coh * _oy)
				fx += d_coh.x
				fy += d_coh.y

		# Pendulum goal + slack pull
		_goal(i, t)
		var gdx := _gx - px[i]
		var gdy := _gy - py[i]
		var gd := sqrt(gdx * gdx + gdy * gdy)
		var pull := maxf(gd - slack, 0.0) * 1.5 / maxf(gd, 1e-9)
		var wx := _gvx + gdx * pull
		var wy := _gvy + gdy * pull
		var wl := sqrt(wx * wx + wy * wy)
		if wl > vmax:
			wx *= vmax / wl
			wy *= vmax / wl
		_cap(wx - vx[i], wy - vy[i], acc)
		d_goal = Vector2(w_goal * _ox, w_goal * _oy)
		fx += d_goal.x
		fy += d_goal.y

		# Soft walls
		if has_x_min:
			var p_min := clampf(((wx_min + margin) - px[i]) / margin, 0.0, 3.0)
			fx += w_walls * acc * p_min
		if has_x_max:
			var p_max := clampf((px[i] - (wx_max - margin)) / margin, 0.0, 3.0)
			fx -= w_walls * acc * p_max
		if has_y_min:
			var p_ymin := clampf(((wy_min + margin) - py[i]) / margin, 0.0, 3.0)
			fy += w_walls * acc * p_ymin
		if has_y_max:
			var p_ymax := clampf((py[i] - (wy_max - margin)) / margin, 0.0, 3.0)
			fy -= w_walls * acc * p_ymax

		# Oval threat flee
		if has_threat and w_flee > 0.0:
			var tdx := px[i] - threat.x
			var tdy := py[i] - threat.y
			var oval_d := sqrt(tdx * tdx + (0.75 * tdy) * (0.75 * tdy))
			if oval_d < flee_r:
				scared[i] = true
				var tl := maxf(sqrt(tdx * tdx + tdy * tdy), 1e-9)
				_steer(i, tdx / tl, tdy / tl + 0.6, vmax * 1.5, acc)
				d_flee = Vector2(w_flee * _ox, w_flee * _oy)
				fx += d_flee.x
				fy += d_flee.y

		_cap(fx, fy, 2.0 * acc)
		fx_arr[i] = _ox
		fy_arr[i] = _oy

		if i == 0:
			debug_sep = d_sep
			debug_ali = d_ali
			debug_coh = d_coh
			debug_goal = d_goal
			debug_flee = d_flee
			debug_goal_pos = Vector2(_gx, _gy)

	# Pass 2: integrate all agents
	for i in n:
		vx[i] += fx_arr[i] * dt
		vy[i] += fy_arr[i] * dt
		var spd := sqrt(vx[i] * vx[i] + vy[i] * vy[i])
		var max_spd := top_speed[i] * (1.4 if scared[i] else 1.0)
		var clamped := clampf(spd, vmin, max_spd)
		if spd > 1e-9:
			vx[i] = vx[i] / spd * clamped
			vy[i] = vy[i] / spd * clamped
		px[i] += vx[i] * dt
		py[i] += vy[i] * dt
