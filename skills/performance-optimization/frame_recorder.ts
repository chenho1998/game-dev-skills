// Record frame times in the browser for frame_stats.py. Paste into the game or import in dev builds.
// Press F8 (or call recorder.stop()) to download frames.json.
export function startFrameRecorder(seconds = 30, key = "F8") {
  const frames: number[] = [];
  let last = performance.now(), running = true, raf = 0;
  const tick = (now: number) => {
    frames.push(now - last); last = now;
    if (running && frames.reduce((a, b) => a + b, 0) < seconds * 1000) raf = requestAnimationFrame(tick); else stop();
  };
  const stop = () => {
    if (!running) return; running = false; cancelAnimationFrame(raf);
    const blob = new Blob([JSON.stringify({ frames, userAgent: navigator.userAgent, at: new Date().toISOString() })], { type: "application/json" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "frames.json"; a.click();
    removeEventListener("keydown", onKey);
  };
  const onKey = (e: KeyboardEvent) => { if (e.key === key) stop(); };
  addEventListener("keydown", onKey);
  raf = requestAnimationFrame(t => { last = t; raf = requestAnimationFrame(tick); });
  return { stop, frames };
}
