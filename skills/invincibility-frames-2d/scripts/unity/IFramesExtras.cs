using System.Collections.Generic;
using UnityEngine;

/// <summary>Owns the temporary bubble and sparkle sprites.</summary>
internal sealed class IFramesExtras
{
    private readonly SpriteRenderer parent;
    private readonly SpriteRenderer[] layers = new SpriteRenderer[4];
    private readonly Dictionary<int, Sprite> art = new Dictionary<int, Sprite>();

    internal IFramesExtras(SpriteRenderer parent)
    {
        this.parent = parent;
    }

    internal void Draw(Sprite sprite, int tick, bool bubble)
    {
        Vector3 origin = sprite.bounds.center;
        if (parent.flipX)
            origin.x = -origin.x;
        if (parent.flipY)
            origin.y = -origin.y;
        float pixel = 1f / sprite.pixelsPerUnit;
        if (bubble)
        {
            int full = Mathf.FloorToInt(Mathf.Max(sprite.rect.width, sprite.rect.height) / 2f) + 3;
            float growth = Mathf.SmoothStep(0.6f, 1f, Mathf.Clamp01(tick / 7f));
            int radius = Mathf.FloorToInt(full * growth + 0.5f);
            Show(0, origin, Art(radius, true), pixel, true);
            return;
        }
        for (int index = 0; index < layers.Length; index++)
        {
            float angle = 2f * Mathf.PI * (tick / 48f + index / 4f);
            float depth = Mathf.Sin(angle);
            int reach = (tick / 6 + index) % 2 == 0 ? 4 : 3;
            Vector3 offset = new Vector3(Mathf.Floor(25f * Mathf.Cos(angle)), -Mathf.Floor(9f * depth), 0f);
            Show(index, origin + pixel * offset, Art(reach, false), pixel, depth > 0f);
        }
    }

    internal void Hide()
    {
        foreach (SpriteRenderer layer in layers)
            if (layer != null)
                layer.enabled = false;
    }

    internal void Dispose()
    {
        foreach (Sprite sprite in art.Values)
        {
            Object.Destroy(sprite.texture);
            Object.Destroy(sprite);
        }
        foreach (SpriteRenderer layer in layers)
            if (layer != null)
                Object.Destroy(layer.gameObject);
    }

    private void Show(int index, Vector3 origin, Sprite picture, float pixel, bool front)
    {
        SpriteRenderer layer = layers[index];
        if (layer == null)
        {
            GameObject child = new GameObject("I-frame overlay");
            child.transform.SetParent(parent.transform, false);
            layer = layers[index] = child.AddComponent<SpriteRenderer>();
        }
        layer.transform.localPosition = origin;
        layer.transform.localScale = new Vector3(pixel, pixel, 1f);
        layer.sortingLayerID = parent.sortingLayerID;
        layer.sortingOrder = parent.sortingOrder + (front ? 1 : -1);
        layer.sprite = picture;
        layer.color = new Color(1f, 1f, 1f, parent.color.a);
        layer.enabled = true;
    }

    private Sprite Art(int reach, bool bubble)
    {
        int key = bubble ? reach : -reach;
        if (art.TryGetValue(key, out Sprite picture))
            return picture;

        int side = 2 * reach + 1;
        Texture2D texture = new Texture2D(side, side, TextureFormat.RGBA32, false);
        texture.filterMode = FilterMode.Point;
        texture.wrapMode = TextureWrapMode.Clamp;
        Color32[] pixels = new Color32[side * side];
        for (int y = -reach; y <= reach; y++)
            for (int x = -reach; x <= reach; x++)
                pixels[(y + reach) * side + x + reach] = bubble ?
                    BubblePixel(x, -y, reach) : StarPixel(x, y, reach);
        texture.SetPixels32(pixels);
        texture.Apply(false, true);
        picture = Sprite.Create(texture, new Rect(0, 0, side, side), new Vector2(0.5f, 0.5f), 1f,
            0, SpriteMeshType.FullRect);
        art.Add(key, picture);
        return picture;
    }

    private static Color32 BubblePixel(int x, int y, int radius)
    {
        float distance = Mathf.Sqrt(x * x + y * y);
        if (distance >= radius + 0.5f)
            return new Color32();
        float angle = Mathf.Repeat(Mathf.Atan2(y, x) * Mathf.Rad2Deg, 360f);
        if (Mathf.Abs(distance - (radius - 4f)) < 0.6f &&
            ((angle > 200f && angle < 250f) || (angle > 258f && angle < 266f)))
            return new Color32(255, 255, 255, 220);
        if (distance >= radius - 0.5f)
            return new Color32(240, 252, 255, 235);
        if (distance >= radius - 1.5f)
            return new Color32(150, 220, 255, 150);
        return new Color32(170, 230, 255, 45);
    }

    private static Color32 StarPixel(int x, int y, int reach)
    {
        int major = Mathf.Max(Mathf.Abs(x), Mathf.Abs(y));
        int minor = Mathf.Min(Mathf.Abs(x), Mathf.Abs(y));
        int depth = major + 2 * minor;
        if (depth > reach)
            return new Color32();
        if (depth == reach)
            return new Color32(60, 40, 20, 255);
        if (major <= 1)
            return new Color32(255, 255, 235, 255);
        return new Color32(255, 214, 64, 255);
    }
}
