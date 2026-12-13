#version 300 es
// One-pass CRT for pixel art (WebGL2). Mirrors render_crt() in tools/crt_shader.py.
// Upload the native-size game frame to u_game with NEAREST filtering, set u_game_size
// to that size, and draw one full-screen triangle into a canvas 4x-6x as large.
precision highp float;
precision highp int;

uniform sampler2D u_game;
uniform vec2 u_game_size;
uniform vec2 u_screen_size;
uniform bool u_enabled;

out vec4 out_color;

const float LUMA_BLUR = 0.45;
const float CHROMA_BLUR = 1.2;
const float BEAM_MIN = 0.21;
const float BEAM_MAX = 0.40;
const float BEAM_GAIN = 1.32;
const float MASK_PX = 2.0;
const float MASK_DARK = 0.62;
const float MASK_LIGHT = 1.22;
const float GLOW = 0.26;
const float BOOST = 1.5;
const vec2 WARP = vec2(0.031, 0.041);
const float VIGNETTE = 0.22;
const float GAMMA_IN = 2.4;
const float GAMMA_OUT = 2.2;

vec3 fetchPx(int x, int y) {
    ivec2 last = ivec2(u_game_size) - ivec2(1);
    return texelFetch(u_game, clamp(ivec2(x, y), ivec2(0), last), 0).rgb;
}

vec3 toYiq(vec3 c) {
    return vec3(
        dot(c, vec3(0.299, 0.587, 0.114)),
        dot(c, vec3(0.596, -0.274, -0.322)),
        dot(c, vec3(0.211, -0.523, 0.312)));
}

vec3 fromYiq(vec3 c) {
    return vec3(
        dot(c, vec3(1.0, 0.956, 0.621)),
        dot(c, vec3(1.0, -0.272, -0.647)),
        dot(c, vec3(1.0, -1.106, 1.703)));
}

// Horizontal composite-signal blur of one game row, with a [1 2 1] luma pre-filter.
vec3 signalAt(int row, float x) {
    int x0 = int(floor(x));
    vec3 tap[9];
    for (int i = 0; i < 9; i++) {
        tap[i] = toYiq(fetchPx(x0 - 4 + i, row));
    }
    float ySum = 0.0;
    vec2 iqSum = vec2(0.0);
    float yWeight = 0.0;
    float cWeight = 0.0;
    for (int k = 1; k < 8; k++) {
        float d = float(x0 - 4 + k) + 0.5 - x;
        float wl = exp(-0.5 * d * d / (LUMA_BLUR * LUMA_BLUR));
        float wc = exp(-0.5 * d * d / (CHROMA_BLUR * CHROMA_BLUR));
        ySum += (0.25 * tap[k - 1].x + 0.5 * tap[k].x + 0.25 * tap[k + 1].x) * wl;
        iqSum += tap[k].yz * wc;
        yWeight += wl;
        cWeight += wc;
    }
    return clamp(fromYiq(vec3(ySum / yWeight, iqSum / cWeight)), 0.0, 1.0);
}

vec3 halo(vec2 p) {
    // Soft bloom: a 5x5 Gaussian (variance 2.56 game px) around the sample, in linear light.
    ivec2 base = ivec2(floor(p)) - ivec2(2);
    vec4 sum = vec4(0.0);   // rgb = weighted colour, a = total weight
    for (int n = 0; n < 25; n++) {
        ivec2 q = base + ivec2(n % 5, n / 5);
        vec2 off = vec2(q) + 0.5 - p;
        sum += exp(-dot(off, off) / 5.12) * vec4(pow(fetchPx(q.x, q.y), vec3(GAMMA_IN)), 1.0);
    }
    return sum.rgb / sum.a;
}

void main() {
    // gl_FragCoord starts at the bottom-left; the reference renderer starts at the top.
    vec2 uv0 = vec2(gl_FragCoord.x, u_screen_size.y - gl_FragCoord.y) / u_screen_size;
    if (!u_enabled) {
        ivec2 at = ivec2(floor(uv0 * u_game_size));
        out_color = vec4(fetchPx(at.x, at.y), 1.0);
        return;
    }
    vec2 c = uv0 * 2.0 - 1.0;
    vec2 bent = c * (1.0 + c.yx * c.yx * WARP);
    vec2 uv = bent * 0.5 + 0.5;
    if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) {
        out_color = vec4(0.0, 0.0, 0.0, 1.0);
        return;
    }
    vec2 p = uv * u_game_size;
    float y = p.y - 0.5;
    int top = int(floor(y));
    vec3 col = vec3(0.0);
    for (int k = 0; k < 2; k++) {
        vec3 lin = pow(signalAt(top + k, p.x), vec3(GAMMA_IN));
        vec3 sigma = mix(vec3(BEAM_MIN), vec3(BEAM_MAX), pow(lin, vec3(0.6)));
        vec3 dist = vec3(y - float(top + k));
        col += lin * exp(-0.5 * dist * dist / (sigma * sigma));
    }
    col *= BEAM_GAIN;

    int stripe = int(floor(gl_FragCoord.x / MASK_PX)) % 3;
    vec3 mask = vec3(MASK_DARK);
    mask[stripe] = MASK_LIGHT;
    col *= mask;

    col += GLOW * halo(p);
    float r = clamp(dot(bent, bent) * 0.5, 0.0, 1.0);
    col *= 1.0 - VIGNETTE * pow(r, 1.5);
    out_color = vec4(pow(clamp(col * BOOST, 0.0, 1.0), vec3(1.0 / GAMMA_OUT)), 1.0);
}
