extends Node2D
## A wind-blown tree or bush. The node sits where the trunk meets the ground.
## Children share one canvas: trunk, inside (the darker copy) and Clumps, one sprite each.
## Spring presets (push / period / damping): oak 2.2 / 2.2 / 0.35, bush 1.4 / 1.0 / 0.35,
## pine 3.6 / 2.8 / 0.22 with trunk_bend on.

@export_range(0.0, 8.0) var push := 2.2            ## px of lean under a full gust
@export_range(0.1, 6.0) var spring_period := 2.2   ## seconds per swing
@export_range(0.0, 1.0) var damping := 0.35        ## 1 = never swings past upright
@export_range(0.0, 1.0) var inner_stiffness := 0.35 ## how much the middle clumps move
@export var trunk_bend := false     ## pines: bend trunk rows with row_bend.gdshader
@export var tree_height := 0.0      ## px; 0 = measured from the clumps
@export var trunk: Sprite2D         ## gets the "lean" shader parameter when trunk_bend is on
@export var inside: Sprite2D        ## optional second sprite bent with the trunk
@export var clumps_node: NodePath = ^"Clumps"

var lean := 0.0
var _lean_speed := 0.0
var _clumps: Array[Sprite2D] = []
var _rest: Array[Vector2] = []
var _weight: Array[float] = []
var _height01: Array[float] = []
var _center_off: Array[Vector2] = []
var _pose_clock := 0.0


func _ready() -> void:
	var holder := get_node_or_null(clumps_node)
	if holder == null:
		push_warning("wind_tree: no Clumps node at %s" % clumps_node)
		return
	for c in holder.get_children():
		if c is Sprite2D:
			_clumps.append(c)
			_rest.append(c.position)
	_measure()


## Weight grows from inner_stiffness at the canopy center to 1 at the edge.
func _measure() -> void:
	if _clumps.is_empty():
		return
	var centers: Array[Vector2] = []
	var middle := Vector2.ZERO
	for c in _clumps:
		var p := _clump_center(c)
		_center_off.append(p - c.position)
		centers.append(p)
		middle += p
	middle /= centers.size()
	var far := 0.0
	var top := 0.0
	for p in centers:
		far = maxf(far, p.distance_to(middle))
		top = maxf(top, -p.y)
	var h := tree_height if tree_height > 0.0 else maxf(top, 1.0)
	for p in centers:
		var t := p.distance_to(middle) / far if far > 0.0 else 1.0
		_weight.append(lerpf(inner_stiffness, 1.0, t))
		_height01.append(clampf(-p.y / h, 0.0, 1.0))


## Clump center in tree-local space (the visible pixels' middle).
func _clump_center(c: Sprite2D) -> Vector2:
	var local := c.position
	if c.texture == null:
		return local
	var size := c.texture.get_size()
	var box := c.get_rect()
	var img := c.texture.get_image()
	if img != null:
		var used := img.get_used_rect()
		if used.size != Vector2i.ZERO:
			var off := box.position + Vector2(used.position) + Vector2(used.size) * 0.5
			return local + off
	return local + box.position + size * 0.5


func _process(delta: float) -> void:
	var wind := get_node_or_null(^"/root/Wind")
	if wind == null:
		return
	var foot := global_position
	var k := TAU / spring_period
	var target: float = push * wind.gust(foot)
	_lean_speed += (k * k * (target - lean) - 2.0 * damping * k * _lean_speed) * delta
	lean += _lean_speed * delta

	_pose_clock += delta
	if _pose_clock < wind.POSE_TIME:
		return
	_pose_clock = fmod(_pose_clock, wind.POSE_TIME)
	_apply_pose(wind)


func _apply_pose(wind: Node) -> void:
	var snapped_lean := roundf(lean)
	if trunk_bend:
		for s in [trunk, inside]:
			if s != null and s.material is ShaderMaterial:
				(s.material as ShaderMaterial).set_shader_parameter("lean", snapped_lean)
	for i in _clumps.size():
		var c := _clumps[i]
		var p: Vector2 = global_transform * (_rest[i] + _center_off[i])
		var w := _weight[i]
		var b: float = wind.breeze(p)
		var g: float = wind.gust(p)
		var a: float = wind.phase(p)
		var ride := lean * (_height01[i] * _height01[i] if trunk_bend else w)
		var dx := ride + w * (0.9 * b + 1.3 * g) * (0.5 - 0.5 * cos(a))
		var dy := -w * (0.75 * b + 0.5 * g) * maxf(sin(a), 0.0)
		c.position = _rest[i] + Vector2(roundf(dx), roundf(dy))
