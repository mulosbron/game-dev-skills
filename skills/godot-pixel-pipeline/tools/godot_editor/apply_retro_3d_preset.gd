# tools/godot_editor/apply_retro_3d_preset.gd
@tool
extends EditorScript
## Run in Godot Editor: File > Run (Ctrl+Shift+X)
## Applies the full retro 3D StandardMaterial3D preset under ROOT:
##   - Texture Filter = Nearest
##   - Shading Mode = Per-vertex
##   - Metallic = 0.0, Roughness = 1.0, Specular = 0.0

const ROOT := "res://assets/materials"

func _run() -> void:
    var count := _scan(ROOT)
    print("Applied retro 3D preset to ", count, " StandardMaterial3D resource(s).")

func _scan(path: String) -> int:
    var updated := 0
    var dir := DirAccess.open(path)
    if dir == null:
        push_warning("Directory not found: " + path)
        return 0
    dir.list_dir_begin()
    var fname := dir.get_next()
    while fname != "":
        var full := path.path_join(fname)
        if dir.current_is_dir() and not fname.begins_with("."):
            updated += _scan(full)
        elif fname.ends_with(".tres") or fname.ends_with(".material"):
            var res := load(full)
            if res is StandardMaterial3D:
                res.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
                res.shading_mode = BaseMaterial3D.SHADING_MODE_PER_VERTEX
                res.metallic = 0.0
                res.roughness = 1.0
                res.metallic_specular = 0.0
                ResourceSaver.save(res, full)
                print("[ok] ", full)
                updated += 1
        fname = dir.get_next()
    return updated
