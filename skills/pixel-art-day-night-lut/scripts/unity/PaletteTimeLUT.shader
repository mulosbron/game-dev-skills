Shader "Custom/PixelArt/PaletteTimeLUT"
{
    Properties
    {
        [PerRendererData] _MainTex ("Index Texture (R=column, A=alpha)", 2D) = "white" {}
        _LutTex ("Palette LUT (Row 0 = Day)", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)
    }

    SubShader
    {
        Tags
        {
            "Queue"="Transparent"
            "IgnoreProjector"="True"
            "RenderType"="Transparent"
            "PreviewType"="Plane"
            "CanUseSpriteAtlas"="True"
        }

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

            struct appdata_t
            {
                float4 vertex   : POSITION;
                float4 color    : COLOR;
                float2 texcoord : TEXCOORD0;
            };

            struct v2f
            {
                float4 vertex   : SV_POSITION;
                fixed4 color    : COLOR;
                float2 texcoord : TEXCOORD0;
            };

            sampler2D _MainTex;
            Texture2D _LutTex;
            float4 _LutTex_TexelSize; // x=1/w, y=1/h, z=w, w=h
            fixed4 _Color;
            float _TimeOfDay;         // Driven globally via Shader.SetGlobalFloat("_TimeOfDay", t)

            v2f vert(appdata_t IN)
            {
                v2f OUT;
                OUT.vertex = UnityObjectToClipPos(IN.vertex);
                OUT.texcoord = IN.texcoord;
                OUT.color = IN.color * _Color;
                return OUT;
            }

            fixed4 frag(v2f IN) : SV_Target
            {
                float4 idx = tex2D(_MainTex, IN.texcoord);
                int column = (int)round(idx.r * 255.0);
                int rows = (int)_LutTex_TexelSize.w;

                // GLSL-equivalent positive modulo so negative and >= rows values wrap cleanly
                float fRows = (float)rows;
                float t = _TimeOfDay - fRows * floor(_TimeOfDay / fRows);
                int a = (int)floor(t);
                int b = (a + 1) % rows;

                // Unity Texture2D.Load uses bottom-up Y (row 0 at top of PNG is y = rows - 1)
                int ya = (rows - 1) - a;
                int yb = (rows - 1) - b;

                float3 fromCol = _LutTex.Load(int3(column, ya, 0)).rgb;
                float3 toCol   = _LutTex.Load(int3(column, yb, 0)).rgb;
                float3 rgb     = lerp(fromCol, toCol, t - (float)a);

                return float4(rgb, idx.a) * IN.color;
            }
            ENDCG
        }
    }
}
