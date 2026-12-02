// Invincibility frames: after a hit, the sprite can't be hurt for 1.5 s and shows it.
// Put this on the object with the SpriteRenderer (a child of the player, so jitter and squash don't move the
// collider), set Fixed Timestep to 1/60 (Project Settings > Time), and call Hit() when something hurts the player:
//     if (iframes.Hit()) health -= 1;
using System;
using UnityEngine;

[DefaultExecutionOrder(-1000)]           // count first, so a hit later in the same tick sees the new count
[RequireComponent(typeof(SpriteRenderer))]
public class IFrames : MonoBehaviour
{
    public enum Look { None, Blink, FlashRed, FlashWhite, Dark, SeeThrough, Fade, Jitter, Rainbow, Outline, Bubble, Sparkles, Echo, Squash }

    public Look look = Look.Blink;       // None turns i-frames off: every hit lands
    public int durationTicks = 90;       // 1.5 s at 60 ticks a second
    public int hitStopTicks = 4;         // the game freezes this long at the hit (0 = no freeze)
    public Shader shader;                // IFrames.shader, used by the looks that change pixels

    public int K { get; private set; } = -1;   // ticks since the hit, -1 when the player can be hurt
    public bool IsInvincible => K >= 0;

    const int Off = 0, Tint = 1, Fill = 2, Ring = 3;
    static readonly int[] JitterPx = { -1, 1, 0, 1, -1, 0 };
    static readonly Color32[] Rainbow = { new(255, 70, 70, 255), new(255, 170, 50, 255), new(250, 230, 60, 255),
        new(90, 220, 90, 255), new(70, 170, 255, 255), new(190, 110, 255, 255) };

    SpriteRenderer sr;
    Material material;
    IFramesExtras extras;
    bool savedEnabled, frozen;
    Color savedColor;
    Vector3 savedPosition, savedScale;
    Material savedMaterial;
    float savedTimeScale, frozenClock;
    int hitFrame;

    void Awake()
    {
        sr = GetComponent<SpriteRenderer>();
        material = new Material(shader ? shader : Shader.Find("IFrames/Sprite"));
        extras = new IFramesExtras(sr);
    }

    // Returns true when the hit counts. During the window it returns false and the timer keeps running.
    public bool Hit()
    {
        if (IsInvincible) return false;
        if (look == Look.None || durationTicks <= 0) return true;
        savedEnabled = sr.enabled;
        savedColor = sr.color;
        savedPosition = transform.localPosition;
        savedScale = transform.localScale;
        savedMaterial = sr.sharedMaterial;
        K = 0;
        if (hitStopTicks > 0)
        {
            frozen = true;
            frozenClock = 0;
            hitFrame = Time.frameCount;
            savedTimeScale = Time.timeScale;
            Time.timeScale = 0;
        }
        Show();
        return true;
    }

    void FixedUpdate()
    {
        if (IsInvincible && !frozen) Step();
    }

    // FixedUpdate stops while the time scale is 0, so the ticks of the hit stop are counted here in real time.
    void Update()
    {
        if (!frozen || Time.frameCount == hitFrame) return;
        for (frozenClock += Time.unscaledDeltaTime; frozen && frozenClock > Time.fixedDeltaTime * 0.999f; frozenClock -= Time.fixedDeltaTime)
            Step();
    }

    void Step()
    {
        K++;
        if (frozen && K >= hitStopTicks)
        {
            frozen = false;
            Time.timeScale = savedTimeScale;
        }
        if (K >= durationTicks) K = -1;
        Show();
    }

    // Puts the sprite back as it was, then applies the look for tick K.
    void Show()
    {
        sr.enabled = savedEnabled;
        sr.color = savedColor;
        transform.localPosition = savedPosition;
        transform.localScale = savedScale;
        sr.sharedMaterial = savedMaterial;
        extras.Clear();
        if (IsInvincible) Apply();
    }

    void Apply()
    {
        Sprite sprite = sr.sprite;
        int w = (int)sprite.rect.width, h = (int)sprite.rect.height;
        float px = 1 / sprite.pixelsPerUnit;
        bool flash = K / 5 % 2 == 0;
        Color color = savedColor;
        switch (look)
        {
            case Look.Blink:
                sr.enabled = savedEnabled && K / 4 % 2 == 0;
                break;
            case Look.FlashRed:
                Shade(flash ? Tint : Off, new Color32(240, 46, 46, 255));
                break;
            case Look.FlashWhite:
                Shade(flash ? Fill : Off, new Color32(255, 255, 250, 255));
                break;
            case Look.Dark:
                Shade(flash ? Fill : Off, new Color32(28, 22, 44, 255));
                break;
            case Look.SeeThrough:
                color.a *= 0.45f;
                sr.color = color;
                break;
            case Look.Fade:                  // 4 pulses a second, from 100% down to 25%
                color.a *= 0.25f + 0.75f * (0.5f + 0.5f * Mathf.Cos(2 * Mathf.PI * K / 15f));
                sr.color = color;
                break;
            case Look.Jitter:
                transform.localPosition = savedPosition + Vector3.right * JitterPx[K / 2 % 6] * px * savedScale.x;
                break;
            case Look.Rainbow:
                Shade(Tint, Rainbow[K / 3 % 6]);
                break;
            case Look.Outline:
                Shade(Ring, flash ? new Color32(236, 52, 52, 255) : new Color32(255, 210, 64, 255));
                break;
            case Look.Echo:                  // a new ring every 12 ticks, moving out 1 px every 2 ticks
                int age = K % 12;
                Shade(Ring, new Color(1, 1, 240 / 255f, Mathf.Pow(1 - age / 12f, 0.7f)), 1 + age / 2);
                break;
            case Look.Squash:                // s px wider and s px shorter, 3 bounces a second
                int s = (int)Math.Round(2 * Math.Sin(2 * Math.PI * K / 20), MidpointRounding.AwayFromZero);
                transform.localScale = Vector3.Scale(savedScale, new Vector3((w + s) / (float)w, (h - s) / (float)h, 1));
                float feet = sprite.bounds.min.y;        // keep the feet on the ground
                transform.localPosition = savedPosition + Vector3.up * feet * (savedScale.y - transform.localScale.y);
                break;
            case Look.Bubble:
                int big = Mathf.Max(w, h) / 2 + 3;
                float grow = Mathf.SmoothStep(0, 1, K / 7f);
                int r = (int)Math.Round(big * (0.6 + 0.4 * grow), MidpointRounding.AwayFromZero);
                if (K < durationTicks - 24 || K / 4 % 2 == 0)              // blinks in the last 0.4 s
                    extras.Add(IFramesExtras.Bubble(r, sprite.pixelsPerUnit), w / 2 - r - 1, h + 1 - big - r - 1, true);
                break;
            case Look.Sparkles:              // 4 stars on a 25 x 9 px ellipse, one lap per 0.8 s
                for (int j = 0; j < 4; j++)
                {
                    double angle = 2 * Math.PI * K / 48 + j * Math.PI / 2;
                    int x = (int)Math.Floor(w / 2.0 + 25 * Math.Cos(angle));
                    int y = (int)Math.Floor(h / 2.0 + 9 * Math.Sin(angle));
                    Sprite star = IFramesExtras.Star((K / 6 + j) % 2 == 0, sprite.pixelsPerUnit);
                    int half = (int)star.rect.width / 2;
                    extras.Add(star, x - half, y - half, Math.Sin(angle) > 0);
                }
                break;
        }
    }

    void Shade(int mode, Color color, int ring = 1)
    {
        Sprite sprite = sr.sprite;
        Rect uv = sprite.textureRect;
        Vector2 size = new(sprite.texture.width, sprite.texture.height);
        material.SetFloat("_Mode", mode);
        material.SetColor("_IColor", color);
        material.SetFloat("_Ring", ring);
        material.SetVector("_Center", sprite.bounds.center);
        material.SetVector("_Frame", new Vector4(uv.x / size.x, uv.y / size.y, uv.width / size.x, uv.height / size.y));
        material.SetFloat("_PixelSize", 1 / sprite.pixelsPerUnit);
        material.SetVector("_Mirror", new Vector4(sr.flipX ? -1 : 1, sr.flipY ? -1 : 1));
        sr.sharedMaterial = material;
    }
}
