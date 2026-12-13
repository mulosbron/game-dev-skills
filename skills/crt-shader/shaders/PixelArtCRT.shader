// One-pass CRT for pixel art (Unity URP). Mirrors render_crt() in tools/crt_shader.py.
// Render the game into a RenderTexture at native size (Point filter), then blit it with a
// material using this shader into a target 4x-6x as large. The math expects gamma-encoded
// colour in and writes gamma-encoded colour out; in a Linear project, turn sRGB off on the
// RenderTexture or convert at the boundary.
Shader "Hidden/CRT/PixelArtCRT"
{
    Properties
    {
        _MainTex ("Game (native size)", 2D) = "black" {}
        [Toggle] _Enabled ("CRT on", Float) = 1
        _Warp ("Barrel warp (x, y)", Vector) = (0.031, 0.041, 0, 0)
    }

    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" }
        Cull Off
        ZWrite Off
        ZTest Always

        Pass
        {
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma target 3.5
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            Texture2D _MainTex;
            float4 _MainTex_TexelSize;   // (1/w, 1/h, w, h)
            float4 _Warp;
            float _Enabled;

            static const float LUMA_BLUR = 0.45;
            static const float CHROMA_BLUR = 1.2;
            static const float BEAM_MIN = 0.21;
            static const float BEAM_MAX = 0.40;
            static const float BEAM_GAIN = 1.32;
            static const float MASK_PX = 2.0;
            static const float MASK_DARK = 0.62;
            static const float MASK_LIGHT = 1.22;
            static const float GLOW = 0.26;
            static const float BOOST = 1.5;
            static const float VIGNETTE = 0.22;
            static const float GAMMA_IN = 2.4;
            static const float GAMMA_OUT = 2.2;

            struct Attributes { float4 positionOS : POSITION; float2 uv : TEXCOORD0; };
            struct Varyings { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; };

            Varyings Vert(Attributes input)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                o.uv = input.uv;
                return o;
            }

            // Row 0 is the top of the picture, as in the Python reference.
            float3 FetchPx(int x, int y)
            {
                int2 size = int2(_MainTex_TexelSize.zw);
                int2 at = clamp(int2(x, y), int2(0, 0), size - 1);
                return _MainTex.Load(int3(at.x, size.y - 1 - at.y, 0)).rgb;
            }

            float3 ToYiq(float3 c)
            {
                return float3(dot(c, float3(0.299, 0.587, 0.114)),
                              dot(c, float3(0.596, -0.274, -0.322)),
                              dot(c, float3(0.211, -0.523, 0.312)));
            }

            float3 FromYiq(float3 c)
            {
                return float3(dot(c, float3(1.0, 0.956, 0.621)),
                              dot(c, float3(1.0, -0.272, -0.647)),
                              dot(c, float3(1.0, -1.106, 1.703)));
            }

            // Horizontal composite-signal blur of one game row, with a [1 2 1] luma pre-filter.
            float3 SignalAt(int row, float x)
            {
                int x0 = (int)floor(x);
                float3 tap[9];
                for (int i = 0; i < 9; i++)
                {
                    tap[i] = ToYiq(FetchPx(x0 - 4 + i, row));
                }
                float ySum = 0.0;
                float2 iqSum = float2(0.0, 0.0);
                float yWeight = 0.0;
                float cWeight = 0.0;
                for (int k = 1; k < 8; k++)
                {
                    float d = (float)(x0 - 4 + k) + 0.5 - x;
                    float wl = exp(-0.5 * d * d / (LUMA_BLUR * LUMA_BLUR));
                    float wc = exp(-0.5 * d * d / (CHROMA_BLUR * CHROMA_BLUR));
                    ySum += (0.25 * tap[k - 1].x + 0.5 * tap[k].x + 0.25 * tap[k + 1].x) * wl;
                    iqSum += tap[k].yz * wc;
                    yWeight += wl;
                    cWeight += wc;
                }
                return saturate(FromYiq(float3(ySum / yWeight, iqSum / cWeight)));
            }

            float3 Halo(float2 p)
            {
                int2 c = int2(floor(p));
                float3 total = float3(0.0, 0.0, 0.0);
                float weight = 0.0;
                for (int j = -2; j <= 2; j++)
                {
                    for (int i = -2; i <= 2; i++)
                    {
                        float2 d = float2(c + int2(i, j)) + 0.5 - p;
                        float w = exp(-0.5 * dot(d, d) / 2.56);
                        total += w * pow(FetchPx(c.x + i, c.y + j), GAMMA_IN);
                        weight += w;
                    }
                }
                return total / weight;
            }

            float4 Frag(Varyings input) : SV_Target
            {
                float2 size = _MainTex_TexelSize.zw;
                float2 top01 = float2(input.uv.x, 1.0 - input.uv.y);
                if (_Enabled < 0.5)
                {
                    int2 at = int2(floor(top01 * size));
                    return float4(FetchPx(at.x, at.y), 1.0);
                }
                float2 c = top01 * 2.0 - 1.0;
                float2 bent = c * (1.0 + c.yx * c.yx * _Warp.xy);
                float2 uv = bent * 0.5 + 0.5;
                if (any(uv < 0.0) || any(uv > 1.0))
                {
                    return float4(0.0, 0.0, 0.0, 1.0);
                }
                float2 p = uv * size;
                float y = p.y - 0.5;
                int top = (int)floor(y);
                float3 col = float3(0.0, 0.0, 0.0);
                for (int k = 0; k < 2; k++)
                {
                    float3 lin = pow(SignalAt(top + k, p.x), GAMMA_IN);
                    float3 sigma = lerp(BEAM_MIN, BEAM_MAX, pow(lin, 0.6));
                    float dist = y - (float)(top + k);
                    col += lin * exp(-0.5 * dist * dist / (sigma * sigma));
                }
                col *= BEAM_GAIN;

                uint stripe = (uint)floor(input.positionCS.x / MASK_PX) % 3u;
                float3 mask = float3(MASK_DARK, MASK_DARK, MASK_DARK);
                if (stripe == 0u) mask.r = MASK_LIGHT;
                else if (stripe == 1u) mask.g = MASK_LIGHT;
                else mask.b = MASK_LIGHT;
                col *= mask;

                col += GLOW * Halo(p);
                float r = saturate(dot(bent, bent) * 0.5);
                col *= 1.0 - VIGNETTE * pow(r, 1.5);
                return float4(pow(saturate(col * BOOST), 1.0 / GAMMA_OUT), 1.0);
            }
            ENDHLSL
        }
    }
}
