using UnityEngine;

/// <summary>
/// Keeps a 2D character visible behind trees, walls, or roofs in Unity.
/// Supports Fade, Bayer 4x4 Dither, Dithered Fade, Cutout, Silhouette, and 1px Outline.
/// Assumes Y-up Unity world coordinates where player behind occluder means player.y > occluder.y.
/// </summary>
[RequireComponent(typeof(SpriteRenderer))]
public class SeeThrough2D : MonoBehaviour
{
    public enum Mode { Fade, Dither, Cutout, Silhouette, Outline }

    [Header("Target & Detection")]
    public Mode mode = Mode.Dither;
    public Transform targetFeet;
    public SpriteRenderer targetSprite;
    public Vector2 targetSizePx = new Vector2(20f, 36f);
    public float pixelsPerUnit = 16f;
    public float easeTime = 0.2f;
    public Vector2Int coverGrid = new Vector2Int(3, 4);
    [Range(0f, 1f)] public float coverNeeded = 0.25f;

    [Header("Looks")]
    [Range(0f, 1f)] public float fadeTo = 0.4f;
    public float clearRadiusPx = 18f;
    public float softPx = 16f;
    [Range(0f, 1f)] public float keep = 0.0f; // 0.375 for Dithered Fade (6 of 16)
    public float holeRadiusPx = 22f;
    public Color silhouetteColor = new Color32(118, 214, 255, 255);
    public Color outlineColor = new Color32(250, 250, 240, 255);
    public float artScale = 1.0f;

    [Header("Materials")]
    public Material ditherMaterialTemplate;
    public Material flatColorMaterialTemplate;
    public Material outlineMaterialTemplate;

    private SpriteRenderer _sr;
    private Material _ditherMatInstance;
    private SpriteMask _mask;
    private SpriteRenderer _ghostSr;
    private Material _flatMatInstance;
    private Material _outlineMatInstance;
    private float _amount;
    private bool[] _alphaMask;
    private int _texW, _texH;

    private static readonly int TargetId = Shader.PropertyToID("_TargetPx");
    private static readonly int AmountId = Shader.PropertyToID("_Amount");
    private static readonly int ClearRadiusId = Shader.PropertyToID("_ClearRadius");
    private static readonly int SoftId = Shader.PropertyToID("_Soft");
    private static readonly int KeepId = Shader.PropertyToID("_Keep");
    private static readonly int ArtScaleId = Shader.PropertyToID("_ArtScale");
    private static readonly int ColorId = Shader.PropertyToID("_Color");

    private void Awake()
    {
        _sr = GetComponent<SpriteRenderer>();
        if (ditherMaterialTemplate != null)
            _ditherMatInstance = new Material(ditherMaterialTemplate);
        CacheAlphaMask();
    }

    private void CacheAlphaMask()
    {
        if (_sr.sprite == null || !_sr.sprite.texture.isReadable) return;
        Rect r = _sr.sprite.textureRect;
        _texW = Mathf.RoundToInt(r.width);
        _texH = Mathf.RoundToInt(r.height);
        Color[] pixels = _sr.sprite.texture.GetPixels(
            Mathf.RoundToInt(r.x), Mathf.RoundToInt(r.y), _texW, _texH);
        _alphaMask = new bool[pixels.Length];
        for (int i = 0; i < pixels.Length; i++)
            _alphaMask[i] = pixels[i].a >= 0.5f;
    }

    private void LateUpdate()
    {
        float goal = (targetFeet != null && IsBehind()) ? 1f : 0f;
        _amount = easeTime > 0f
            ? Mathf.MoveTowards(_amount, goal, Time.deltaTime / easeTime)
            : goal;

        bool on = _amount > 0f;

        Color c = _sr.color;
        c.a = (mode == Mode.Fade) ? Mathf.Lerp(1f, fadeTo, _amount) : 1f;
        _sr.color = c;

        if ((mode == Mode.Dither || mode == Mode.Cutout) && _ditherMatInstance != null)
        {
            if (_sr.sharedMaterial != _ditherMatInstance)
                _sr.sharedMaterial = _ditherMatInstance;

            Vector2 centerWorld = (Vector2)targetFeet.position + new Vector2(0f, (targetSizePx.y * 0.5f) / pixelsPerUnit);
            Vector2 centerPx = centerWorld * pixelsPerUnit;

            _ditherMatInstance.SetVector(TargetId, centerPx);
            _ditherMatInstance.SetFloat(AmountId, _amount);
            _ditherMatInstance.SetFloat(ClearRadiusId, mode == Mode.Dither ? clearRadiusPx : holeRadiusPx);
            _ditherMatInstance.SetFloat(SoftId, mode == Mode.Dither ? softPx : 0f);
            _ditherMatInstance.SetFloat(KeepId, mode == Mode.Dither ? keep : 0f);
            _ditherMatInstance.SetFloat(ArtScaleId, artScale);
        }

        UpdateGhost(on && (mode == Mode.Silhouette || mode == Mode.Outline));
    }

    public bool IsBehind()
    {
        // Unity is Y-up: player behind occluder means player feet Y > occluder base Y.
        if (targetFeet.position.y <= transform.position.y) return false;

        Vector2 sizeUnits = targetSizePx / pixelsPerUnit;
        Bounds charBounds = new Bounds(
            (Vector2)targetFeet.position + new Vector2(0f, sizeUnits.y * 0.5f),
            new Vector3(sizeUnits.x, sizeUnits.y, 1f));

        if (mode == Mode.Silhouette || mode == Mode.Outline)
            return _sr.bounds.Intersects(charBounds);

        if (_alphaMask == null) return _sr.bounds.Intersects(charBounds);

        int hidden = 0;
        int total = coverGrid.x * coverGrid.y;
        for (int ix = 0; ix < coverGrid.x; ix++)
        {
            for (int iy = 0; iy < coverGrid.y; iy++)
            {
                Vector2 offset = new Vector2(
                    ((ix + 0.5f) / coverGrid.x - 0.5f) * sizeUnits.x,
                    ((iy + 0.5f) / coverGrid.y) * sizeUnits.y);
                Vector2 sampleWorld = (Vector2)targetFeet.position + offset;
                if (IsPixelOpaqueWorld(sampleWorld))
                    hidden++;
            }
        }
        return hidden >= 1 && hidden >= coverNeeded * total;
    }

    private bool IsPixelOpaqueWorld(Vector2 worldPos)
    {
        Vector2 local = transform.InverseTransformPoint(worldPos);
        Vector2 pivot = _sr.sprite.pivot;
        int px = Mathf.FloorToInt(local.x * pixelsPerUnit + pivot.x);
        int py = Mathf.FloorToInt(local.y * pixelsPerUnit + pivot.y);
        if (px < 0 || px >= _texW || py < 0 || py >= _texH) return false;
        return _alphaMask[py * _texW + px];
    }

    private void UpdateGhost(bool on)
    {
        if (on && _mask == null)
        {
            _mask = gameObject.AddComponent<SpriteMask>();
            _mask.sprite = _sr.sprite;
            GameObject ghostObj = new GameObject("SeeThroughGhost");
            ghostObj.transform.SetParent(transform, false);
            _ghostSr = ghostObj.AddComponent<SpriteRenderer>();
            _ghostSr.maskInteraction = SpriteMaskInteraction.VisibleInsideMask;
            _ghostSr.sortingLayerID = _sr.sortingLayerID;
            _ghostSr.sortingOrder = _sr.sortingOrder + 1;
            if (flatColorMaterialTemplate != null) _flatMatInstance = new Material(flatColorMaterialTemplate);
            if (outlineMaterialTemplate != null) _outlineMatInstance = new Material(outlineMaterialTemplate);
        }

        if (_mask != null) _mask.enabled = on;
        if (_ghostSr != null) _ghostSr.enabled = on;

        if (on && _ghostSr != null && targetSprite != null)
        {
            bool isOutline = mode == Mode.Outline;
            Material mat = isOutline ? _outlineMatInstance : _flatMatInstance;
            if (mat != null)
            {
                mat.SetColor(ColorId, isOutline ? outlineColor : silhouetteColor);
                _ghostSr.sharedMaterial = mat;
            }
            _ghostSr.sprite = targetSprite.sprite;
            _ghostSr.flipX = targetSprite.flipX;
            _ghostSr.transform.position = targetSprite.transform.position;
            _ghostSr.transform.rotation = targetSprite.transform.rotation;
            _ghostSr.transform.localScale = targetSprite.transform.lossyScale;
        }
    }
}
