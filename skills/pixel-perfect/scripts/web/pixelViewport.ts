export function integerScale(
  windowW: number,
  windowH: number,
  baseW: number,
  baseH: number,
): number {
  if (![windowW, windowH, baseW, baseH].every(Number.isFinite) ||
      windowW < 0 || windowH < 0 || baseW <= 0 || baseH <= 0) {
    throw new RangeError("Viewport dimensions must be finite and source dimensions positive.");
  }
  return Math.max(1, Math.floor(Math.min(windowW / baseW, windowH / baseH)));
}

export function blitPixelPerfect(
  displayCtx: CanvasRenderingContext2D,
  offscreen: HTMLCanvasElement,
  windowW: number,
  windowH: number,
): void {
  const scale = integerScale(windowW, windowH, offscreen.width, offscreen.height);
  const width = offscreen.width * scale;
  const height = offscreen.height * scale;
  const x = Math.floor((windowW - width) / 2);
  const y = Math.floor((windowH - height) / 2);

  displayCtx.save();
  try {
    displayCtx.resetTransform();
    displayCtx.globalAlpha = 1;
    displayCtx.globalCompositeOperation = "source-over";
    displayCtx.imageSmoothingEnabled = false;
    displayCtx.fillStyle = "#000";
    displayCtx.fillRect(0, 0, windowW, windowH);
    displayCtx.drawImage(offscreen, x, y, width, height);
  } finally {
    displayCtx.restore();
  }
}
