extends Node2D
## Ready-to-use Godot 4.6 scene controller wiring TallGrass, Wading, y-sorted Sprite2D nodes,
## and a CPUParticles2D leaf-speck rustle burst.

const TallGrass = preload("res://tall_grass.gd")
const Wading = preload("res://wading.gd")

@export var layout_path := "res://assets/layout.json"
@export var art_dir := "res://assets"

var grass: Node2D
var sorted_layer: Node2D
var player_sprite: Sprite2D
var layout: Dictionary = {}
var sheets: Dictionary = {}
var sim_time := 0.0

# Replace with your own player controller state
var player_feet := Vector2(64.0, 48.0)
var player_dir := "down"


func _ready() -> void:
	sorted_layer = Node2D.new()
	sorted_layer.y_sort_enabled = true
	add_child(sorted_layer)

	grass = TallGrass.new()
	add_child(grass)
	grass.touched.connect(_on_tuft_touched)

	var file := FileAccess.open(layout_path, FileAccess.READ)
	layout = JSON.parse_string(file.get_as_text())

	var art := []
	for k in 4:
		art.append([
			_load_img("%s/tuft_%d.png" % [art_dir, k]),
			_load_img("%s/tuft_%d_dark1.png" % [art_dir, k]),
			_load_img("%s/tuft_%d_dark2.png" % [art_dir, k]),
		])

	# One sprite per tuft, all under the y-sorted layer so characters can stand between them.
	for tuft: Dictionary in layout.tufts:
		var sprite := Sprite2D.new()
		var foot := Vector2i(tuft.x, tuft.y)
		sorted_layer.add_child(sprite)
		grass.add_tuft(foot, art[tuft.tuft], tuft.edge, tuft.phase, tuft.flip, sprite)

	for dir_name in ["down", "up", "right"]:
		sheets[dir_name] = _load_img("%s/player_walk_%s.png" % [art_dir, dir_name])

	# Added after all tufts so on a y-tie at (fy - sort_offset), the player draws in front.
	player_sprite = Sprite2D.new()
	player_sprite.centered = false
	sorted_layer.add_child(player_sprite)


func _physics_process(delta: float) -> void:
	sim_time += delta
	grass.step(sim_time, player_feet)
	grass.update_sprites(sim_time)

	var fx := int(floor(player_feet.x + 0.5))
	var fy := int(floor(player_feet.y + 0.5))
	var n: int = layout.frame
	var sheet: Image = sheets["right" if player_dir == "left" else player_dir]
	var frame := sheet.get_region(Rect2i((int(sim_time * 8) % 8) * n, 0, n, n))
	if player_dir == "left":
		frame.flip_x()

	var w: Dictionary = Wading.wade(frame, fx, fy, grass, sim_time)
	player_sprite.texture = ImageTexture.create_from_image(w.image)
	player_sprite.position = Vector2(fx, fy - grass.sort_offset)
	player_sprite.offset = Vector2(-n / 2, -n + grass.sort_offset)


func _on_tuft_touched(tuft: Dictionary) -> void:
	var burst := CPUParticles2D.new()
	burst.position = Vector2(tuft.x, tuft.y - 8)
	burst.one_shot = true
	burst.explosiveness = 0.9
	burst.amount = 5
	burst.lifetime = 0.35
	burst.direction = Vector2(tuft.side, -1.0).normalized()
	burst.spread = 45.0
	burst.initial_velocity_min = 16.0
	burst.initial_velocity_max = 32.0
	burst.gravity = Vector2(0, 70)
	burst.scale_amount_min = 1.0
	burst.scale_amount_max = 2.0
	burst.color = Color(0.68, 0.88, 0.45, 1.0)
	sorted_layer.add_child(burst)
	burst.emitting = true
	get_tree().create_timer(0.5).timeout.connect(burst.queue_free)


func _load_img(path: String) -> Image:
	var img := Image.new()
	img.load(path)
	img.convert(Image.FORMAT_RGBA8)
	return img
