# tools/godot_editor/set_nearest_materials.gd
@tool
extends EditorScript
## Run in Godot Editor: File > Run (Ctrl+Shift+X)
## Permanently sets TEXTURE_FILTER_NEAREST on all BaseMaterial3D .tres/.material files under ROOT.

const ROOT := "res://assets"

func _run() -> void:
    var count := _scan(ROOT)
    print("Updated ", count, " material(s) to TEXTURE_FILTER_NEAREST.")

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
            if res is BaseMaterial3D:
                res.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
                ResourceSaver.save(res, full)
                print("[ok] ", full)
                updated += 1
        fname = dir.get_next()
    return updated
