Shader "PixelArtTransitions/Diamonds"
{
    Properties
    {
        _Progress ("Progress", Range(0, 1)) = 0
        _PixelSize ("Pixel Size", Float) = 1
        _FlipY ("Flip Y (1 for bottom-left SV_POSITION)", Float) = 0
        _Tile ("Tile Size", Float) = 12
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
            float _Tile;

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
                float2 cell = floor(p / _Tile);
                float2 f = (p - cell * _Tile) / _Tile - 0.5;
                float2 cells = ceil(size / _Tile);
                float delay = (cell.x + cell.y) / max(cells.x + cells.y - 2.0, 1.0);
                return fixed4(0, 0, 0, (abs(f.x) + abs(f.y) < _Progress * 2.0 - delay) ? 1.0 : 0.0);
            }
            ENDCG
        }
    }
}
