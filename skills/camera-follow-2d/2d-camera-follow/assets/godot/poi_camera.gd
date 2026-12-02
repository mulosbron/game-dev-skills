# Points of interest: near a chest, door, or NPC in the "camera_poi" group, the camera leans toward it.
extends Camera2D

@export var target: Node2D
@export var group := "camera_poi"
@export var pull := 0.6          # how far toward a point the camera leans at full weight; 0 turns it off
@export var near := 24.0         # full weight at this distance and closer
@export var far := 60.0          # no weight from this distance out
@export var follow_rate := 3.5   # per second; 0 snaps

func _ready() -> void:
	process_callback = CAMERA2D_PROCESS_PHYSICS
	global_position = target.global_position

func _physics_process(delta: float) -> void:
	var pos := target.global_position
	var goal := pos
	for poi in get_tree().get_nodes_in_group(group):
		var to_poi: Vector2 = poi.global_position - pos
		var weight := smoothstep(far, near, to_poi.length())
		goal += to_poi * weight * pull
	var alpha := 1.0 if follow_rate <= 0.0 else (1.0 - exp(-follow_rate * delta))
	global_position += (goal - global_position) * alpha
