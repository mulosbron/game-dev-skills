Shader "PixelWinter/PixelIce"
{
    Properties
    {
        [PerRendererData] _MainTex ("Still Water Texture", 2D) = "white" {}
        _IceMap ("Baked Ice Map (Point Filter)", 2D) = "black" {}
        _Freeze ("Freeze Progress (0-1)", Range(0, 1)) = 0
        _SnowStage ("Ice Snow Drift Stage (0-3)", Int) = 0
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Cull Off
        Lighting Off
        ZWrite Off
        Blend SrcAlpha OneMinusSrcAlpha

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            struct appdata { float4 vertex : POSITION; float2 uv : TEXCOORD0; };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; };

            sampler2D _MainTex;
            sampler2D _IceMap;
            float _Freeze;
            int _SnowStage;

            static const float3 ICE_TONES[5] = {
                float3(0.259, 0.384, 0.502), // #426280
                float3(0.408, 0.565, 0.675), // #6890ac
                float3(0.573, 0.729, 0.808), // #92bace
                float3(0.745, 0.863, 0.914), // #bedce9
                float3(0.918, 0.965, 0.984)  // #eaf6fb
            };

            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                fixed4 baseCol = tex2D(_MainTex, i.uv);
                fixed4 m = tex2D(_IceMap, i.uv);
                int rByte = (int)round(m.r * 255.0);
                if (_Freeze <= 0.0 || rByte == 0)
                    return fixed4(baseCol.rgb, 0.0);

                float normDj = (float)(rByte - 1) / 254.0;
                if (normDj > _Freeze)
                    return fixed4(baseCol.rgb, 0.0);

                int gByte = (int)round(m.g * 255.0);
                int toneIdx = clamp(gByte & 7, 0, 4);
                int driftSt = (gByte >> 3) & 3;
                bool isGlare = ((gByte >> 5) & 1) == 1;
                int crackByte = (int)round(m.b * 255.0);

                float3 col = ICE_TONES[toneIdx];
                if (isGlare) col = ICE_TONES[min(toneIdx + 1, 4)];
                if (driftSt > 0 && driftSt <= _SnowStage) col = ICE_TONES[min(toneIdx + 1, 4)];
                if (_Freeze < 0.999 && (_Freeze - normDj) <= 0.04) col = ICE_TONES[4];
                if (_Freeze > 0.8 && crackByte > 0)
                {
                    float crackT = (_Freeze - 0.8) / 0.2;
                    float crackNorm = (float)(crackByte - 1) / 254.0;
                    if (crackT >= crackNorm) col = ICE_TONES[0];
                }
                return fixed4(col, baseCol.a);
            }
            ENDCG
        }
    }
}
