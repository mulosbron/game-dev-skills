extends Node
## Supply ShaderMaterials with the matching shaders and assign their pre-baked data textures.
## Use separate material instances where different sprites need different maps.

const GROUND_SECONDS := [5.6, 7.9, 10.6, 13.6]
const PROP_SECONDS := [4.7, 9.2, 11.6]
const DRIFT_SECONDS := [11.6, 13.1, 14.4]
const COOL_SECONDS := [4.3, 5.6, 7.9, 10.6, 13.6, 15.1]
const COOL_VALUES := [0.0, 0.12, 0.38, 0.62, 0.86, 1.0]
const GROUND_WEATHER := [0.12, 0.38, 0.62, 0.86]
const PROP_WEATHER := [0.25, 0.55, 0.85]
const DRIFT_WEATHER := [0.70, 0.82, 0.93]
const Snowfall := preload("snowfall.gd")

@export var ground_materials: Array[ShaderMaterial] = []
@export var prop_materials: Array[ShaderMaterial] = []
@export var ice_materials: Array[ShaderMaterial] = []
@export var shadow_materials: Array[ShaderMaterial] = []
@export var snowfall: Snowfall
@export var autoplay := false

var elapsed := 0.0


func _ready() -> void:
	set_process(false)
	seek(0.0)
	if autoplay:
		start()


func start() -> void:
	seek(0.0)
	set_process(true)
	if snowfall:
		snowfall.start()


func _process(delta: float) -> void:
	seek(elapsed + delta)
	if elapsed >= COOL_SECONDS.back():
		set_process(false)


func seek(seconds: float) -> void:
	elapsed = maxf(0.0, seconds)
	var cool := _cool_at(elapsed)
	_apply(_stage_at(elapsed, GROUND_SECONDS), _stage_at(elapsed, PROP_SECONDS),
		_stage_at(elapsed, DRIFT_SECONDS), cool, smoothstep(6.5, 15.0, elapsed))


func set_weather(intensity: float) -> void:
	set_process(false)
	var weather := clampf(intensity, 0.0, 1.0)
	_apply(_stage_at(weather, GROUND_WEATHER), _stage_at(weather, PROP_WEATHER),
		_stage_at(weather, DRIFT_WEATHER), weather, smoothstep(0.35, 1.0, weather))


static func _stage_at(value: float, thresholds: Array) -> int:
	var stage := 0
	for threshold: float in thresholds:
		if value < threshold:
			break
		stage += 1
	return stage


static func _cool_at(seconds: float) -> float:
	for index in range(1, COOL_SECONDS.size()):
		if seconds <= COOL_SECONDS[index]:
			var portion := clampf(inverse_lerp(COOL_SECONDS[index - 1], COOL_SECONDS[index], seconds), 0.0, 1.0)
			return lerpf(COOL_VALUES[index - 1], COOL_VALUES[index], portion)
	return 1.0


func _apply(ground_stage: int, prop_stage: int, drift_stage: int, cool: float, freeze: float) -> void:
	_apply_snow(ground_materials, ground_stage, cool)
	_apply_snow(prop_materials, prop_stage, 0.8 * cool)
	for material in ice_materials:
		if material:
			material.set_shader_parameter(&"snow_stage", drift_stage)
			material.set_shader_parameter(&"freeze", freeze)
	for material in shadow_materials:
		if material:
			material.set_shader_parameter(&"cool_amount", cool)


func _apply_snow(materials: Array[ShaderMaterial], stage: int, cool: float) -> void:
	for material in materials:
		if material:
			material.set_shader_parameter(&"snow_stage", stage)
			material.set_shader_parameter(&"cool_amount", cool)
