Shader "Custom/TallGrassPixelShear"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)
        _LeanPx ("Lean + Shake (px)", Float) = 0.0
        _HeightScale ("Squash Scale (0..1)", Range(0.1, 1.0)) = 1.0
        _TexSize ("Sprite Size (W, H px)", Vector) = (16, 18, 0, 0)
    }

    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "CanUseSpriteAtlas"="True" }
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
            fixed4 _Color;
            float _LeanPx;
            float _HeightScale;
            float4 _TexSize;

            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv;
                o.color = v.color * _Color;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float w = _TexSize.x;
                float h = _TexSize.y;

                // Squash from the base (uv.y = 0 at base, 1 at tip)
                float vSquashed = i.uv.y / max(0.05, _HeightScale);
                if (vSquashed > 1.0) return fixed4(0, 0, 0, 0);

                // Integer-snapped row shift (tip moves most, base stays pinned)
                float rowFromBase = floor(vSquashed * (h - 1.0));
                float k = pow(rowFromBase / max(1.0, h - 1.0), 1.6);
                float shiftPx = abs(_LeanPx) < 0.5 ? 0.0 : floor(_LeanPx * k + 0.5);

                float2 uv = float2(i.uv.x - shiftPx / w, vSquashed);
                if (uv.x < 0.0 || uv.x > 1.0) return fixed4(0, 0, 0, 0);

                fixed4 col = tex2D(_MainTex, uv) * i.color;
                return col;
            }
            ENDCG
        }
    }
}
