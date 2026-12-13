using UnityEngine;

namespace PixelWinter
{
    /// <summary>
    /// 3-depth top-down landing pixel snowfall rendered into a point-filtered overlay Texture2D.
    /// Zero flakes on frame 0; flakes enter from above, land on individual rows, rest 0.55 s,
    /// and stop spawning after their stop time.
    /// </summary>
    public class PixelSnowfall : MonoBehaviour
    {
        public Vector2Int screenSize = new Vector2Int(320, 180);
        public int seed = 42;
        public float elapsedTime = 0f;
        public bool autoAdvance = true;
        public SpriteRenderer targetOverlay;

        private struct Flake
        {
            public float speed, swayAmp, swayFreq, phase, baseX, landY, start, stop;
            public int size;
            public bool vanishes;
            public Color32 color;
        }

        private Flake[] _flakes;
        private Texture2D _tex;
        private Color32[] _clearBuf;
        private Color32[] _buf;

        private void Start()
        {
            InitFlakes();
            _tex = new Texture2D(screenSize.x, screenSize.y, TextureFormat.RGBA32, false)
            {
                filterMode = FilterMode.Point,
                wrapMode = TextureWrapMode.Clamp
            };
            _clearBuf = new Color32[screenSize.x * screenSize.y];
            _buf = new Color32[screenSize.x * screenSize.y];
            if (targetOverlay != null)
            {
                targetOverlay.sprite = Sprite.Create(
                    _tex, new Rect(0, 0, screenSize.x, screenSize.y), new Vector2(0.5f, 0.5f), 1f
                );
            }
        }

        private void InitFlakes()
        {
            var rng = new System.Random(seed + 909);
            float NextRange(float a, float b) => a + (float)rng.NextDouble() * (b - a);

            var specs = new (int count, float speed, int size, Color32 col, float stop)[]
            {
                (150, 24f, 1, new Color32(0xCD, 0xD6, 0xE8, 255), 14.5f),
                (105, 34f, 1, new Color32(0xF0, 0xF4, 0xFC, 255), 15.5f),
                (40,  48f, 2, new Color32(0xFF, 0xFF, 0xFF, 255), 16.2f)
            };

            _flakes = new Flake[295];
            int idx = 0;
            foreach (var s in specs)
            {
                for (int i = 0; i < s.count; i++)
                {
                    float spd = s.speed * NextRange(0.85f, 1.15f);
                    _flakes[idx++] = new Flake
                    {
                        speed = spd,
                        size = s.size,
                        color = s.col,
                        swayAmp = NextRange(1.5f, 4.0f),
                        swayFreq = NextRange(0.3f, 0.7f),
                        phase = NextRange(0f, Mathf.PI * 2f),
                        baseX = NextRange(0f, screenSize.x),
                        landY = NextRange(18f, Mathf.Max(19f, screenSize.y - 1f)),
                        start = NextRange(0f, 1.1f * (screenSize.y + 4f) / spd),
                        stop = s.stop + NextRange(-1.5f, 0.8f),
                        vanishes = rng.NextDouble() < (1.0 / 3.0)
                    };
                }
            }
        }

        private void Update()
        {
            if (autoAdvance) elapsedTime += Time.deltaTime;
            RenderAt(elapsedTime);
        }

        public void RenderAt(float t)
        {
            System.Array.Copy(_clearBuf, _buf, _clearBuf.Length);
            if (t > 0f)
            {
                int w = screenSize.x, h = screenSize.y;
                for (int i = 0; i < _flakes.Length; i++)
                {
                    var f = _flakes[i];
                    if (t < f.start) continue;
                    float fallTime = (f.landY + 2f) / f.speed;
                    float restTime = f.vanishes ? 0f : 0.55f;
                    float cycle = fallTime + restTime;
                    int k = Mathf.FloorToInt((t - f.start) / cycle);
                    float t0 = f.start + k * cycle;
                    if (t0 > f.stop) continue;

                    float dt = t - t0;
                    float x0 = Mathf.Repeat(f.baseX + 37f * k, w);
                    bool falling = dt < fallTime;
                    float sampleDt = falling ? dt : fallTime;
                    int px = Mathf.FloorToInt(Mathf.Repeat(
                        x0 + 4f * sampleDt + f.swayAmp * Mathf.Sin(Mathf.PI * 2f * f.swayFreq * sampleDt + f.phase), w
                    ));
                    int pyTop = falling ? Mathf.FloorToInt(-2f + f.speed * dt) : Mathf.FloorToInt(f.landY);
                    int sz = falling ? f.size : 1;

                    // Convert top-down pixel coordinate to Unity bottom-up texture y
                    for (int dy = 0; dy < sz; dy++)
                    {
                        int ty = h - 1 - (pyTop + dy);
                        if (ty < 0 || ty >= h) continue;
                        for (int dx = 0; dx < sz; dx++)
                        {
                            int tx = (px + dx) % w;
                            _buf[ty * w + tx] = f.color;
                        }
                    }
                }
            }
            _tex.SetPixels32(_buf);
            _tex.Apply(false, false);
        }
    }
}
