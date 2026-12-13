Shader "Sprites/IFrames"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite", 2D) = "white" {}
        _Color ("Tint", Color) = (1,1,1,1)
        _Effect ("Effect", Int) = 0
        _Paint ("Effect color", Color) = (1,1,1,1)
        _Radius ("Radius in pixels", Int) = 0
        _PixelsPerUnit ("Pixels per unit", Float) = 100
        _UvBounds ("UV bounds", Vector) = (0,0,1,1)
        _SpriteCenter ("Local center", Vector) = (0,0,0,0)
        [HideInInspector] _RendererColor ("Renderer color", Color) = (1,1,1,1)
        [HideInInspector] _Flip ("Flip", Vector) = (1,1,1,1)
        [PerRendererData] _AlphaTex ("External alpha", 2D) = "white" {}
        [PerRendererData] _EnableExternalAlpha ("Enable external alpha", Float) = 0
    }

    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "CanUseSpriteAtlas"="True" "IgnoreProjector"="True" }
        Cull Off
        Lighting Off
        ZWrite Off
        Blend One OneMinusSrcAlpha

        Pass
        {
            CGPROGRAM
            #pragma vertex EffectVertex
            #pragma fragment EffectFragment
            #pragma target 3.0
            #pragma multi_compile _ ETC1_EXTERNAL_ALPHA
            #pragma multi_compile_instancing
            #include "UnitySprites.cginc"

            int _Effect;
            fixed4 _Paint;
            int _Radius;
            float _PixelsPerUnit;
            float4 _MainTex_TexelSize;
            float4 _UvBounds;
            float4 _SpriteCenter;

            v2f EffectVertex(appdata_t input)
            {
                UNITY_SETUP_INSTANCE_ID(input);
                float radius = (float)_Radius;
                float2 uvCenter = (_UvBounds.xy + _UvBounds.zw) * 0.5;
                input.texcoord += sign(input.texcoord - uvCenter) * _MainTex_TexelSize.xy * radius;
                input.vertex.xy += sign(input.vertex.xy - _SpriteCenter.xy) * (radius / _PixelsPerUnit);
                return SpriteVert(input);
            }

            fixed4 SampleFrame(float2 uv)
            {
                if (any(uv < _UvBounds.xy) || any(uv >= _UvBounds.zw))
                    return 0;
                return SampleSpriteTexture(uv);
            }

            fixed4 EffectFragment(v2f input) : SV_Target
            {
                fixed4 sprite = SampleFrame(input.texcoord);
                if (_Effect == 1 && dot(sprite.rgb, float3(0.3, 0.59, 0.11)) > 60.0 / 255.0 + 0.01)
                    sprite.rgb = lerp(sprite.rgb, _Paint.rgb, 0.6);
                else if (_Effect == 2)
                    sprite.rgb = _Paint.rgb;
                else if (_Effect == 3 && sprite.a <= 0)
                {
                    float shell = 0;
                    float inside = 0;
                    [loop] for (int y = -6; y <= 6; y++)
                    {
                        [loop] for (int x = -6; x <= 6; x++)
                        {
                            int distance = abs(x) + abs(y);
                            if (distance <= _Radius)
                            {
                                float2 offset = float2(x, y) * _MainTex_TexelSize.xy;
                                float coverage = SampleFrame(input.texcoord + offset).a;
                                if (distance == _Radius)
                                    shell = max(shell, coverage);
                                else
                                    inside = max(inside, coverage);
                            }
                        }
                    }
                    sprite = fixed4(_Paint.rgb, _Paint.a * shell * (1 - inside));
                }
                sprite *= input.color;
                sprite.rgb *= sprite.a;
                return sprite;
            }
            ENDCG
        }
    }
}
