using UnityEngine;

/// <summary>Accepts damage once per fixed-tick window and displays the configured sprite effect.</summary>
[DefaultExecutionOrder(-1000)]
[RequireComponent(typeof(SpriteRenderer))]
public sealed class IFrames : MonoBehaviour
{
    public enum Look
    {
        None, Blink, SeeThrough, Fade, FlashRed, FlashWhite, Dark, Rainbow,
        Jitter, Squash, Outline, Echo, Bubble, Sparkles
    }

    public Look look = Look.Blink;
    [Min(0)] public int durationTicks = 90;
    [Min(0)] public int hitStopTicks = 4;
    [SerializeField] private Shader effectsShader;

    private static readonly int EffectId = Shader.PropertyToID("_Effect");
    private static readonly int PaintId = Shader.PropertyToID("_Paint");
    private static readonly int RadiusId = Shader.PropertyToID("_Radius");
    private static readonly int PixelsPerUnitId = Shader.PropertyToID("_PixelsPerUnit");
    private static readonly int UvBoundsId = Shader.PropertyToID("_UvBounds");
    private static readonly int SpriteCenterId = Shader.PropertyToID("_SpriteCenter");
    private static readonly int[] Jitter = { -1, 1, 0, 1, -1, 0 };
    private static readonly Color[] Rainbow =
    {
        new Color32(255, 70, 70, 255), new Color32(255, 170, 50, 255),
        new Color32(250, 230, 60, 255), new Color32(90, 220, 90, 255),
        new Color32(70, 170, 255, 255), new Color32(190, 110, 255, 255)
    };

    private static int freezeOwners;
    private static float originalTimeScale;
    private SpriteRenderer spriteRenderer;
    private Material effectMaterial;
    private Material originalMaterial;
    private Color originalColor;
    private Vector3 originalPosition;
    private Vector3 originalScale;
    private bool originallyVisible;
    private IFramesExtras extras;
    private bool holdsFreeze;
    private float freezeElapsed;
    private float tickDuration;
    private int activeDuration;
    private int releaseTick;
    public int Tick { get; private set; } = -1;

    private void Awake()
    {
        spriteRenderer = GetComponent<SpriteRenderer>();
    }

    public bool Hit()
    {
        if (Tick >= 0)
            return false;
        if (look == Look.None || durationTicks <= 0)
            return true;

        originallyVisible = spriteRenderer.enabled;
        originalColor = spriteRenderer.color;
        originalPosition = transform.localPosition;
        originalScale = transform.localScale;
        originalMaterial = spriteRenderer.sharedMaterial;

        activeDuration = durationTicks;
        releaseTick = Mathf.Clamp(hitStopTicks, 0, activeDuration);
        Tick = 0;
        if (releaseTick > 0 && (freezeOwners > 0 || Time.timeScale > 0f))
        {
            if (freezeOwners++ == 0)
                originalTimeScale = Time.timeScale;
            tickDuration = Time.fixedDeltaTime;
            freezeElapsed = 0f;
            holdsFreeze = true;
            Time.timeScale = 0f;
        }
        DrawLook();
        return true;
    }

    private void FixedUpdate()
    {
        if (!holdsFreeze)
            Advance();
    }

    private void Update()
    {
        if (!holdsFreeze)
            return;
        freezeElapsed += Time.unscaledDeltaTime;
        while (holdsFreeze && freezeElapsed >= tickDuration)
        {
            freezeElapsed -= tickDuration;
            Advance();
        }
    }

    private void Advance()
    {
        if (Tick < 0)
            return;
        Tick++;
        if (Tick >= releaseTick)
            ReleaseFreeze();
        if (Tick >= activeDuration)
            Cancel();
        else
            DrawLook();
    }

    public void Cancel()
    {
        if (Tick >= 0)
            Restore();
        Tick = -1;
        ReleaseFreeze();
        extras?.Hide();
    }

    private void Restore()
    {
        spriteRenderer.enabled = originallyVisible;
        spriteRenderer.color = originalColor;
        spriteRenderer.sharedMaterial = originalMaterial;
        transform.localPosition = originalPosition;
        transform.localScale = originalScale;
    }

    private void ReleaseFreeze()
    {
        if (!holdsFreeze)
            return;
        holdsFreeze = false;
        if (--freezeOwners == 0)
            Time.timeScale = originalTimeScale;
    }

    private void DrawLook()
    {
        Restore();
        extras?.Hide();
        Sprite sprite = spriteRenderer.sprite;
        if (sprite == null)
            return;

        bool flash = Tick / 5 % 2 == 0;
        bool blink = Tick / 4 % 2 == 0;
        switch (look)
        {
            case Look.Blink:
                spriteRenderer.enabled = originallyVisible && blink;
                break;
            case Look.SeeThrough:
                SetOpacity(0.45f);
                break;
            case Look.Fade:
                SetOpacity(0.625f + 0.375f * Mathf.Cos(2f * Mathf.PI * Tick / 15f));
                break;
            case Look.FlashRed:
                if (flash) Paint(sprite, 1, new Color32(240, 46, 46, 255));
                break;
            case Look.FlashWhite:
                if (flash) Paint(sprite, 2, new Color32(255, 255, 250, 255));
                break;
            case Look.Dark:
                if (flash) Paint(sprite, 2, new Color32(28, 22, 44, 255));
                break;
            case Look.Rainbow:
                Paint(sprite, 1, Rainbow[Tick / 3 % Rainbow.Length]);
                break;
            case Look.Jitter:
                transform.localPosition += transform.localRotation * Vector3.right *
                    (Jitter[Tick / 2 % Jitter.Length] * originalScale.x / sprite.pixelsPerUnit);
                break;
            case Look.Squash:
                ApplySquash(sprite);
                break;
            case Look.Outline:
                Paint(sprite, 3, flash ? new Color32(236, 52, 52, 255) : new Color32(255, 210, 64, 255), 1);
                break;
            case Look.Echo:
                int age = Tick % 12;
                Paint(sprite, 3, new Color(1f, 1f, 240f / 255f, Mathf.Pow(1f - age / 12f, 0.7f)), 1 + age / 2);
                break;
            case Look.Bubble:
                if (originallyVisible && (Tick < activeDuration - 24 || blink))
                    Overlay(sprite, true);
                break;
            case Look.Sparkles:
                if (originallyVisible)
                    Overlay(sprite, false);
                break;
        }
    }

    private void SetOpacity(float factor)
    {
        Color color = originalColor;
        color.a *= factor;
        spriteRenderer.color = color;
    }

    private void ApplySquash(Sprite sprite)
    {
        float phase = 2f * Mathf.Sin(2f * Mathf.PI * Tick / 20f);
        float pixels = Mathf.Sign(phase) * Mathf.Floor(Mathf.Abs(phase) + 0.5f);
        Vector3 factor = new Vector3(1f + pixels / Mathf.Max(sprite.rect.width, 1f),
            1f - pixels / Mathf.Max(sprite.rect.height, 1f), 1f);
        float bottom = spriteRenderer.flipY ? -sprite.bounds.max.y : sprite.bounds.min.y;
        float center = sprite.bounds.center.x * (spriteRenderer.flipX ? -1f : 1f);
        Vector3 anchor = new Vector3(center, bottom, 0f);
        transform.localScale = Vector3.Scale(originalScale, factor);
        transform.localPosition += transform.localRotation *
            Vector3.Scale(anchor, originalScale - transform.localScale);
    }

    private void Paint(Sprite sprite, int effect, Color color, int radius = 0)
    {
        if (effectMaterial == null)
        {
            Shader shader = effectsShader != null ? effectsShader : Shader.Find("Sprites/IFrames");
            if (shader == null)
                return;
            effectMaterial = new Material(shader);
        }

        Rect rect = sprite.rect;
        if (!sprite.packed || sprite.packingMode == SpritePackingMode.Rectangle)
            rect = sprite.textureRect;
        Texture2D texture = sprite.texture;
        Vector3 center = sprite.bounds.center;
        effectMaterial.SetInt(EffectId, effect);
        effectMaterial.SetColor(PaintId, color);
        effectMaterial.SetInt(RadiusId, radius);
        effectMaterial.SetFloat(PixelsPerUnitId, sprite.pixelsPerUnit);
        effectMaterial.SetVector(UvBoundsId, new Vector4(rect.xMin / texture.width, rect.yMin / texture.height,
            rect.xMax / texture.width, rect.yMax / texture.height));
        effectMaterial.SetVector(SpriteCenterId, new Vector4(center.x, center.y, 0f, 0f));
        spriteRenderer.sharedMaterial = effectMaterial;
    }

    private void Overlay(Sprite sprite, bool bubble)
    {
        if (extras == null)
            extras = new IFramesExtras(spriteRenderer);
        extras.Draw(sprite, Tick, bubble);
    }

    private void OnDisable()
    {
        Cancel();
    }

    private void OnDestroy()
    {
        if (effectMaterial != null)
            Destroy(effectMaterial);
        extras?.Dispose();
    }
}
