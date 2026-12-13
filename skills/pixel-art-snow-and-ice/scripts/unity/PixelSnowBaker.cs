using System;
using System.Collections.Generic;
using UnityEngine;

namespace PixelWinter
{
    /// <summary>
    /// Deterministic load-time Texture2D.GetPixels32 baker for 2D pixel art snow caps
    /// (use tools/snow_ice_baker.py for offline asset baking or extend BakeGround similarly).
    /// Always set FilterMode.Point on baked lookup textures.
    /// </summary>
    public static class PixelSnowBaker
    {
        public static float Hash2D(int x, int y, int seed)
        {
            uint h = (uint)(x * 374761393 + y * 668265263 + seed * 1442695041);
            h = (h ^ (h >> 13)) * 1274126177u;
            h = h ^ (h >> 16);
            return h / 4294967296f;
        }

        private static float Percentile(List<float> values, float p)
        {
            if (values.Count == 0) return 0f;
            var sorted = new List<float>(values);
            sorted.Sort();
            int idx = Mathf.Clamp(Mathf.RoundToInt((p / 100f) * (sorted.Count - 1)), 0, sorted.Count - 1);
            return sorted[idx];
        }

        public static Texture2D BakeCaps(Texture2D spriteTex, float depth = 4.5f, int seed = 42)
        {
            int w = spriteTex.width;
            int h = spriteTex.height;
            Color32[] pixels = spriteTex.GetPixels32();
            float[] lum = new float[w * h];
            bool[] opaque = new bool[w * h];
            var validB = new List<float>(w * h / 2);

            for (int i = 0; i < pixels.Length; i++)
            {
                Color32 c = pixels[i];
                lum[i] = 30f * c.r + 59f * c.g + 11f * c.b;
                if (c.a > 127)
                {
                    opaque[i] = true;
                    validB.Add(lum[i]);
                }
            }

            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false)
            {
                filterMode = FilterMode.Point,
                wrapMode = TextureWrapMode.Clamp
            };

            if (validB.Count == 0)
            {
                tex.SetPixels32(new Color32[w * h]);
                tex.Apply(false, false);
                return tex;
            }

            float minB = float.MaxValue, maxB = float.MinValue;
            foreach (float v in validB)
            {
                if (v < minB) minB = v;
                if (v > maxB) maxB = v;
            }

            float lo = Percentile(validB, 10f);
            float hi = Percentile(validB, 95f);
            float brightFloor = minB + 0.10f * (maxB - minB);
            float maxD = Mathf.Max(depth, 1f);

            var eligIdx = new List<int>();
            var eligScore = new List<float>();

            // Note: Unity Texture2D y=0 is bottom, so scan top-down (y = h - 1 down to 0)
            for (int x = 0; x < w; x++)
            {
                float curD = 999f;
                for (int y = h - 1; y >= 0; y--)
                {
                    int idx = y * w + x;
                    if (!opaque[idx])
                    {
                        curD = 999f;
                        continue;
                    }
                    bool aboveOpaque = (y < h - 1) && opaque[(y + 1) * w + x];
                    if (!aboveOpaque)
                    {
                        curD = 0f; // Keep top dark outline
                        continue;
                    }
                    if (y <= h - 3 && opaque[(y + 2) * w + x] && ((lum[idx] - lum[(y + 2) * w + x]) / 100f > 28f))
                        curD = 1f;
                    else
                        curD += 1f;

                    if (curD >= 1f && curD <= Mathf.Min(maxD, 6f) && lum[idx] >= brightFloor)
                    {
                        float normB = Mathf.Clamp01((lum[idx] - minB) / Mathf.Max(maxB - minB, 1f));
                        float n01 = Hash2D(x, y, seed + 501);
                        float score = 0.35f * (curD / maxD) + 0.25f * (1f - normB) + 0.40f * n01;
                        eligIdx.Add(idx);
                        eligScore.Add(score);
                    }
                }
            }

            float t1 = Percentile(eligScore, 22f);
            float t2 = Percentile(eligScore, 58f);
            byte[] stage = new byte[w * h];
            for (int i = 0; i < eligIdx.Count; i++)
            {
                float sc = eligScore[i];
                stage[eligIdx[i]] = (byte)(sc <= t1 ? 1 : (sc <= t2 ? 2 : 3));
            }

            float span = Mathf.Max(hi - lo, 1f);
            Color32[] outPx = new Color32[w * h];
            for (int i = 0; i < pixels.Length; i++)
            {
                byte tone = (byte)Mathf.FloorToInt(Mathf.Clamp((lum[i] - lo) / span * 5f, 0f, 4.999f));
                outPx[i] = new Color32(stage[i], tone, 0, pixels[i].a);
            }

            tex.SetPixels32(outPx);
            tex.Apply(false, false);
            return tex;
        }
    }
}
