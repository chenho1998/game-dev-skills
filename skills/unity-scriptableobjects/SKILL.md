---
name: unity-scriptableobjects
description: ScriptableObjects in Unity games - tuning and content as assets (vehicles, orders, levels, cards), shared values that reset between Play sessions, event channels that let scenes talk without references, runtime sets, and creating assets from editor code. Use when game data or tuning is stuck inside MonoBehaviours or scenes, or systems reference each other too tightly.
---

# ScriptableObjects

A ScriptableObject (SO) is a data asset in the project, not a component in a scene. Many objects can point at one asset, designers can tune it without opening a scene, and it survives scene loads.

## 1. Content and tuning as assets

```csharp
using UnityEngine;

[CreateAssetMenu(menuName = "Tapau Run/Vehicle", fileName = "Vehicle")]
public class VehicleDef : ScriptableObject
{
    public string displayName = "Kapcai";
    [Min(1)] public float topSpeed = 14f;
    [Range(0, 1)] public float grip = 0.7f;
    public int price = 0;
    public GameObject prefab;
    public AudioClip hornClip;
}
```
Right-click in the Project window → Create → Tapau Run → Vehicle. Scenes reference `VehicleDef` assets; the shop lists them; save files store their `name` or a stable id field, never the object reference.

Good fits: vehicles, upgrades, delivery types, enemy stats, card definitions, level configs, difficulty curves (an `AnimationCurve` field), audio banks. Bad fit: state that changes during play and must be saved (use plain classes; see `save-systems`).

## 2. Values that change at runtime, and the Editor trap

In the Editor, changes made to an SO during Play Mode **stay in the asset** after you stop. In a build they reset on every launch. That difference causes "works in Editor, broken in build" bugs. Keep runtime values separate from the authored value:

```csharp
[CreateAssetMenu(menuName = "Vars/Float")]
public class FloatVar : ScriptableObject
{
    [SerializeField] float initialValue;
    [System.NonSerialized] public float Value;        // not saved into the asset

    void OnEnable() => Value = initialValue;          // runs when the asset loads

#if UNITY_EDITOR
    // Enter Play Mode Options can skip domain reload, so OnEnable may not run again: reset here too
    [UnityEditor.InitializeOnEnterPlayMode]
    static void ResetAll()
    {
        foreach (var guid in UnityEditor.AssetDatabase.FindAssets("t:FloatVar"))
        {
            var v = UnityEditor.AssetDatabase.LoadAssetAtPath<FloatVar>(UnityEditor.AssetDatabase.GUIDToAssetPath(guid));
            v.Value = v.initialValue;
        }
    }
#endif
}
```
A shared `PlayerHealth` FloatVar lets the HUD, the damage system and the audio read one value without finding each other.

## 3. Event channels

An SO that systems raise and listen to, so the delivery system doesn't need a reference to the UI, the audio and the analytics:

```csharp
using UnityEngine;
using UnityEngine.Events;

[CreateAssetMenu(menuName = "Events/Delivery Completed")]
public class DeliveryEvent : ScriptableObject
{
    public event UnityAction<int /*tip*/, float /*seconds*/> Raised;
    public void Raise(int tip, float seconds) => Raised?.Invoke(tip, seconds);
}

public class TipPopup : MonoBehaviour
{
    [SerializeField] DeliveryEvent onDelivered;
    void OnEnable()  => onDelivered.Raised += Show;
    void OnDisable() => onDelivered.Raised -= Show;   // or it calls a destroyed object later
    void Show(int tip, float seconds) { /* animate "+RM3" */ }
}
```
- One asset per event kind. Give events past-tense names (`DeliveryCompleted`, `RiderCrashed`).
- Don't let listeners raise other events in a chain more than one level deep; it gets impossible to follow. If order matters, use direct calls.
- Use C# `event`, not a public delegate field, so outsiders can't clear other listeners.

## 4. Runtime sets

A list asset that objects add themselves to, for "all active customers" without `FindObjectsByType` every frame:
```csharp
public abstract class RuntimeSet<T> : ScriptableObject
{
    [System.NonSerialized] public readonly System.Collections.Generic.List<T> Items = new();
    public void Add(T t) { if (!Items.Contains(t)) Items.Add(t); }
    public void Remove(T t) => Items.Remove(t);
}
[CreateAssetMenu(menuName = "Sets/Customers")] public class CustomerSet : RuntimeSet<Customer> { }
// Customer: OnEnable => set.Add(this); OnDisable => set.Remove(this);
```

## 5. Creating assets from editor code

Useful when an agent generates 30 level configs or imports a CSV of orders:
```csharp
#if UNITY_EDITOR
using UnityEditor;
public static class MakeVehicles
{
    [MenuItem("Tools/Make Vehicle Assets")]
    static void Make()
    {
        System.IO.Directory.CreateDirectory("Assets/Data/Vehicles");
        foreach (var (name, speed) in new[] { ("Kapcai", 14f), ("EBike", 11f), ("BigBike", 20f) })
        {
            var v = ScriptableObject.CreateInstance<VehicleDef>();
            v.displayName = name; v.topSpeed = speed;
            AssetDatabase.CreateAsset(v, $"Assets/Data/Vehicles/{name}.asset");
        }
        AssetDatabase.SaveAssets();
    }
}
#endif
```
Changing an existing asset from code: edit it, then `EditorUtility.SetDirty(asset)` and `AssetDatabase.SaveAssets()`, or the change is lost. Run from batch mode with `-executeMethod MakeVehicles.Make` (make it `public`).

## Check it

- Edit Mode test: load every `VehicleDef` with `AssetDatabase.FindAssets("t:VehicleDef")` and assert required fields are set and ids are unique.
- Enter Play Mode, change a runtime value, stop: the asset in the Inspector must show the authored value.
- Make a build and repeat a run of the game twice: values start the same both times.

## Gotchas

- Assets that nothing references aren't included in the build (unless in `Resources` or Addressables). A shop that finds items by search in the Editor will be empty in a build: reference them from a catalog SO.
- Renaming an SO class breaks its assets unless the file name matches the class name; keep one SO class per file, file named after the class.
- SOs aren't per-player. For split-screen, per-player state lives in components or plain classes.

Related: `unity-csharp-scripting`, `save-systems` (save state, not SO references), `card-game` (cards as data), `unity-build-size` (what gets included).
