Shader "PixelWinter/PixelSnow"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _SnowMap ("Baked Snow Map (Point Filter)", 2D) = "black" {}
        _Stage ("Current Stage (0-4)", Int) = 0
        _CoolAmount ("Winter Light Amount (0-1)", Range(0, 1)) = 0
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

            struct appdata { float4 vertex : POSITION; float2 uv : TEXCOORD0; fixed4 color : COLOR; };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; fixed4 color : COLOR; };

            sampler2D _MainTex;
            sampler2D _SnowMap;
            int _Stage;
            float _CoolAmount;

            static const float3 SNOW_TONES[5] = {
                float3(0.329, 0.376, 0.533), // #546088
                float3(0.502, 0.565, 0.729), // #8090ba
                float3(0.722, 0.776, 0.894), // #b8c6e4
                float3(0.886, 0.914, 0.969), // #e2e9f7
                float3(0.973, 0.980, 1.000)  // #f8faff
            };

            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv;
                o.color = v.color;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                fixed4 c = tex2D(_MainTex, i.uv) * i.color;
                fixed4 m = tex2D(_SnowMap, i.uv);

                float grey = c.r * 0.30 + c.g * 0.59 + c.b * 0.11;
                float3 cooled = (c.rgb * (1.0 - 0.35 * _CoolAmount) + grey * (0.35 * _CoolAmount))
                    * (1.0 + _CoolAmount * float3(-0.12, -0.05, 0.10));

                int st = (int)round(m.r * 255.0);
                if (st > 0 && st <= _Stage)
                {
                    int toneIdx = clamp((int)round(m.g * 255.0), 0, 4);
                    return fixed4(SNOW_TONES[toneIdx], c.a);
                }
                return fixed4(saturate(cooled), c.a);
            }
            ENDCG
        }
    }
}
