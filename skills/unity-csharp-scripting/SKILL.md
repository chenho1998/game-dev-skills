---
name: unity-csharp-scripting
description: Write Unity C# gameplay code that holds up - MonoBehaviour lifecycle order, serialized fields that survive renames, coroutines and Awaitable with proper cancellation, no garbage in Update, and how an agent checks a change without clicking (batch-mode compile, Edit/Play Mode tests, reading the results). Use for any Unity scripting task, e.g. Tapau Run.
---

# Unity C# scripting

Written for Unity 6 (6.3 LTS); the same code works on newer 6.x releases.

## Lifecycle: what runs when

| Callback | Runs | Use it for |
|---|---|---|
| `Awake` | once at load time (runs even with the component unticked) | grab your own components (`GetComponent`), set internal state |
| `OnEnable` | each time the component turns on | subscribe to events |
| `Start` | once, before the first `Update`, only if enabled | anything that needs *other* objects to have run `Awake` |
| `FixedUpdate` | at the physics rate (default 50 Hz), 0..n times per frame | forces, Rigidbody movement |
| `Update` | once per rendered frame | input, timers, non-physics movement |
| `LateUpdate` | after all `Update`s | cameras that follow, UI that tracks objects |
| `OnDisable` | when turned off or destroyed | unsubscribe (pair every `+=` here) |
| `OnDestroy` | when destroyed | release native things (render textures, handles) |

Order between *different* scripts is not defined. If A must read B's state in the same frame, either have B push it (event), read it in `Start`/`LateUpdate`, or set Script Execution Order for that one pair. Never rely on hierarchy order.

## Serialized fields

```csharp
using UnityEngine;
using UnityEngine.Serialization;

public class RiderStats : MonoBehaviour
{
    [SerializeField, Min(0f)] float topSpeed = 12f;           // private, still editable in the Inspector
    [FormerlySerializedAs("boost")] [SerializeField] float boostMultiplier = 1.5f;  // renamed, keeps old values
    [SerializeField] Transform helmetSocket;                    // assign in Inspector, check in OnValidate

    public float TopSpeed => topSpeed;                          // read-only to other code

    void OnValidate()                                           // editor only: catch bad setup early
    {
        if (helmetSocket == null) Debug.LogWarning($"{name}: helmet socket not set", this);
    }
}
```
- Prefer `[SerializeField] private` over `public` fields: other scripts can't change tuning by accident.
- Renaming a serialized field silently resets it on every prefab and scene unless you add `[FormerlySerializedAs("oldName")]`. Keep it until every asset has been re-saved.
- Unity can't serialize properties, dictionaries, interfaces or `static` fields. Use `[SerializeReference]` for polymorphic plain C# classes, or a list of key/value structs for dictionaries.

## Coroutines and Awaitable

Keep the handle so you can stop exactly what you started:
```csharp
Coroutine flashing;

public void StartFlash()
{
    if (flashing != null) StopCoroutine(flashing);   // don't stack two flashes
    flashing = StartCoroutine(Flash(0.6f));
}

System.Collections.IEnumerator Flash(float seconds)
{
    var r = GetComponent<Renderer>();
    for (float t = 0; t < seconds; t += Time.deltaTime)
    {
        r.enabled = Mathf.Repeat(t, 0.1f) < 0.05f;
        yield return null;                              // next frame
    }
    r.enabled = true;
    flashing = null;
}
```
- `StopCoroutine("Name")` only stops coroutines started with the string form. Use the handle.
- Coroutines stop when the GameObject is deactivated (not when only the component is disabled), and never resume.
- Cache `new WaitForSeconds(x)` in a field if it runs often; each `new` allocates.

`Awaitable` (Unity 6) for async code that must stop with the object:
```csharp
async Awaitable DeliveryTimer(float seconds)
{
    try
    {
        await Awaitable.WaitForSecondsAsync(seconds, destroyCancellationToken);
        FailDelivery();
    }
    catch (System.OperationCanceledException) { /* object destroyed: do nothing */ }
}
```
Without `destroyCancellationToken` the await finishes after the object is gone and touches a destroyed object. `await Awaitable.BackgroundThreadAsync()` moves work off the main thread; switch back with `await Awaitable.MainThreadAsync()` before touching any Unity object.

## No garbage in hot code

Allocations in `Update` cause garbage collection hitches every few seconds (visible as regular spikes in the Profiler's GC Alloc column).
- No `new List<>()`, LINQ, string concatenation, `foreach` over non-List interfaces, or lambdas that capture variables inside `Update`.
- Use non-allocating queries: `Physics.RaycastNonAlloc`, `Physics.OverlapSphereNonAlloc` with a reused array.
- Cache `GetComponent` results in `Awake`. `Camera.main` is cached in Unity 6 but still worth storing.
- Strings for UI: only rebuild when the value changes (`if (score != shownScore)`).
- Pool objects that spawn often (coins, bullets, cars): `UnityEngine.Pool.ObjectPool<T>`.
- Compare tags with `CompareTag("Player")`, not `tag == "Player"` (that allocates).

## Null checks on Unity objects

Destroyed Unity objects compare equal to `null` with `==` but are not really null, so `?.` and `??` skip the check and throw `MissingReferenceException`. Use `if (target != null)` or `if (target)` for anything derived from `UnityEngine.Object`.

## Checking a change without clicking (for agents)

Do these in order and stop at the first failure.

1. **Compile.** Close the Editor for this project first (batch mode can't open a project that's already open), then:
   ```bash
   Unity -batchmode -nographics -quit -projectPath . -logFile build/compile.log
   ```
   Exit code 0 means scripts compiled. On failure search the log for `error CS`.
   If the Editor is open and `unity-mcp` is connected, use its console read and refresh instead.
2. **Tests.** Edit Mode tests for plain logic, Play Mode tests for anything that needs frames or physics.
   ```bash
   Unity -batchmode -nographics -projectPath . -runTests -testPlatform EditMode -testResults build/editmode.xml -logFile build/editmode.log
   Unity -batchmode -projectPath . -runTests -testPlatform PlayMode -testResults build/playmode.xml -logFile build/playmode.log
   ```
   Don't add `-quit` here: the test runner exits by itself, and `-quit` can end Unity before tests run.
3. **Read the results** with `unity_check.py` (in this folder; Python 3, no packages):
   ```bash
   python unity_check.py results build/editmode.xml build/playmode.xml
   python unity_check.py project .        # sanity check of the project folder
   ```
   `results` reads the NUnit XML Unity writes and prints totals and each failure with its message; exit 1 if anything failed, or if a file has zero tests (a test run that found nothing is not a pass). `project` checks the Unity version file, the package manifest, `.meta` files missing or orphaned (the usual cause of broken references after an agent adds files outside the Editor), and test assemblies.

Test assembly setup: a folder with an `.asmdef` that references `UnityEngine.TestRunner` and `UnityEditor.TestRunner`, has *Override References* with `nunit.framework.dll`, and lists the game's own asmdef. Edit Mode test asmdefs set *Include Platforms* to Editor only.

What tests can't prove: that it feels right, that UI is readable, that animation looks good. After tests pass, run the game and look (`game-playtesting`).

## Gotchas

- Files added outside the Editor get `.meta` files only when Unity next imports. Commit `.meta` files with their assets, always.
- `Time.deltaTime` inside `FixedUpdate` returns the fixed step; fine, but don't multiply forces by it a second time.
- `Destroy` happens at the end of the frame; the object is still there for the rest of this frame.
- `DontDestroyOnLoad` objects duplicate if the scene that creates them is loaded again. Guard with a static instance check.
- `Instantiate` in a loop at startup causes a spike; spread it or pool.

Related: `unity-mcp` (agent drives a live Editor), `unity-physics`, `unity-input-system`, `unity-scriptableobjects`, `unity-build-pipeline`, `game-verification-harness`.
