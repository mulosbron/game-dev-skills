# atlas_texture_helper.gd — Slice an AtlasTexture region from a packed sprite sheet
class_name AtlasTextureHelper
extends RefCounted

static func slice_region(sheet_path: String, region: Rect2) -> AtlasTexture:
    var atlas := AtlasTexture.new()
    atlas.atlas = load(sheet_path)
    atlas.region = region
    return atlas
