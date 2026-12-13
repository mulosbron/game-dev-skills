using System;
using System.Collections.Generic;
using UnityEngine;

namespace InteractiveTallGrass
{
    /// <summary>
    /// Unity 2D port of the SpriteCook interactive tall grass system.
    /// Setup:
    ///   - Camera Transparency Sort Mode: Custom Axis (0, 1, 0)
    ///   - All tuft & player Sprite pivots: Bottom-Center (0.5, 0.0)
    ///   - SpriteRenderer.spriteSortPoint = SpriteSortPoint.Pivot
    /// </summary>
    public class TallGrassController : MonoBehaviour
    {
        [Header("Spring & Feel Zone (px, 32 px player baseline)")]
        public float feelX = 12f;
        public float feelBack = 4f;
        public float feelFront = 10f;
        public float leanPx = 7f;
        public float frontX = 9f;
        public float frontLeanPx = 2f;
        public float maxLeanPx = 8f;
        public float springHz = 2.6f;
        public float damping = 0.22f;

        [Header("Trample & Cover")]
        public float pressX = 7f;
        public float pressBack = 10f;
        public float pressTime = 0.12f;
        public float recoverTime = 0.7f;
        public float pressSquash = 0.67f;
        public float coverTime = 0.35f;
        public float coverSquash = 0.1f;

        [Header("Rustle & Sort")]
        public float shakePx = 1.3f;
        public float shakeSpeed = 55f;
        public float shakeTime = 0.35f;
        public float touchLean = 1.5f;
        public float touchCooldown = 0.7f;
        public int sortOffset = 1;
        public bool grassEnabled = true;

        public event Action<TuftState> OnTuftTouched;

        [Serializable]
        public class TuftState
        {
            public int x;
            public int y;
            public bool edge;
            public float phase;
            public float lean;
            public float vel;
            public float press;
            public float cover;
            public float touch = -9f;
            public int side;
            public Color32[][] artVariants; // [normal, dark1, dark2], flattened width*height
            public int width;
            public int height;
            public SpriteRenderer renderer;
            public string lastLookHash = "";
        }

        public readonly List<TuftState> tufts = new List<TuftState>();

        public static void ConfigureCameraYSort(Camera cam)
        {
            if (cam == null) return;
            cam.transparencySortMode = TransparencySortMode.CustomAxis;
            cam.transparencySortAxis = new Vector3(0f, 1f, 0f);
        }

        public void Step(float t, Vector2 feetPx, float dt = 1f / 60f)
        {
            if (!grassEnabled) return;
            float w = Mathf.PI * 2f * springHz;

            for (int i = 0; i < tufts.Count; i++)
            {
                TuftState f = tufts[i];
                float dx = f.x - feetPx.x;
                float dy = f.y - feetPx.y;
                float target = 0f;

                if (Mathf.Abs(dx) < feelX && dy > -feelBack && dy < feelFront)
                {
                    if (f.side == 0)
                        f.side = (dx > 0f || (dx == 0f && f.phase > 0.5f)) ? 1 : -1;

                    target = f.side * leanPx
                        * Mathf.Min(1f, (feelX - Mathf.Abs(dx)) / 6f)
                        * Mathf.Min(1f, (feelFront - Mathf.Abs(dy - 3f)) / 5f);

                    if (dy > -sortOffset && Mathf.Abs(dx) < frontX)
                        target = Mathf.Clamp(target, -frontLeanPx, frontLeanPx);

                    if (Mathf.Abs(target) > touchLean && t - f.touch > touchCooldown)
                    {
                        f.touch = t;
                        OnTuftTouched?.Invoke(f);
                    }
                    else if (Mathf.Abs(target) > touchLean)
                    {
                        f.touch = Mathf.Max(f.touch, t - 0.5f);
                    }
                }
                else
                {
                    f.side = 0;
                }

                if (Mathf.Abs(dx) < pressX && dy > -pressBack && dy <= -sortOffset && !f.edge)
                    f.press = Mathf.Min(1f, f.press + dt / pressTime);
                else
                    f.press = Mathf.Max(0f, f.press - dt / recoverTime);

                float ddy = dy + sortOffset;
                float near = 0f;
                if (ddy > 0f)
                {
                    near = Mathf.Clamp01((11f - Mathf.Abs(dx)) / 3f)
                        * Mathf.Clamp01((10f - ddy) / 3f)
                        * Mathf.Min(1f, ddy / 3f);
                }
                f.cover += Mathf.Clamp(near - f.cover, -dt / coverTime, dt / coverTime);

                float acc = w * w * (target - f.lean) - 2f * damping * w * f.vel;
                f.vel += acc * dt;
                f.lean = Mathf.Clamp(f.lean + f.vel * dt, -maxLeanPx, maxLeanPx);
            }
        }

        public static int RoundHalfUp(float x) => Mathf.FloorToInt(x + 0.5f);

        public (Color32[] pixels, int outW, int outH, int xOffset) BuildTuftImage(TuftState f, float t)
        {
            int w = f.width;
            int h = f.height;
            Color32[] baseArt = f.artVariants[0];
            if (!grassEnabled)
                return (baseArt, w, h, -(w / 2));

            float age = t - f.touch;
            float shake = age >= 0f
                ? shakePx * Mathf.Sin(age * shakeSpeed + f.phase * 6f) * Mathf.Max(0f, 1f - age / shakeTime)
                : 0f;

            Color32[] src = f.press > 0.6f ? f.artVariants[2]
                          : (f.press > 0.3f ? f.artVariants[1] : baseArt);

            float easeP = f.press * f.press * (3f - 2f * f.press);
            int nh = Mathf.Max(1, RoundHalfUp(h * (1f - pressSquash * easeP) * (1f - coverSquash * f.cover)));

            Color32[] squashed = src;
            if (nh < h)
            {
                squashed = new Color32[w * nh];
                for (int i = 0; i < nh; i++)
                {
                    int srcRow = nh == 1 ? 0 : RoundHalfUp(i * (h - 1) / (float)(nh - 1));
                    // Top-down row index i -> Unity bottom-up row (nh - 1 - i)
                    int dstY = nh - 1 - i;
                    int srcY = h - 1 - srcRow;
                    Array.Copy(src, srcY * w, squashed, dstY * w, w);
                }
            }

            float lean = f.lean + shake;
            if (Mathf.Abs(lean) < 0.5f)
                return (squashed, w, nh, -(w / 2));

            int pad = Mathf.CeilToInt(Mathf.Abs(lean)) + 1;
            int outW = w + 2 * pad;
            Color32[] output = new Color32[outW * nh];
            for (int r = 0; r < nh; r++)
            {
                float k = nh > 1 ? Mathf.Pow((float)(nh - 1 - r) / (nh - 1), 1.6f) : 0f;
                int shift = RoundHalfUp(lean * k);
                int unityY = nh - 1 - r;
                Array.Copy(squashed, unityY * w, output, unityY * outW + pad + shift, w);
            }
            return (output, outW, nh, -(w / 2) - pad);
        }
    }

    public static class WadingUtility
    {
        public const int TipShow = 2;
        public const int MaxHide = 13;
        public const int SmoothColumns = 5;
        public const int MinPiece = 12;

        /// <summary>
        /// Applies the per-column wading cut and removes 8-connected crumbs smaller than MinPiece.
        /// Pixels array is Unity bottom-up (y=0 is bottom row).
        /// </summary>
        public static Color32[] ApplyWadingCut(
            Color32[] framePixels,
            int n,
            int fx,
            int fy,
            TallGrassController grass,
            float t,
            out int[] smoothCuts)
        {
            smoothCuts = new int[n];
            Color32[] output = (Color32[])framePixels.Clone();
            if (!grass.grassEnabled)
            {
                for (int c = 0; c < n; c++) smoothCuts[c] = n;
                return output;
            }

            int ox = fx - n / 2;
            int oy = fy - n;
            bool[] cover = new bool[n * n];

            foreach (var f in grass.tufts)
            {
                if (f.y <= fy - grass.sortOffset) continue;
                var (img, iw, ih, xOff) = grass.BuildTuftImage(f, t);
                int x0 = f.x + xOff - ox;
                int y0 = f.y - ih - oy;
                for (int r = 0; r < ih; r++)
                {
                    int yy = y0 + r;
                    if (yy < 0 || yy >= n) continue;
                    int unityR = ih - 1 - r;
                    for (int c = 0; c < iw; c++)
                    {
                        int xx = x0 + c;
                        if (xx >= 0 && xx < n && img[unityR * iw + c].a > 0)
                            cover[yy * n + xx] = true;
                    }
                }
            }

            int[] cuts = new int[n];
            for (int c = 0; c < n; c++)
            {
                int cut = n;
                for (int y = 0; y < n; y++)
                {
                    if (cover[y * n + c]) { cut = y + TipShow; break; }
                }
                cuts[c] = cut;
            }

            int half = SmoothColumns / 2;
            for (int c = 0; c < n; c++)
            {
                int best = n;
                for (int k = -half; k <= half; k++)
                {
                    int j = c + k;
                    if (j < 0) j = -j - 1;
                    else if (j >= n) j = 2 * n - j - 1;
                    if (cuts[j] < best) best = cuts[j];
                }
                smoothCuts[c] = best;
            }

            int bottom = n - 1;
            for (int y = n - 1; y >= 0; y--)
            {
                int unityY = n - 1 - y;
                bool any = false;
                for (int x = 0; x < n; x++)
                {
                    if (framePixels[unityY * n + x].a > 0) { any = true; break; }
                }
                if (any) { bottom = y; break; }
            }

            int minAllowedCut = bottom + 1 - MaxHide;
            for (int c = 0; c < n; c++)
            {
                if (smoothCuts[c] < minAllowedCut) smoothCuts[c] = minAllowedCut;
                for (int y = smoothCuts[c]; y < n; y++)
                {
                    int unityY = n - 1 - y;
                    output[unityY * n + c] = new Color32(0, 0, 0, 0);
                }
            }

            // 8-connected crumb removal
            bool[] seen = new bool[n * n];
            var stack = new Stack<Vector2Int>();
            var piece = new List<Vector2Int>();

            for (int y = 0; y < n; y++)
            {
                for (int x = 0; x < n; x++)
                {
                    int unityY = n - 1 - y;
                    if (seen[y * n + x] || output[unityY * n + x].a == 0) continue;
                    stack.Clear();
                    piece.Clear();
                    stack.Push(new Vector2Int(x, y));
                    seen[y * n + x] = true;

                    while (stack.Count > 0)
                    {
                        var p = stack.Pop();
                        piece.Add(p);
                        for (int yy = p.y - 1; yy <= p.y + 1; yy++)
                        {
                            if (yy < 0 || yy >= n) continue;
                            int uyy = n - 1 - yy;
                            for (int xx = p.x - 1; xx <= p.x + 1; xx++)
                            {
                                if (xx >= 0 && xx < n && !seen[yy * n + xx] && output[uyy * n + xx].a > 0)
                                {
                                    seen[yy * n + xx] = true;
                                    stack.Push(new Vector2Int(xx, yy));
                                }
                            }
                        }
                    }

                    if (piece.Count < MinPiece)
                    {
                        foreach (var p in piece)
                            output[(n - 1 - p.y) * n + p.x] = new Color32(0, 0, 0, 0);
                    }
                }
            }

            return output;
        }
    }
}
