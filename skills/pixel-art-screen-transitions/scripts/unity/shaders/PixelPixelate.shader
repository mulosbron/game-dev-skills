Shader "PixelArtTransitions/Pixelate"
{
    Properties
    {
        _Progress ("Progress", Range(0, 1)) = 0
        _PixelSize ("Pixel Size", Float) = 1
        _FlipY ("Flip Y (1 for bottom-left SV_POSITION)", Float) = 0

    }
    SubShader
    {
        Tags { "Queue"="Overlay" "RenderType"="Transparent" }
        Cull Off ZWrite Off ZTest Always
        Blend SrcAlpha OneMinusSrcAlpha
        GrabPass { "_TransitionScreenTex" }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            float _Progress;
            float _PixelSize;
            float _FlipY;
            sampler2D _TransitionScreenTex;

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
                float k = floor(_Progress * 6.0);
                if (k >= 5.0) return fixed4(0, 0, 0, 1);
                float2 screenPxSize = 1.0 / _ScreenParams.xy;
                float2 size = _ScreenParams.xy / _PixelSize;
                float b = exp2(k);
                float2 fragXY = get_frag_xy(i.pos);
                float2 p = floor(fragXY / _PixelSize);
                float2 src = min(floor(p / b) * b + floor(b * 0.5), size - 1.0) + 0.5;
                float2 uv = src * _PixelSize * screenPxSize;
                if (_FlipY > 0.5) uv.y = 1.0 - uv.y;
                return fixed4(tex2D(_TransitionScreenTex, uv).rgb, 1.0);
            }
            ENDCG
        }
    }
}
