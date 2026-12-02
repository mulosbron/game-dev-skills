extends Node2D
class_name BootSnowClumps
## Optional extra: drops 5 melting snow clumps on bare ground after leaving snow.

const CLUMP_SIZES := [3, 3, 2, 2, 1]
var _remaining_steps: int = 0
var _clumps: Array[Dictionary] = [] # {pos: Vector2, size: int, timer: float}

func on_step(world_pos: Vector2, on_snow: bool, on_tall_grass: bool) -> void:
	if on_snow:
		_remaining_steps = CLUMP_SIZES.size()
		return
	if _remaining_steps > 0 and not on_tall_grass:
		var idx := CLUMP_SIZES.size() - _remaining_steps
		var sz: int = CLUMP_SIZES[idx]
		_clumps.append({
			"pos": world_pos,
			"size": sz,
			"timer": 3.2 / float(sz + 1)
		})
		_remaining_steps -= 1
		queue_redraw()

func _process(delta: float) -> void:
	if _clumps.is_empty():
		return
	var dirty := false
	for i in range(_clumps.size() - 1, -1, -1):
		_clumps[i]["timer"] -= delta
		if _clumps[i]["timer"] <= 0.0:
			_clumps[i]["size"] -= 1
			dirty = true
			if _clumps[i]["size"] <= 0:
				_clumps.remove_at(i)
			else:
				_clumps[i]["timer"] = 3.2 / float(_clumps[i]["size"] + 1)
	if dirty:
		queue_redraw()

func _draw() -> void:
	for c in _clumps:
		var s: int = c["size"]
		draw_rect(Rect2(to_local(c["pos"]), Vector2(s, s)), Color(0.95, 0.98, 1.0))
