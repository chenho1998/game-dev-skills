// Web Audio mixer for games: buses, volume sliders that feel right, ducking, voice limits,
// variation, and pausing. Browser only (uses AudioContext); the pure helpers are testable in Node.

// --- Pure helpers ---------------------------------------------------------------------------
// A 0..1 slider should feel even across its travel. Map it to decibels (-60 dB..0) instead of gain.
export function sliderToGain(slider: number, floorDb = -60): number {
  if (slider <= 0) return 0;                       // true silence at 0
  const db = floorDb * (1 - Math.min(1, slider));  // 1 -> 0 dB, 0.5 -> -30 dB
  return Math.pow(10, db / 20);
}
export const dbToGain = (db: number) => Math.pow(10, db / 20);

// Voice limiting: at most `max` voices per sound; when full, steal the quietest/oldest lower-priority voice.
export type Voice = { id: number; sound: string; priority: number; startedAt: number };
export function admit<V extends Voice>(voices: V[], incoming: Omit<Voice, "id">, max: number): { play: boolean; steal?: V } {
  const same = voices.filter(v => v.sound === incoming.sound);
  if (same.length < max) return { play: true };
  const victim = same.filter(v => v.priority <= incoming.priority).sort((a, b) => a.priority - b.priority || a.startedAt - b.startedAt)[0];
  return victim ? { play: true, steal: victim } : { play: false };
}

// Variation: pick a different clip than last time, and nudge pitch and volume.
export function vary(clips: number, last: number, rand: () => number, pitchCents = 80, volDb = 2) {
  let i = Math.floor(rand() * clips);
  if (clips > 1 && i === last) i = (i + 1) % clips;
  return { index: i, rate: Math.pow(2, ((rand() * 2 - 1) * pitchCents) / 1200), gain: dbToGain((rand() * 2 - 1) * volDb) };
}

// --- Browser mixer ---------------------------------------------------------------------------
export type BusName = "master" | "music" | "sfx" | "ui" | "voice" | "ambience";

export class Mixer {
  readonly ctx: AudioContext;
  readonly bus: Record<BusName, GainNode>;
  private duck: GainNode;                  // sits between music and master; ducking never touches the player's setting
  private buffers = new Map<string, AudioBuffer[]>();
  private voices: (Voice & { node: AudioBufferSourceNode })[] = [];
  private lastPick = new Map<string, number>();
  private id = 0;

  constructor() {
    this.ctx = new AudioContext({ latencyHint: "interactive" });
    const g = () => this.ctx.createGain();
    this.bus = { master: g(), music: g(), sfx: g(), ui: g(), voice: g(), ambience: g() };
    this.duck = g();
    const limiter = this.ctx.createDynamicsCompressor();        // soft safety net on the master
    limiter.threshold.value = -3; limiter.knee.value = 0; limiter.ratio.value = 20; limiter.attack.value = 0.003; limiter.release.value = 0.15;
    this.bus.music.connect(this.duck).connect(this.bus.master);
    for (const b of ["sfx", "ui", "voice", "ambience"] as const) this.bus[b].connect(this.bus.master);
    this.bus.master.connect(limiter).connect(this.ctx.destination);
  }

  // Browsers start audio suspended until a user gesture. Call from the first tap/click/key.
  unlock() { if (this.ctx.state !== "running") return this.ctx.resume(); return Promise.resolve(); }

  setVolume(bus: BusName, slider01: number) {
    this.bus[bus].gain.setTargetAtTime(sliderToGain(slider01), this.ctx.currentTime, 0.02); // no zipper clicks
  }

  async load(name: string, urls: string[]) {
    const decoded = await Promise.all(urls.map(async u => this.ctx.decodeAudioData(await (await fetch(u)).arrayBuffer())));
    this.buffers.set(name, decoded);
  }

  play(name: string, opts: { bus?: BusName; priority?: number; maxVoices?: number; loop?: boolean; pan?: number } = {}) {
    const clips = this.buffers.get(name);
    if (!clips?.length) return;
    const now = this.ctx.currentTime;
    this.voices = this.voices.filter(v => v.startedAt + (v.node.buffer?.duration ?? 0) > now || v.node.loop);
    const decision = admit(this.voices, { sound: name, priority: opts.priority ?? 0, startedAt: now }, opts.maxVoices ?? 4);
    if (!decision.play) return;
    if (decision.steal) { decision.steal.node.stop(); this.voices = this.voices.filter(v => v !== decision.steal); }
    const pick = vary(clips.length, this.lastPick.get(name) ?? -1, Math.random);
    this.lastPick.set(name, pick.index);
    const src = this.ctx.createBufferSource();
    src.buffer = clips[pick.index]; src.loop = !!opts.loop; src.playbackRate.value = opts.loop ? 1 : pick.rate;
    const gain = this.ctx.createGain(); gain.gain.value = opts.loop ? 1 : pick.gain;
    const panner = this.ctx.createStereoPanner(); panner.pan.value = opts.pan ?? 0;
    src.connect(gain).connect(panner).connect(this.bus[opts.bus ?? "sfx"]);
    src.start();
    const v = { id: this.id++, sound: name, priority: opts.priority ?? 0, startedAt: now, node: src };
    this.voices.push(v);
    return v;
  }

  // Music dips while a voice line or a big moment plays, then returns.
  duckMusic(db = -10, attack = 0.08, hold = 1.2, release = 0.6) {
    const t = this.ctx.currentTime, p = this.duck.gain;
    p.cancelScheduledValues(t); p.setValueAtTime(p.value, t);
    p.linearRampToValueAtTime(dbToGain(db), t + attack);
    p.setValueAtTime(dbToGain(db), t + attack + hold);
    p.linearRampToValueAtTime(1, t + attack + hold + release);
  }

  // Pause menu: low-pass and lower the game, keep UI clicks clear.
  pauseFilter(on: boolean) {
    for (const b of ["sfx", "ambience", "music"] as const) this.bus[b].gain.setTargetAtTime(on ? 0.35 : 1, this.ctx.currentTime, 0.05);
  }
}
