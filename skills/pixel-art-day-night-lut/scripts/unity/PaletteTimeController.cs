using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// Builds a cached index Texture2D (R = column 0..255, A = alpha) from a day-color Sprite
/// and drives a global _TimeOfDay float for Custom/PixelArt/PaletteTimeLUT.
/// Import source art and LUT with: Filter Mode = Point, Compression = None, Mip Maps = Off, Read/Write = On.
/// </summary>
[RequireComponent(typeof(SpriteRenderer))]
public class PaletteTimeController : MonoBehaviour
{
    private static readonly int TimeOfDayId = Shader.PropertyToID("_TimeOfDay");
    private static readonly int LutTexId = Shader.PropertyToID("_LutTex");
    private static readonly Dictionary<Texture2D, Texture2D> IndexCache = new Dictionary<Texture2D, Texture2D>();

    [Header("LUT Setup")]
    public Texture2D lutTexture;
    public Shader lutShader;

    [Header("Clock (optional — or drive Shader.SetGlobalFloat(\"_TimeOfDay\", t) externally)")]
    public bool driveGlobalClock = true;
    public float secondsPerRow = 6f;
    public float timeOfDay = 0f;

    private SpriteRenderer _sr;
    private Sprite _originalSprite;
    private Material _originalMaterial;
    private Sprite _indexedSprite;
    private Material _lutMaterial;

    private void Awake()
    {
        _sr = GetComponent<SpriteRenderer>();
        _originalSprite = _sr.sprite;
        _originalMaterial = _sr.sharedMaterial;

        if (lutTexture == null || _originalSprite == null)
            return;

        Texture2D srcTex = _originalSprite.texture;
        if (!IndexCache.TryGetValue(srcTex, out Texture2D idxTex))
        {
            idxTex = BuildIndexTexture(srcTex, lutTexture);
            IndexCache[srcTex] = idxTex;
        }

        _indexedSprite = Sprite.Create(
            idxTex,
            _originalSprite.rect,
            new Vector2(_originalSprite.pivot.x / _originalSprite.rect.width,
                        _originalSprite.pivot.y / _originalSprite.rect.height),
            _originalSprite.pixelsPerUnit,
            0,
            SpriteMeshType.FullRect
        );

        Shader sh = lutShader != null ? lutShader : Shader.Find("Custom/PixelArt/PaletteTimeLUT");
        _lutMaterial = new Material(sh);
        _lutMaterial.SetTexture(LutTexId, lutTexture);

        SetCycleEnabled(true);
    }

    private void Update()
    {
        if (!driveGlobalClock || lutTexture == null || secondsPerRow <= 0f)
            return;

        timeOfDay = Mathf.Repeat(timeOfDay + Time.deltaTime / secondsPerRow, lutTexture.height);
        Shader.SetGlobalFloat(TimeOfDayId, timeOfDay);
    }

    public void SetCycleEnabled(bool enabled)
    {
        if (_sr == null) return;
        _sr.sprite = enabled ? _indexedSprite : _originalSprite;
        _sr.sharedMaterial = enabled ? _lutMaterial : _originalMaterial;
    }

    public static Texture2D BuildIndexTexture(Texture2D art, Texture2D lut)
    {
        int entries = lut.width;
        Debug.Assert(entries <= 256, "Red channel holds at most 256 LUT columns.");

        // Row 0 is the TOP row of the PNG, which in Unity GetPixels32 is y = lut.height - 1.
        Color32[] lutPixels = lut.GetPixels32();
        int topRowOffset = (lut.height - 1) * lut.width;
        var columnOf = new Dictionary<int, int>(entries);
        var row0 = new Color32[entries];
        for (int x = 0; x < entries; x++)
        {
            Color32 c = lutPixels[topRowOffset + x];
            row0[x] = c;
            int key = (c.r << 16) | (c.g << 8) | c.b;
            if (!columnOf.ContainsKey(key))
                columnOf[key] = x;
        }

        Color32[] srcPixels = art.GetPixels32();
        Color32[] outPixels = new Color32[srcPixels.Length];
        int misses = 0;

        for (int i = 0; i < srcPixels.Length; i++)
        {
            Color32 c = srcPixels[i];
            if (c.a == 0)
            {
                outPixels[i] = new Color32(0, 0, 0, 0);
                continue;
            }
            int key = (c.r << 16) | (c.g << 8) | c.b;
            if (!columnOf.TryGetValue(key, out int col))
            {
                col = FindNearest(c, row0);
                misses++;
            }
            outPixels[i] = new Color32((byte)col, 0, 0, c.a);
        }

        if (misses > 0)
            Debug.LogWarning($"PaletteTimeController: {misses} pixels in '{art.name}' are not in row 0 of '{lut.name}'.");

        // linear = true so GPU never applies sRGB->linear to column indices
        var idx = new Texture2D(art.width, art.height, TextureFormat.RGBA32, false, true)
        {
            filterMode = FilterMode.Point,
            wrapMode = TextureWrapMode.Clamp
        };
        idx.SetPixels32(outPixels);
        idx.Apply(false, false);
        return idx;
    }

    private static int FindNearest(Color32 c, Color32[] row0)
    {
        int best = 0;
        int bestDist = int.MaxValue;
        for (int x = 0; x < row0.Length; x++)
        {
            int dr = c.r - row0[x].r;
            int dg = c.g - row0[x].g;
            int db = c.b - row0[x].b;
            int d = dr * dr + dg * dg + db * db;
            if (d < bestDist)
            {
                bestDist = d;
                best = x;
            }
        }
        return best;
    }
}
