extends Node
class_name WinterController
## Drives ground stages, foliage stages, winter cooling light, pond freeze,
## blue shadow multiply tint, and snowfall on uneven SpriteCook timings.

@export var ground: CanvasItem
@export var foliage: Array[CanvasItem] = []
@export var ice: CanvasItem
@export var shadows: CanvasItem
@export var snowfall: PixelSnowfall

@export var auto_advance: bool = true
@export var thaw: float = 1.0  # 1.0 = full winter progression, 0.0 = summer
var t: float = 0.0

const SNOW_TONES := [
	Vector3(0.329, 0.376, 0.533), # #546088
	Vector3(0.502, 0.565, 0.729), # #8090ba
	Vector3(0.722, 0.776, 0.894), # #b8c6e4
	Vector3(0.886, 0.914, 0.969), # #e2e9f7
	Vector3(0.973, 0.980, 1.000), # #f8faff
]

const ICE_TONES := [
	Vector3(0.259, 0.384, 0.502), # #426280
	Vector3(0.408, 0.565, 0.675), # #6890ac
	Vector3(0.573, 0.729, 0.808), # #92bace
	Vector3(0.745, 0.863, 0.914), # #bedce9
	Vector3(0.918, 0.965, 0.984), # #eaf6fb
]

const SUMMER_SHADOW := Vector3(0.56, 0.62, 0.74)
const WINTER_SHADOW := Vector3(0.66, 0.74, 0.92)

func _process(delta: float) -> void:
	if auto_advance:
		t += delta
	apply_at_time(t)

static func stage_at(times: Array[float], cur_t: float) -> int:
	var count := 0
	for ts in times:
		if cur_t >= ts:
			count += 1
	return count

static func interp(cur_t: float, xs: Array[float], ys: Array[float]) -> float:
	if cur_t <= xs[0]:
		return ys[0]
	for i in range(xs.size() - 1):
		if cur_t <= xs[i + 1]:
			var u := (cur_t - xs[i]) / maxf(xs[i + 1] - xs[i], 0.0001)
			return lerpf(ys[i], ys[i + 1], u)
	return ys[ys.size() - 1]

func apply_at_time(cur_t: float) -> void:
	# Uneven stage timings (ground and foliage switch in 1 frame, never on a shared beat)
	var ground_stage := stage_at([5.6, 7.9, 10.6, 13.6], cur_t)
	var foliage_stage := stage_at([4.7, 9.2, 11.6], cur_t)
	var ice_snow := stage_at([11.6, 13.1, 14.4], cur_t)

	var winter := interp(cur_t, [4.3, 5.6, 7.9, 10.6, 13.6, 15.1], [0.0, 0.12, 0.38, 0.62, 0.86, 1.0]) * thaw
	var freeze := smoothstep(0.0, 1.0, (cur_t - 6.5) / 8.5) * thaw

	if ground and ground.material is ShaderMaterial:
		var gm := ground.material as ShaderMaterial
		gm.set_shader_parameter("stage", ground_stage if thaw > 0.0 else 0)
		gm.set_shader_parameter("cool_amount", winter)

	for s in foliage:
		if s and s.material is ShaderMaterial:
			var sm := s.material as ShaderMaterial
			sm.set_shader_parameter("stage", foliage_stage if thaw > 0.0 else 0)
			sm.set_shader_parameter("cool_amount", winter * 0.8)

	if ice and ice.material is ShaderMaterial:
		var im := ice.material as ShaderMaterial
		im.set_shader_parameter("freeze", freeze)
		im.set_shader_parameter("snow_stage", ice_snow if thaw > 0.0 else 0)

	if shadows and shadows.material is ShaderMaterial:
		(shadows.material as ShaderMaterial).set_shader_parameter(
			"shade", SUMMER_SHADOW.lerp(WINTER_SHADOW, winter)
		)

	if snowfall:
		snowfall.t = cur_t
