---
name: game-ui-ux
description: Game UI and UX that players don't notice - HUD layout and anchoring, scaling across phones, tablets and desktop, safe areas and notches, touch target sizes, controller and keyboard focus, menus and flow (title to gameplay in seconds), readable text and contrast, an event-driven HUD instead of polling, onboarding, and accessibility settings. Web (HTML/CSS over a canvas, React) and Unity (UI Toolkit / uGUI) notes. Use when building or reviewing a game's HUD, menus, settings or first-time experience.
---

# Game UI and UX

The player came to play, not to read menus. Good game UI gets them into play fast, shows only what changes their next decision, and never makes them hunt for a button.

Also read `web-design-taste` (Chen's design rules) for the visual style of menus and HUD on web games.

## HUD

- Show only what the player acts on right now: for a delivery game, the timer, the next turn, the order's value. Everything else lives a tap away.
- **Corners and edges** for persistent info (score top-left, timer top-centre, pause top-right); the centre stays clear for play.
- Information that matters in the moment goes **where the eyes already are**: damage numbers on the enemy, a delivery arrow at the edge of the screen pointing to the goal, the speed near the vehicle.
- Change draws attention: a counter that pops when it changes is noticed; a static one is ignored (good for things that rarely matter).
- Diegetic options (the phone in the rider's hand shows the order) feel great but must stay readable at a glance.

## Scaling and layout

- Design at one reference size (e.g. 1920×1080 for landscape, 1080×1920 portrait) and scale by the **shorter** side so nothing gets cut off on tall phones or wide monitors.
- Anchor to corners and edges, never to absolute positions from the top-left.
- Test aspect ratios: 4:3 (iPad), 16:9, 19.5:9 (modern phones), 21:9 (ultrawide). The HUD should stay in the corners, not drift into the middle or off screen.
- **Safe areas**: notches, rounded corners and the home bar eat the edges. Web: `<meta name="viewport" content="viewport-fit=cover">` and `padding: env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)` on the HUD container. Unity: `Screen.safeArea` applied to the root panel's anchors.

```css
.hud { position: fixed; inset: 0; pointer-events: none;
       padding: max(12px, env(safe-area-inset-top)) max(12px, env(safe-area-inset-right))
                max(12px, env(safe-area-inset-bottom)) max(12px, env(safe-area-inset-left)); }
.hud button { pointer-events: auto; min-width: 48px; min-height: 48px; }
```

## Touch, mouse, keyboard, controller

- Touch targets at least **44–48 px** (about 9 mm), with 8 px between them. Thumbs reach the bottom corners easily, the top centre badly: put frequent buttons bottom-left/right on phones.
- Every screen must be usable with a controller or keyboard on desktop builds: one element is focused when a menu opens, arrows/stick move focus in the expected direction, Confirm/Back are always the same buttons. Unity uGUI: set `EventSystem.current.SetSelectedGameObject(firstButton)` on open; UI Toolkit: `element.Focus()`. Web: real `<button>` elements, `focus()` on open, visible `:focus-visible` style.
- Show button prompts for the device the player last used (keyboard keys vs pad buttons vs touch icons); switch on the last input event.
- No hover-only information: phones have no hover.

## Text and contrast

- Body text at least ~16 px on phones at reference scale (24 px+ for anything read while playing); numbers that matter bigger and bold.
- Contrast at least 4.5:1 for text; put text on a solid or blurred panel, never directly on a busy 3D scene. Add a thin outline or shadow for floating world text.
- Plan for translation: English to Malay or German grows 20–40%; Chinese needs a font with the characters (subset it for size: `unity-build-size`). Never bake text into images.

## Flow

- **Title to gameplay in one tap** for a casual game; settings, shop and profile are optional side trips.
- First session: teach by doing (a first delivery with arrows) rather than text panels; one new idea at a time; let players skip tutorials on replay.
- Pause is always one button away and always works (Esc / Start / a top-right icon). Pausing stops game time and input to gameplay (`unity-input-system` map switching).
- Confirm destructive actions only (delete save, spend premium currency); everything else is instant and undoable.
- Loading: show progress or a tip, never a frozen frame. Load the next screen in the background when you can.
- Results screens: the most important number first and biggest (stars, tips earned), then details; the "next" button where the thumb is.

## Event-driven HUD

Update UI when values change, not every frame:
```ts
// web: game state emits, UI listens
game.on("coins", (n: number) => { coinsEl.textContent = String(n); pop(coinsEl); });
```
```csharp
// Unity: subscribe in OnEnable, unsubscribe in OnDisable; rebuild text only on change
void OnEnable()  => wallet.Changed += Show;
void OnDisable() => wallet.Changed -= Show;
void Show(int coins) => label.text = coins.ToString();   // TMP or UI Toolkit Label
```
Setting text every frame allocates strings and rebuilds layout (a common cause of GC spikes in Unity and of layout thrash on the web).

## Web: HTML over the canvas

For three.js / R3F and canvas games, build menus and HUD in HTML/CSS on top of the canvas (React, or plain DOM). It's sharper, accessible, translatable and easier to lay out than drawing text in WebGL. Use drei `<Html>` only for labels that must follow 3D objects, and keep their count small. Keep the canvas `touch-action: none` and UI elements `pointer-events: auto` only where interactive.

## Unity

- UI Toolkit (UXML/USS) for menus and settings in Unity 6; uGUI still fine for world-space and heavily animated HUD.
- uGUI: Canvas Scaler *Scale With Screen Size*, match 0.5 (or match the shorter side), split static and changing elements into separate canvases (a change rebuilds the whole canvas), turn off *Raycast Target* on images that aren't buttons.
- TextMesh Pro for uGUI text; one font asset with a fallback for other scripts.

## Accessibility settings (cheap and expected)

Text size, subtitles with speaker names and background, colour-blind safe palettes (don't rely on red vs green alone: add shape or icon), screen shake and flash toggles (`game-feel`), remappable controls (`unity-input-system`), hold-to-toggle options, game speed or assist modes for timing-heavy games.

## Check it

- Screenshots at 4 aspect ratios and the smallest target phone; nothing clipped, nothing under the notch.
- Play a whole session with only a controller (desktop) or only one thumb (phone).
- Watch someone new play the first five minutes without helping: every time they hesitate is a UI bug.

Related: `web-design-taste`, `game-feel` (UI pops and feedback), `unity-input-system`, `game-playtesting`, `web-game-playtest`.
