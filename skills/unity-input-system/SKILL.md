---
name: unity-input-system
description: Unity's Input System package for game controls - project-wide actions read in code, action maps for gameplay vs menus, touch and gamepad on the same actions, press-a-key rebinding saved to PlayerPrefs, and local multiplayer with PlayerInputManager. Use when adding or fixing controls in a Unity game, or moving off the old Input Manager.
---

# Unity Input System

For the `com.unity.inputsystem` package (1.x) on Unity 6. New Unity 6 projects use it by default, with an actions asset at `Assets/InputSystem_Actions.inputactions` set as the project-wide actions (Project Settings → Input System Package).

## The model in one paragraph

An **action** is something the player does (`Move`, `Jump`, `Pause`), with a type: *Value* (a stick or WASD, gives a Vector2), *Button* (pressed / released) or *Pass Through*. **Bindings** attach real controls to an action (`<Keyboard>/space`, `<Gamepad>/buttonSouth`, `<Touchscreen>/primaryTouch/tap`). Actions live in **action maps** (`Player`, `UI`, `Vehicle`); enable the one that fits the moment. Gameplay code reads actions, never devices, so keyboard, pad and touch all work without extra code.

## Read actions in code (simplest)

```csharp
using UnityEngine;
using UnityEngine.InputSystem;

public class ScooterInput : MonoBehaviour
{
    InputAction move, brake, horn;

    void Awake()
    {
        move  = InputSystem.actions.FindAction("Player/Move", throwIfNotFound: true);
        brake = InputSystem.actions.FindAction("Player/Brake", true);
        horn  = InputSystem.actions.FindAction("Player/Horn", true);
    }

    void Update()
    {
        Vector2 steer = move.ReadValue<Vector2>();      // x = left/right, y = throttle
        bool braking  = brake.IsPressed();              // held
        if (horn.WasPressedThisFrame()) Honk();         // edge, once per press
        Drive(steer, braking);
    }

    void Honk() { /* ... */ }
    void Drive(Vector2 s, bool b) { /* ... */ }
}
```
- Look actions up once (`Awake`), not every frame.
- `WasPressedThisFrame` / `WasReleasedThisFrame` are per rendered frame. Reading them in `FixedUpdate` misses presses or doubles them. Read in `Update`, store a flag, consume it in `FixedUpdate`.
- Project-wide actions are enabled automatically. Actions from your own asset or a `new InputAction(...)` must be `Enable()`d.

## Switching maps (gameplay ↔ menu)

```csharp
var player = InputSystem.actions.FindActionMap("Player", true);
var ui     = InputSystem.actions.FindActionMap("UI", true);

void OpenPause()  { player.Disable(); ui.Enable();  Time.timeScale = 0f; }
void ClosePause() { ui.Disable();     player.Enable(); Time.timeScale = 1f; }
```
Input keeps working with `timeScale = 0` (it isn't time based). Disable the gameplay map, or a pause menu's Submit also makes the rider jump.

## Callbacks instead of polling

```csharp
void OnEnable()  { jump.performed += OnJump; jump.canceled += OnJumpReleased; }
void OnDisable() { jump.performed -= OnJump; jump.canceled -= OnJumpReleased; }
void OnJump(InputAction.CallbackContext ctx) { /* start jump */ }
void OnJumpReleased(InputAction.CallbackContext ctx) { /* cut jump short */ }
```
`started` fires when the control moves off rest, `performed` when the interaction completes (a Hold fires after its hold time), `canceled` when it goes back. Always unsubscribe in `OnDisable`.

## PlayerInput component

Quickest for prototypes and needed for split-screen: add `PlayerInput`, set its actions asset and *Behavior*:
- *Send Messages* calls methods named `On<Action>` (`void OnMove(InputValue v) => steer = v.Get<Vector2>();`). Typos fail silently.
- *Invoke Unity Events* wires methods in the Inspector, with `CallbackContext`.
It also tracks the control scheme in use (`playerInput.currentControlScheme`), handy for switching button prompts between keyboard and pad icons.

## Touch (mobile)

- On-screen controls: `On-Screen Stick` and `On-Screen Button` components on UI elements write into a fake gamepad, so add a `<Gamepad>/leftStick` binding and the same `Move` action works.
- Taps and swipes: bind `<Touchscreen>/primaryTouch/tap` for buttons; for swipes, read `<Pointer>/delta` and decide in code. `EnhancedTouch` gives every finger if you need multitouch gestures.
- Test touch on a device or with the Device Simulator; the Editor's mouse doesn't press touch bindings unless *Simulate Touch Input From Mouse or Pen* is on.

## Rebinding ("press a key")

```csharp
InputActionRebindingExtensions.RebindingOperation op;

public void Rebind(InputAction action, int bindingIndex)
{
    action.Disable();
    op = action.PerformInteractiveRebinding(bindingIndex)
        .WithControlsExcluding("<Mouse>/position")
        .WithCancelingThrough("<Keyboard>/escape")
        .OnMatchWaitForAnother(0.1f)
        .OnComplete(_ => Finish(action))
        .OnCancel(_ => Finish(action))
        .Start();
}

void Finish(InputAction action)
{
    op.Dispose();                     // the operation holds native memory
    action.Enable();
    PlayerPrefs.SetString("bindings", InputSystem.actions.SaveBindingOverridesAsJson());
}

void Start() // load saved rebinds
{
    var json = PlayerPrefs.GetString("bindings", "");
    if (json != "") InputSystem.actions.LoadBindingOverridesFromJson(json);
}
```
- Composite bindings (WASD) have one binding per part: rebind the part's index, not the composite's.
- Show the current key with `action.GetBindingDisplayString(bindingIndex)`.
- Offer "Reset to default": `action.RemoveAllBindingOverrides()`.
- Check for clashes before accepting (the same key on two actions in one map).

## Local multiplayer

Add `PlayerInputManager` with a player prefab that has `PlayerInput`. *Join Behavior: Join Players When Button Is Pressed* spawns a player per device that presses a button; each `PlayerInput` gets its own copy of the actions and its own device. For split-screen set *Split-Screen* on the manager and give the prefab a camera. Listen to `onPlayerJoined` to place players and set colours.

## Check it

- Play with keyboard, then pad, then touch (or the simulator): each action responds, nothing doubles.
- Open and close the pause menu: no jump or horn on close.
- Rebind, quit, relaunch: the new key is still there.
- With `unity-mcp` or a Play Mode test, `InputTestFixture` (in `com.unity.inputsystem` tests) lets a test press `Keyboard.current.spaceKey` without hardware.

## Gotchas

- Mixing the old `Input.GetKey` with the new system needs *Active Input Handling: Both*; pick one.
- An action with two bindings that are both held (key + pad) reports the larger value, not the sum.
- UI uses `InputSystemUIInputModule`, not `StandaloneInputModule`; the old one throws errors with the new backend.
- WebGL: some browser keys (F5, Ctrl+W) can't be captured; don't bind them.

Related: `unity-csharp-scripting`, `game-ui-ux` (button prompts, focus), `game-feel` (rumble: `Gamepad.current.SetMotorSpeeds`).
