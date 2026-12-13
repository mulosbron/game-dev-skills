extends Node
## Global wind field. Register as an autoload named "Wind".
##
## Gusts are bands that travel along the wind axis and repeat every LOOP seconds.
## Between gusts the field is exactly 0, so foliage rests on its original pixels.

const LOOP := 20.0          ## seconds before the gust pattern repeats
const WAVE_PERIOD := 1.54   ## seconds per clump loop
const WAVE_LENGTH := 69.0   ## px between wave crests along the wind
const POSE_TIME := 0.1      ## clumps change pose 10 times a second

## Each gust: [enter_time, speed, center_y, half_height, length, strength].
## half_height 0 makes the gust span the whole map vertically.
var gusts: Array = [
	[0.8, 62.0, 0.0, 0.0, 40.0, 1.15],
	[2.1, 62.0, 0.0, 0.0, 28.0, 0.55],
	[5.0, 52.0, 40.0, 50.0, 32.0, 0.7],
	[9.4, 58.0, 130.0, 55.0, 36.0, 0.85],
	[12.6, 50.0, 80.0, 45.0, 26.0, 0.6],
	[16.2, 55.0, 155.0, 65.0, 42.0, 0.95],
]

var time := 0.0
var enabled := true


func _process(delta: float) -> void:
	time += delta


## Position projected onto the wind direction (wind blows right and slightly down).
func along(p: Vector2) -> float:
	return p.x + 0.25 * p.y


func _strength_at(p: Vector2, spread: float) -> float:
	if not enabled:
		return 0.0
	var total := 0.0
	var along_p := along(p)
	for g in gusts:
		var speed: float = g[1]
		var path := speed * LOOP
		var d := fposmod(along_p - speed * (time - float(g[0])) + path * 0.5, path) - path * 0.5
		var width := float(g[4]) * spread
		var a := float(g[5]) * exp(-(d / width) * (d / width))
		var half_h: float = g[3]
		if half_h > 0.0:
			var tall := half_h * (1.6 if spread > 1.0 else 1.0)
			var dy := (p.y - float(g[2])) / tall
			a *= exp(-dy * dy)
		total += a
	return total


## Strong, narrow gust core: drives tree lean and wide clump loops.
func gust(p: Vector2) -> float:
	return _strength_at(p, 1.0)


## Softer, wider halo around each gust: drives the small idle loop.
func breeze(p: Vector2) -> float:
	return minf(1.6 * _strength_at(p, 2.2), 1.0)


## Loop phase from world position, so a wave runs through canopies and from tree to tree.
func phase(p: Vector2) -> float:
	return TAU * (time / WAVE_PERIOD - along(p) / WAVE_LENGTH)


## Time snapped to the pose clock; use it when sampling poses.
func pose_time() -> float:
	return floorf(time / POSE_TIME) * POSE_TIME
