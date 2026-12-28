---
name: unity-animation
description: Unity Animator (Mecanim) for game characters and vehicles - parameters set from code with cached hashes, transitions that feel responsive, waiting for a state to actually start, blend trees for locomotion, layers with Avatar Masks (wave while riding), humanoid foot and look IK, root motion, animation events, and building controllers from editor code. Use when a Unity character's animation is late, stuck, sliding or popping.
---

# Unity animation

## Parameters from code

```csharp
using UnityEngine;

public class RiderAnim : MonoBehaviour
{
    static readonly int Speed = Animator.StringToHash("Speed");
    static readonly int Lean  = Animator.StringToHash("Lean");
    static readonly int Crash = Animator.StringToHash("Crash");
    static readonly int Grounded = Animator.StringToHash("Grounded");
    [SerializeField] Animator anim;

    public void Tick(float speed01, float lean, bool grounded)
    {
        anim.SetFloat(Speed, speed01, 0.1f, Time.deltaTime);   // damped: no jitter from noisy input
        anim.SetFloat(Lean, lean, 0.05f, Time.deltaTime);
        anim.SetBool(Grounded, grounded);
    }
    public void OnCrash() => anim.SetTrigger(Crash);
}
```
- Hash names once; string lookups every frame are slower and a typo fails silently (Unity only logs "Parameter does not exist").
- **Triggers** stay armed until some transition consumes them. A trigger set while no transition can take it lingers and goes off later, out of context. Clear it with `ResetTrigger` once it no longer applies, or use a Bool you switch off yourself.

## Transitions that feel responsive

| Setting | For gameplay actions (jump, attack, crash) | For loops (idle ↔ run) |
|---|---|---|
| Has Exit Time | **off** (react now) | off, conditions on Speed |
| Transition Duration | 0.05–0.1 s | 0.15–0.25 s |
| Interruption Source | Current State or Next State, so a new action can cut in | None is fine |

"Animation starts late" is almost always Has Exit Time left on. Use **Any State** transitions only for things that can happen from anywhere (hit, crash, death) and untick *Can Transition To Self*, or it restarts every frame while the condition holds.

## Waiting for the state you triggered

The state changes on the *next* Animator update, not when you call `SetTrigger`. Wait for it properly:
```csharp
System.Collections.IEnumerator PlayAndWait(int trigger, int stateHash, int layer = 0)
{
    anim.SetTrigger(trigger);
    yield return null;                                                     // let the Animator update
    while (anim.GetCurrentAnimatorStateInfo(layer).shortNameHash != stateHash || anim.IsInTransition(layer))
        yield return null;                                                 // until fully in the state
    while (anim.GetCurrentAnimatorStateInfo(layer).normalizedTime < 1f)
        yield return null;                                                 // until it played once
}
```
For an exact frame (spawn the parcel when the hand opens) use an **Animation Event** on the clip calling a public method on the same GameObject, not a timer.

## Blend trees for locomotion

- 1D blend on `Speed`: idle (0), walk (0.3), run (1). Thresholds should match the real speeds of the clips so feet don't slide; tick *Compute Thresholds → Speed* to fill them from root motion.
- 2D Freeform Directional on `MoveX`/`MoveY` for strafing characters; 2D Simple Directional when there's one clip per direction.
- For a rider: a 1D tree on `Lean` (-1 left, 0 straight, 1 right) layered on top of pedalling or throttle.

## Layers and Avatar Masks

Base layer = whole body locomotion. An upper-body layer with an **Avatar Mask** (spine up) and weight 1 plays waving, phone checking or throwing while the legs keep riding. *Override* replaces the masked bones; *Additive* adds on top (good for breathing or recoil). Fade a layer in with `anim.SetLayerWeight(layer, w)` over a few frames instead of snapping.

## Humanoid IK

Tick **IK Pass** on the layer, then:
```csharp
void OnAnimatorIK(int layer)
{
    if (lookTarget) { anim.SetLookAtWeight(0.7f, 0.2f, 0.8f); anim.SetLookAtPosition(lookTarget.position); }

    // keep feet on sloped ground
    foreach (var goal in new[] { AvatarIKGoal.LeftFoot, AvatarIKGoal.RightFoot })
    {
        Vector3 foot = anim.GetIKPosition(goal);
        if (Physics.Raycast(foot + Vector3.up * 0.5f, Vector3.down, out var hit, 1f, groundMask, QueryTriggerInteraction.Ignore))
        {
            anim.SetIKPositionWeight(goal, 1f);
            anim.SetIKRotationWeight(goal, 1f);
            anim.SetIKPosition(goal, hit.point + Vector3.up * footHeight);
            anim.SetIKRotation(goal, Quaternion.FromToRotation(Vector3.up, hit.normal) * anim.GetIKRotation(goal));
        }
    }
}
```
Weight the feet by an animation curve (1 when planted, 0 mid-step) or the legs stay glued during the swing. Hands on handlebars: IK goals for `LeftHand`/`RightHand` on targets parented to the bike.

## Root motion

*Apply Root Motion* moves the character by the clip's own motion: feet never slide, but code controls speed less directly. Use it for heavy, deliberate characters and cutscenes; use in-place clips plus code movement for responsive player control (match playback speed to move speed). With root motion and a Rigidbody, implement `OnAnimatorMove` and set `rb.MovePosition(rb.position + anim.deltaPosition)` there.

## Building a controller from code

```csharp
#if UNITY_EDITOR
using UnityEditor.Animations;
public static class MakeRiderController
{
    [UnityEditor.MenuItem("Tools/Make Rider Controller")]
    public static void Make()
    {
        var c = AnimatorController.CreateAnimatorControllerAtPath("Assets/Anim/Rider.controller");
        c.AddParameter("Speed", AnimatorControllerParameterType.Float);
        c.AddParameter("Crash", AnimatorControllerParameterType.Trigger);
        var sm = c.layers[0].stateMachine;
        var ride  = sm.AddState("Ride");
        var crash = sm.AddState("Crash");
        var t = sm.AddAnyStateTransition(crash);
        t.AddCondition(AnimatorConditionMode.If, 0, "Crash");
        t.hasExitTime = false; t.duration = 0.05f; t.canTransitionToSelf = false;
        // ride.motion = AssetDatabase.LoadAssetAtPath<AnimationClip>("Assets/Anim/Ride.fbx");
    }
}
#endif
```
Useful for agents: the controller becomes reviewable code instead of a hand-wired graph.

## Check it

- Animator window in Play Mode shows the live state, parameters and transition progress.
- Play Mode test: set Speed 1, wait, assert the current state is Run; trigger Crash, wait with `PlayAndWait`, assert it ends.
- Clips imported from Blender: check loops and foot sliding before import (`character-rigging-retargeting` → `anim_check.py`), then *Loop Time* and *Loop Pose* in the clip import settings.

## Gotchas

- Animator on a disabled object doesn't update; re-enabling it resets to the default state unless *Keep Animator State On Disable* is ticked.
- *Culling Mode: Cull Completely* stops animation off screen, which also stops animation events and root motion off screen.
- Writing the same transform from code in `Update` loses to the Animator; write in `LateUpdate`.
- Humanoid retargeting needs the avatar mapping all green (`character-rigging-retargeting`).

Related: `unity-csharp-scripting`, `character-rigging-retargeting`, `blender-export-check` (FBX settings), `game-feel`.
