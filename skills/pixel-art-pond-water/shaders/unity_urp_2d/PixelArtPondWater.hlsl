Shader "PixelArt/LayeredPondWater2D"
{
    Properties
    {
        _DepthRowTex ("Depth/Row/Lap/Water Mask", 2D) = "black" {}
        _EdgeFlagsTex ("Edge Flags (Shallow/Contact/NearSolid/Damp)", 2D) = "black" {}
        _AlongTex ("Along Angle Tex", 2D) = "gray" {}
        _ReflectionTex ("Reflection RenderTexture", 2D) = "white" {}
        _GroundTex ("Ground Texture", 2D) = "black" {}
        _PondTexSize ("Pond Texture Size (px)", Vector) = (320, 180, 0, 0)
        _PondHeightPx ("Pond Height (px)", Float) = 60.0
        _LoopSeconds ("Loop Duration (s)", Float) = 5.0
        _SkyRow1 ("Sky Tone 3 Row", Float) = 14.0
        _SkyRow2 ("Sky Tone 4 Row", Float) = 28.0
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" "RenderPipeline"="UniversalPipeline" }
        Blend SrcAlpha OneMinusSrcAlpha
        Cull Off
        ZWrite Off

        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionHCS : SV_POSITION;
                float2 uv : TEXCOORD0;
            };

            TEXTURE2D(_DepthRowTex);    SAMPLER(sampler_DepthRowTex);
            TEXTURE2D(_EdgeFlagsTex);   SAMPLER(sampler_EdgeFlagsTex);
            TEXTURE2D(_AlongTex);       SAMPLER(sampler_AlongTex);
            TEXTURE2D(_ReflectionTex);  SAMPLER(sampler_ReflectionTex);
            TEXTURE2D(_GroundTex);      SAMPLER(sampler_GroundTex);

            float4 _PondTexSize;
            float _PondHeightPx;
            float _LoopSeconds;
            float _SkyRow1;
            float _SkyRow2;

            static const float3 PALETTE[10] = {
                float3(0.1137, 0.2275, 0.2667), // 0 #1d3a44
                float3(0.1412, 0.3137, 0.3529), // 1 #24505a
                float3(0.1804, 0.3922, 0.4078), // 2 #2e6468
                float3(0.2471, 0.5176, 0.5176), // 3 #3f8484
                float3(0.3647, 0.6235, 0.6510), // 4 #5d9fa6
                float3(0.4353, 0.7020, 0.6588), // 5 #6fb3a8
                float3(0.7686, 0.9255, 0.8863), // 6 #c4ece2
                float3(0.3529, 0.5765, 0.5176), // 7 #5a9384
                float3(0.1725, 0.2314, 0.2118), // 8 #2c3b36
                float3(0.1765, 0.3216, 0.2745)  // 9 #2d5246
            };

            float Phase(float t, float cycles)
            {
                return 6.28318530718 * cycles * t / _LoopSeconds;
            }

            float Luma255(float3 rgb)
            {
                return (0.3 * rgb.r + 0.59 * rgb.g + 0.11 * rgb.b) * 255.0;
            }

            Varyings vert(Attributes IN)
            {
                Varyings OUT;
                OUT.positionHCS = TransformObjectToHClip(IN.positionOS.xyz);
                OUT.uv = IN.uv;
                return OUT;
            }

            half4 frag(Varyings IN) : SV_Target
            {
                float2 px = floor(IN.uv * _PondTexSize.xy);
                float2 uvSnap = (px + 0.5) / _PondTexSize.xy;

                float4 dr = SAMPLE_TEXTURE2D(_DepthRowTex, sampler_DepthRowTex, uvSnap);
                float4 ef = SAMPLE_TEXTURE2D(_EdgeFlagsTex, sampler_EdgeFlagsTex, uvSnap);

                bool isWater = dr.a > 0.5;
                bool isDamp = ef.a > 0.5;

                if (!isWater)
                {
                    if (isDamp)
                    {
                        float4 g = SAMPLE_TEXTURE2D(_GroundTex, sampler_GroundTex, uvSnap);
                        return half4(g.rgb * 0.82, g.a);
                    }
                    discard;
                }

                float depth = dr.r * 32.0;
                float row = round(dr.g * _PondHeightPx);
                float lapDist = round(dr.b * 16.0);
                float along = SAMPLE_TEXTURE2D(_AlongTex, sampler_AlongTex, uvSnap).r * 400.0 - 200.0;

                bool isShallow = ef.r > 0.5;
                bool isContact = ef.g > 0.5;
                bool nearSolid = ef.b > 0.5;

                float t = _Time.y;

                // Layer 1: Depth
                int tone = (depth > 7.0) ? 1 : 2;
                if (depth < 3.0) tone = 3;

                // Layer 2: Sky light
                if (depth >= 3.0)
                {
                    if (row >= _SkyRow1) tone = 3;
                    if (row >= _SkyRow2) tone = 4;
                }

                // Layer 3: Reflections
                float amp = (row < 3.0) ? 0.0 : ((row < 30.0) ? 1.0 : 2.0);
                float dx = round(amp * sin(px.y * 0.75 - Phase(t, 2.0)));
                float2 refUv = (float2(px.x - dx, px.y) + 0.5) / _PondTexSize.xy;
                float4 refSample = SAMPLE_TEXTURE2D(_ReflectionTex, sampler_ReflectionTex, refUv);
                if (refSample.a > 0.5 && refSample.r < 0.95)
                {
                    int refTone = (int)round(refSample.r * 10.0);
                    tone = min(tone, refTone);
                }

                // Layer 4: Edges
                if (isShallow && tone >= 3) tone = 7;
                float dashVal = sin(along * 0.55 - Phase(t, 2.0)) + 0.6 * sin(along * 0.23 + 1.3 - Phase(t, 1.0));
                float ring = (sin(Phase(t, 2.0)) > 0.35) ? 3.0 : 2.0;
                if (abs(lapDist - ring) < 0.25 && dashVal > 0.55 && tone >= 2 && !nearSolid)
                {
                    tone = 5;
                }
                if (isContact && sin(px.x * 0.9 + px.y * 0.4 - Phase(t, 2.0)) > 0.3 && tone >= 1)
                {
                    tone = 5;
                }

                // Layer 5: Back bank
                int k = (int)row;
                if (k == 0)
                {
                    tone = 0;
                }
                else if (k == 1 || k == 2 || k == 3 || k == 4 || k == 6)
                {
                    float bdx = (k >= 4) ? round(sin(px.y * 0.45 - Phase(t, 2.0))) : 0.0;
                    float2 srcUv = (float2(px.x + bdx, px.y - (float)(2 * k)) + 0.5) / _PondTexSize.xy;
                    float4 srcDr = SAMPLE_TEXTURE2D(_DepthRowTex, sampler_DepthRowTex, srcUv);
                    if (srcDr.a < 0.5)
                    {
                        float3 gc = SAMPLE_TEXTURE2D(_GroundTex, sampler_GroundTex, srcUv).rgb;
                        float lum = Luma255(gc);
                        if (lum < 36.0) tone = 0;
                        else if (gc.g * 255.0 > gc.r * 255.0 + 12.0) tone = 9;
                        else tone = 8;
                    }
                }
                if (k >= 2 && k <= 5)
                {
                    float w = sin(px.x * 0.6 - Phase(t, 1.0) + (float)k * 1.7)
                            + 0.6 * sin(px.x * 0.23 + (float)k - Phase(t, 1.0));
                    if (w > 0.95 && (tone == 0 || tone == 8 || tone == 9))
                    {
                        tone = (tone == 9) ? 0 : 1;
                    }
                }

                return half4(PALETTE[clamp(tone, 0, 9)], 1.0);
            }
            ENDHLSL
        }
    }
}
