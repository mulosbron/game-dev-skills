Shader "PixelArtTransitions/Iris"
{
    Properties
    {
        _Progress ("Progress", Range(0, 1)) = 0
        _PixelSize ("Pixel Size", Float) = 1
        _FlipY ("Flip Y (1 for bottom-left SV_POSITION)", Float) = 0
        _Center ("Center (0..1)", Vector) = (0.5, 0.5, 0, 0)
    }
    SubShader
    {
        Tags { "Queue"="Overlay" "RenderType"="Transparent" }
        Cull Off ZWrite Off ZTest Always
        Blend SrcAlpha OneMinusSrcAlpha

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            float _Progress;
            float _PixelSize;
            float _FlipY;
            float4 _Center;

            struct appdata { float4 vertex : POSITION; };
            struct v2f { float4 pos : SV_POSITION; };

            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                return o;
            }

            float2 get_frag_xy(float4 pos)
            {
                float y = (_FlipY > 0.5) ? (_ScreenParams.y - pos.y) : pos.y;
                return float2(pos.x, y);
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float2 size = _ScreenParams.xy / _PixelSize;
                float2 p = floor(get_frag_xy(i.pos) / _PixelSize) + 0.5;
                float2 c = _Center.xy * size;
                float r_max = max(max(length(c), length(c - float2(size.x, 0.0))),
                                  max(length(c - float2(0.0, size.y)), length(c - size)));
                return fixed4(0, 0, 0, (length(p - c) > (1.0 - _Progress) * r_max) ? 1.0 : 0.0);
            }
            ENDCG
        }
    }
}
