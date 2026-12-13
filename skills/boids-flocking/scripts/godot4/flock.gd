extends RefCounted
## Fixed-step steering with shared neighbor snapshots and an optional spatial grid.

const Facing = preload("facing.gd")

var positions := PackedVector2Array()
var velocities := PackedVector2Array()
var scared := PackedByteArray()
var grid_threshold := 100
var config: Dictionary
var facing: Facing

var _forces := PackedVector2Array()
var _top := PackedFloat64Array()
var _spacing := PackedFloat64Array()
var _lag := PackedFloat64Array()
var _wobble_rate := PackedFloat64Array()
var _wobble_phase := PackedVector2Array()
var _indices: Array[int] = []


func _init(settings: Dictionary, seed_value := 7) -> void:
	config = settings.duplicate()
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var count := maxi(0, config.count)
	scared.resize(count)
	_forces.resize(count)
	for i in count:
		_indices.append(i)
		_lag.append(config.lag_l * minf(pow(rng.randf(), 1.6), 0.8))
		_top.append(config.vmax * rng.randf_range(0.8, 1.2))
		_spacing.append(rng.randf_range(0.7, 1.3))
		_wobble_rate.append(rng.randi_range(2, 4))
		_wobble_phase.append(Vector2(rng.randf_range(0, TAU), rng.randf_range(0, TAU)))
		var initial_goal := _goal(i, 0.0)
		positions.append(Vector2(initial_goal.x, initial_goal.y) + Vector2(
			rng.randf_range(-8.0, 8.0), rng.randf_range(-8.0, 8.0)))
		var direction := Vector2.from_angle(rng.randf_range(0.0, TAU))
		velocities.append(direction * maxf(config.vmin, config.vmax * 0.5))
	facing = Facing.new(velocities)
	facing.flip_speed = config.get("flip_vx", 6.0)
	facing.flip_hold_ticks = config.get("hold_ticks", 12)


func step(time: float, delta: float, threat: Variant = null) -> void:
	var cells := {}
	var cell_size := maxf(config.radius, config.sep_radius * 1.3)
	var grid_on := positions.size() >= grid_threshold and cell_size > 0.0
	if grid_on:
		for i in _indices:
			var cell := _cell(positions[i], cell_size)
			if not cells.has(cell):
				cells[cell] = []
			cells[cell].append(i)

	for i in _indices:
		var neighbors := _indices
		if grid_on:
			neighbors = []
			var cell := _cell(positions[i], cell_size)
			for dx in range(-1, 2):
				for dy in range(-1, 2):
					neighbors.append_array(cells.get(cell + Vector2i(dx, dy), []))
			neighbors.sort()
		_forces[i] = _acceleration(i, neighbors, time, threat)

	for i in _indices:
		var updated := velocities[i] + _forces[i] * delta
		var cap := _top[i] * (1.4 if scared[i] else 1.0)
		var speed := clampf(updated.length(), config.vmin, maxf(config.vmin, cap))
		var adjusted := (updated.normalized() if not updated.is_zero_approx() else Vector2.RIGHT) * speed
		velocities[i] = facing.limit_reversal(i, adjusted)
		positions[i] += velocities[i] * delta
	facing.step(velocities)
	if config.w_sep > 0.0:
		_resolve_contacts(config.sep_radius * 0.1)


func _resolve_contacts(spacing: float) -> void:
	if spacing <= 0.0:
		return
	for pass_index in 3:
		var before := positions.duplicate()
		var sweep := _indices.duplicate()
		sweep.sort_custom(func(i: int, j: int) -> bool:
			return i < j if before[i].x == before[j].x else before[i].x < before[j].x
		)
		var corrected := false
		for slot in sweep.size():
			var i: int = sweep[slot]
			for index in range(slot + 1, sweep.size()):
				var j: int = sweep[index]
				if before[j].x - before[i].x >= spacing:
					break
				var offset := positions[j] - positions[i]
				var distance := offset.length()
				if distance >= spacing:
					continue
				var normal := offset / distance if distance > 1e-9 else Vector2.RIGHT
				var shift := normal * (spacing - distance) * 0.5
				positions[i] -= shift
				positions[j] += shift
				corrected = true
		if not corrected:
			break


func _acceleration(i: int, neighbors: Array[int], time: float, threat: Variant) -> Vector2:
	var origin := positions[i]
	var separation := Vector2.ZERO
	var heading := Vector2.ZERO
	var middle := Vector2.ZERO
	var observed := 0
	var close := false
	var radius_squared := pow(config.radius, 2)
	var separation_squared := pow(config.sep_radius * _spacing[i], 2)
	for j in neighbors:
		if j == i:
			continue
		var difference := origin - positions[j]
		var distance_squared := difference.length_squared()
		if distance_squared < radius_squared:
			observed += 1
			heading += velocities[j]
			middle += positions[j]
		if distance_squared > 1e-9 and distance_squared < separation_squared:
			close = true
			separation += difference / distance_squared

	var force := Vector2.ZERO
	if close:
		force += _steer(i, separation, config.vmax) * float(config.w_sep)
	if observed:
		force += _steer(i, heading, config.vmax) * float(config.w_ali)
		force += _steer(i, middle / observed - origin, config.vmax) * float(config.w_coh)

	var goal := _goal(i, time)
	var target := Vector2(goal.x, goal.y) - origin
	var pull := maxf(target.length() - config.slack, 0.0) * 1.5
	var desired := (Vector2(goal.z, goal.w) + target.normalized() * pull).limit_length(config.vmax)
	force += (desired - velocities[i]).limit_length(config.acc) * float(config.w_goal)
	force += Vector2(
		_wall_push(origin.x, config.wall_x_min, config.wall_x_max),
		_wall_push(origin.y, config.wall_y_min, config.wall_y_max)
	) * (float(config.w_walls) * config.acc)

	scared[i] = 0
	if threat is Vector2 and config.w_flee > 0.0:
		var escape := origin - Vector2(threat)
		if (escape * Vector2(1.0, 0.75)).length() < config.flee_radius:
			scared[i] = 1
			force += _steer(i, escape.normalized() + Vector2(0.0, 0.6), config.vmax * 1.5) * float(config.w_flee)
	return force.limit_length(2.0 * config.acc)


func _goal(index: int, time: float) -> Vector4:
	var rate := TAU / float(config.period)
	var angle := fposmod(time - _lag[index], config.period) * rate
	var swing := cos(angle)
	var rise := sin(angle)
	var wobble := _wobble_rate[index] * TAU * fposmod(time, 12.0) / 12.0
	var position := Vector2(
		config.cx + config.a * swing,
		config.cy + config.b * rise - config.c * swing * swing
	)
	position += Vector2(sin(wobble + _wobble_phase[index].x), sin(wobble + _wobble_phase[index].y)) * float(config.wander)
	return Vector4(position.x, position.y, -config.a * rise * rate,
		(config.b * swing + 2.0 * config.c * swing * rise) * rate)


func _steer(index: int, direction: Vector2, speed: float) -> Vector2:
	return (direction.normalized() * speed - velocities[index]).limit_length(config.acc)


func _wall_push(value: float, low: float, high: float) -> float:
	var margin := maxf(config.margin, 0.001)
	return clampf((low + margin - value) / margin, 0.0, 3.0) - clampf((value - high + margin) / margin, 0.0, 3.0)


static func _cell(point: Vector2, size: float) -> Vector2i:
	return Vector2i((point / size).floor())
