// Draws the shield bubble and the sparkles for IFrames: small pixel-art sprites, painted once, placed on whole
// pixels as children of the sprite, one sorting order in front of it or behind it.
using System.Collections.Generic;
using UnityEngine;

public class IFramesExtras
{
    static readonly int[,] StarBig = { { 0, 0, 0, 1, 0, 0, 0 }, { 0, 0, 0, 1, 0, 0, 0 }, { 0, 0, 1, 2, 1, 0, 0 },
        { 1, 1, 2, 2, 2, 1, 1 }, { 0, 0, 1, 2, 1, 0, 0 }, { 0, 0, 0, 1, 0, 0, 0 }, { 0, 0, 0, 1, 0, 0, 0 } };
    static readonly int[,] StarSmall = { { 0, 0, 0, 0, 0 }, { 0, 0, 1, 0, 0 }, { 0, 1, 2, 1, 0 }, { 0, 0, 1, 0, 0 }, { 0, 0, 0, 0, 0 } };
    static readonly Dictionary<string, Sprite> Cache = new();

    readonly SpriteRenderer owner;
    readonly List<SpriteRenderer> pool = new();
    int used;

    public IFramesExtras(SpriteRenderer owner) => this.owner = owner;

    public void Clear()
    {
        foreach (var item in pool) item.enabled = false;
        used = 0;
    }

    // Shows a sprite with its top-left x, y px right of and below the owner sprite's top-left.
    public void Add(Sprite sprite, int x, int y, bool inFront)
    {
        if (used == pool.Count)
        {
            var go = new GameObject("IFrames extra");
            go.transform.SetParent(owner.transform, false);
            pool.Add(go.AddComponent<SpriteRenderer>());
        }
        var item = pool[used++];
        Bounds b = owner.sprite.bounds;
        float px = 1 / owner.sprite.pixelsPerUnit;
        item.sprite = sprite;
        item.transform.localPosition = new Vector3(b.min.x + x * px, b.max.y - y * px, 0);
        item.sortingLayerID = owner.sortingLayerID;
        item.sortingOrder = owner.sortingOrder + (inFront ? 1 : -1);
        item.enabled = true;
    }

    // The bubble of radius r: a (2r + 3) px square, centre pixel at (r + 1, r + 1).
    public static Sprite Bubble(int r, float pixelsPerUnit)
    {
        return Paint("bubble " + r, 2 * r + 3, pixelsPerUnit, (x, y) =>
        {
            int dx = x - r - 1, dy = y - r - 1;
            double d = System.Math.Sqrt(dx * dx + dy * dy);
            double angle = (System.Math.Atan2(dy, dx) * 180 / System.Math.PI + 360) % 360;   // 180 to 270 is the top left
            Color32 c = default;
            if (d < r - 1.5) c = new Color32(170, 230, 255, 45);              // inside
            else if (d < r - 0.5) c = new Color32(150, 220, 255, 150);        // inner ring
            else if (d < r + 0.5) c = new Color32(240, 252, 255, 235);        // outer ring
            if (System.Math.Abs(d - (r - 4)) < 0.6 && ((angle > 200 && angle < 250) || (angle > 258 && angle < 266)))
                c = new Color32(255, 255, 255, 220);                          // highlight
            return c;
        });
    }

    // A plus-shaped star, yellow with a white centre and a dark 1 px edge: 9 px square (big) or 7 px (small).
    public static Sprite Star(bool big, float pixelsPerUnit)
    {
        int[,] shape = big ? StarBig : StarSmall;
        int n = shape.GetLength(0);
        int At(int x, int y) => x >= 1 && y >= 1 && x <= n && y <= n ? shape[y - 1, x - 1] : 0;
        return Paint(big ? "big star" : "small star", n + 2, pixelsPerUnit, (x, y) =>
        {
            int v = At(x, y);
            if (v == 1) return new Color32(255, 214, 64, 255);
            if (v == 2) return new Color32(255, 255, 235, 255);
            bool edge = At(x - 1, y) > 0 || At(x + 1, y) > 0 || At(x, y - 1) > 0 || At(x, y + 1) > 0;
            return edge ? new Color32(60, 40, 20, 255) : default;
        });
    }

    // A size x size sprite from a pixel function (x right, y down), point filtered, pivot at the top-left.
    static Sprite Paint(string key, int size, float pixelsPerUnit, System.Func<int, int, Color32> pixel)
    {
        key += " " + pixelsPerUnit;
        if (Cache.TryGetValue(key, out var cached)) return cached;
        var tex = new Texture2D(size, size, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
        var pixels = new Color32[size * size];
        for (int y = 0; y < size; y++)
            for (int x = 0; x < size; x++)
                pixels[(size - 1 - y) * size + x] = pixel(x, y);       // texture rows go up
        tex.SetPixels32(pixels);
        tex.Apply();
        return Cache[key] = Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0, 1), pixelsPerUnit, 0, SpriteMeshType.FullRect);
    }
}
