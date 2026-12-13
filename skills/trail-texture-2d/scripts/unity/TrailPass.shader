Shader "Custom/2DTrailPass"
{
    Properties { _MainTex ("Prev", 2D) = "black" {} }
    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        Pass
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #include "UnityCG.cginc"

            sampler2D _MainTex;
            float2 _Size;
            float2 _Scroll;
            float _Fade;
            int _Count;
            float4 _Dots[16];
            float _Peaks[16];

            fixed4 frag(v2f_img i) : SV_Target
            {
                float2 px = floor(i.uv * _Size);
                float2 src = px + _Scroll;
                float c = 0.0;
                if (src.x >= 0.0 && src.y >= 0.0 && src.x < _Size.x && src.y < _Size.y)
                {
                    c = tex2D(_MainTex, (src + 0.5) / _Size).r;
                }
                c = max(c - _Fade, 0.0);
                for (int k = 0; k < _Count; k++)
                {
                    float2 d = (px - _Dots[k].xy) / _Dots[k].zw;
                    c = max(c, min(1.0, _Peaks[k] * exp(-dot(d, d))));
                }
                return fixed4(c, c, c, 1.0);
            }
            ENDCG
        }
    }
}
