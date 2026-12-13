/**
 * Zero-dependency WebGL2 helper for 2D pixel-art day-night LUT rendering.
 * Keeps index and LUT textures raw (UNPACK_COLORSPACE_CONVERSION_WEBGL = NONE, NEAREST, no mipmaps).
 */

/**
 * Build an RGBA8 index buffer (R = Row 0 column 0..255, A = preserved alpha) from ImageData.
 * @param {ImageData} artData
 * @param {ImageData} lutData
 * @returns {{ data: Uint8Array, width: number, height: number, misses: number }}
 */
export function buildIndexBuffer(artData, lutData) {
  const entries = lutData.width;
  if (entries > 256) {
    throw new Error(`LUT has ${entries} columns; red channel holds at most 256.`);
  }

  const columnOf = new Map();
  const row0 = new Uint8Array(entries * 3);
  for (let x = 0; x < entries; x++) {
    const i = x * 4;
    const r = lutData.data[i];
    const g = lutData.data[i + 1];
    const b = lutData.data[i + 2];
    row0[x * 3] = r;
    row0[x * 3 + 1] = g;
    row0[x * 3 + 2] = b;
    const key = (r << 16) | (g << 8) | b;
    if (!columnOf.has(key)) columnOf.set(key, x);
  }

  const out = new Uint8Array(artData.width * artData.height * 4);
  let misses = 0;

  for (let i = 0; i < artData.data.length; i += 4) {
    const a = artData.data[i + 3];
    if (a === 0) continue;
    const r = artData.data[i];
    const g = artData.data[i + 1];
    const b = artData.data[i + 2];
    const key = (r << 16) | (g << 8) | b;
    let col = columnOf.get(key);
    if (col === undefined) {
      col = findNearest(r, g, b, row0, entries);
      misses++;
    }
    out[i] = col;
    out[i + 3] = a;
  }

  if (misses > 0) {
    console.warn(`palette_time: ${misses} pixels are not in row 0 of the LUT.`);
  }

  return { data: out, width: artData.width, height: artData.height, misses };
}

function findNearest(r, g, b, row0, entries) {
  let best = 0;
  let bestD = Infinity;
  for (let x = 0; x < entries; x++) {
    const dr = r - row0[x * 3];
    const dg = g - row0[x * 3 + 1];
    const db = b - row0[x * 3 + 2];
    const d = dr * dr + dg * dg + db * db;
    if (d < bestD) {
      bestD = d;
      best = x;
    }
  }
  return best;
}

/**
 * Upload raw RGBA8 texture with NEAREST filtering, CLAMP_TO_EDGE, and no colorspace conversion.
 * @param {WebGL2RenderingContext} gl
 * @param {Uint8Array | Uint8ClampedArray} pixels
 * @param {number} width
 * @param {number} height
 * @returns {WebGLTexture}
 */
export function uploadRawNearestTexture(gl, pixels, width, height) {
  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, width, height, 0, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
  return tex;
}
