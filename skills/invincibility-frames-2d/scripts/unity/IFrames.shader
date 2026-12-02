// The i-frame looks that change pixels. IFrames.cs puts this on the SpriteRenderer during the window and sets the
// properties. A sprite shader on Unity's own sprite includes (flip, renderer colour); the sprite's Mesh Type should be
// Full Rect so Outline and Echo can grow the quad.
Shader "IFrames/Sprite"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        [HideInInspector] _RendererColor ("Renderer colour", Color) = (1, 1, 1, 1)
        [HideInInspector] _Flip ("Flip", Vector) = (1, 1, 1, 1)
        _Mode ("Mode (0 off, 1 tint, 2 fill, 3 ring)", Float) = 0
        _IColor ("Colour", Color) = (1, 1, 1, 1)
        _Amount ("Tint amount", Float) = 0.6
        _OutlineLevel ("Outline level (of 255)", Float) = 60
        _Ring ("Ring distance (px)", Float) = 1
        _Center ("Sprite middle (local units)", Vector) = (0, 0, 0, 0)
        _Frame ("Sprite rect in the texture (UV)", Vector) = (0, 0, 1, 1)
        _PixelSize ("Units per px", Float) = 0.01
        _Mirror ("-1 on a flipped axis", Vector) = (1, 1, 0, 0)
    }
    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "IgnoreProjector" = "True" "PreviewType" = "Plane" "CanUseSpriteAtlas" = "True" }
        Cull Off
        Lighting Off
        ZWrite Off
        Blend One OneMinusSrcAlpha
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnitySprites.cginc"

            float4 _MainTex_TexelSize;
            float _Mode, _Amount, _OutlineLevel, _Ring, _PixelSize;
            float4 _IColor, _Center, _Frame, _Mirror;

            v2f vert(appdata_t v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float4 pos = UnityFlipSprite(v.vertex, _Flip);
                float2 uv = v.texcoord;
                if (_Mode == 3)                  // grow the quad so the ring has room outside the sprite
                {
                    float2 dir = sign(pos.xy - _Center.xy * _Mirror.xy);
                    pos.xy += dir * _Ring * _PixelSize;
                    uv += dir * _Mirror.xy * _Ring * _MainTex_TexelSize.xy;
                }
                o.vertex = UnityObjectToClipPos(pos);
                o.texcoord = uv;
                o.color = v.color * _Color * _RendererColor;
                return o;
            }

            // Alpha of a texel, 0 outside this sprite's rect in the texture (the grown quad reaches past it).
            float alphaAt(float2 uv)
            {
                bool inside = all(uv >= _Frame.xy) && all(uv < _Frame.xy + _Frame.zw);
                return inside ? tex2Dlod(_MainTex, float4(uv, 0, 0)).a : 0;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float4 c = tex2D(_MainTex, i.texcoord);
                c.a = alphaAt(i.texcoord);
                bool outline = dot(c.rgb, float3(0.3, 0.59, 0.11)) * 255 <= _OutlineLevel + 0.01;
                if (_Mode == 1 && c.a > 0 && !outline)
                    c.rgb = lerp(c.rgb, _IColor.rgb, _Amount);
                else if (_Mode == 2 && c.a > 0)
                    c.rgb = _IColor.rgb;
                else if (_Mode == 3 && c.a == 0)
                {
                    // nearest opaque texel, counting steps left, right, up and down
                    int ring = (int)round(_Ring);
                    int nearest = ring + 1;
                    for (int dy = -ring; dy <= ring; dy++)
                    {
                        int reach = ring - abs(dy);
                        for (int dx = -reach; dx <= reach; dx++)
                            if (alphaAt(i.texcoord + float2(dx, dy) * _MainTex_TexelSize.xy) > 0)
                                nearest = min(nearest, abs(dx) + abs(dy));
                    }
                    if (nearest == ring) c = _IColor;
                }
                c *= i.color;
                c.rgb *= c.a;
                return c;
            }
            ENDCG
        }
    }
}
