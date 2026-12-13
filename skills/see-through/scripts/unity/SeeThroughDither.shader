Shader "Custom/2D/SeeThroughDither"
{
    Properties
    {
        _MainTex ("Sprite Texture", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)
        _PixelsPerUnit ("Pixels Per Unit", Float) = 16.0
        _TargetPx ("Target Center (World Px)", Vector) = (0,0,0,0)
        _Amount ("Amount", Range(0,1)) = 0.0
        _ClearRadius ("Clear Radius (Px)", Float) = 18.0
        _Soft ("Soft Band (Px)", Float) = 16.0
        _Keep ("Keep Floor", Range(0,1)) = 0.0
        _ArtScale ("Art Scale", Float) = 1.0
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "CanUseSpriteAtlas"="True" }
        Cull Off Lighting Off ZWrite Off
        Blend SrcAlpha OneMinusSrcAlpha

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            struct appdata { float4 vertex : POSITION; float2 uv : TEXCOORD0; fixed4 color : COLOR; };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; fixed4 color : COLOR; float2 worldPx : TEXCOORD1; };

            sampler2D _MainTex;
            fixed4 _Color;
            float _PixelsPerUnit;
            float4 _TargetPx;
            float _Amount, _ClearRadius, _Soft, _Keep, _ArtScale;

            static const float BAYER[16] = {
                 0.0,  8.0,  2.0, 10.0,
                12.0,  4.0, 14.0,  6.0,
                 3.0, 11.0,  1.0,  9.0,
                15.0,  7.0, 13.0,  5.0
            };

            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv;
                o.color = v.color * _Color;
                float4 worldPos = mul(unity_ObjectToWorld, v.vertex);
                o.worldPx = worldPos.xy * _PixelsPerUnit;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                fixed4 col = tex2D(_MainTex, i.uv) * i.color;
                float reach = (_ClearRadius + _Soft) * _Amount;
                if (reach > 0.0)
                {
                    float scale = max(_ArtScale, 0.0001);
                    float2 cell = floor(i.worldPx / scale);
                    float d = distance(cell + 0.5, _TargetPx.xy / scale);
                    float solid = _Soft > 0.0 ? saturate((d - reach) / _Soft + 1.0) : step(reach, d);
                    solid = max(solid, _Keep);
                    int cx = (int)fmod(fmod(cell.x, 4.0) + 4.0, 4.0);
                    int cy = (int)fmod(fmod(cell.y, 4.0) + 4.0, 4.0);
                    float threshold = (BAYER[cy * 4 + cx] + 0.5) / 16.0;
                    clip(solid - threshold - 0.00001);
                }
                return col;
            }
            ENDCG
        }
    }
}
