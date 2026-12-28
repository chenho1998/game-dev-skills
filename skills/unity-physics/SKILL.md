---
name: unity-physics
description: Unity physics for games, 3D (PhysX) and 2D (Box2D) - which body type to use, moving with forces in FixedUpdate, ground checks that ignore triggers, moving platforms, layers and the collision matrix, raycasts without garbage, joints, one-way platforms, and fixing tunnelling and jitter. Use when something in a Unity game moves, collides, falls through the floor or jitters.
---

# Unity physics

Unity 6 renamed the velocity API: `Rigidbody.linearVelocity`, `linearDamping`, `angularDamping` (old `velocity`/`drag` still compile with a warning). Same for `Rigidbody2D`.

## Pick the body

| You want | 3D | 2D |
|---|---|---|
| Pushed by forces and collisions (crates, ragdolls, a ball) | Rigidbody, *Is Kinematic* off | Rigidbody2D *Dynamic* |
| Moved by your code, pushes dynamic things, isn't pushed back (lifts, doors, moving platforms) | Rigidbody, *Is Kinematic* on, move with `MovePosition` | *Kinematic* |
| Never moves (level) | Collider only, no Rigidbody | Collider only, or *Static* |
| Player you control precisely | `CharacterController`, or a dynamic Rigidbody with your own rules | Dynamic with tuned gravity, or Kinematic + `Slide` |
| Detect overlap, no collision | Collider with *Is Trigger* | same |

Moving a collider that has no Rigidbody by changing its transform every frame is expensive and doesn't push things properly: give it a kinematic Rigidbody.

## Move in FixedUpdate, read input in Update

```csharp
using UnityEngine;

[RequireComponent(typeof(Rigidbody))]
public class RiderBody : MonoBehaviour
{
    [SerializeField] float accel = 30f, maxSpeed = 8f;
    Rigidbody rb; Vector2 input;
    UnityEngine.InputSystem.InputAction move;

    void Awake()
    {
        rb = GetComponent<Rigidbody>();
        rb.interpolation = RigidbodyInterpolation.Interpolate;
        move = UnityEngine.InputSystem.InputSystem.actions.FindAction("Player/Move", true);
    }
    void Update() => input = move.ReadValue<Vector2>();   // read input per frame, use it per physics step

    void FixedUpdate()
    {
        Vector3 wish = new Vector3(input.x, 0, input.y).normalized * maxSpeed;
        Vector3 flat = Vector3.ProjectOnPlane(rb.linearVelocity, Vector3.up);
        Vector3 change = Vector3.ClampMagnitude(wish - flat, accel * Time.fixedDeltaTime);
        rb.AddForce(change, ForceMode.VelocityChange);   // reach target speed, never exceed it
    }
}
```
- `ForceMode.Force` for continuous pushes (engine), `Impulse` for one-off hits (explosion), `VelocityChange`/`Acceleration` when mass shouldn't matter.
- Turn on **Interpolate** for anything the camera follows, or it stutters because physics runs at 50 Hz and rendering at 60–144.
- Don't set `transform.position` on a dynamic body; use `rb.MovePosition` / `rb.position` for teleports.

## Ground check that ignores triggers

```csharp
[SerializeField] LayerMask groundMask;
[SerializeField] float probeRadius = 0.25f, probeDistance = 0.15f;
readonly RaycastHit[] hits = new RaycastHit[4];

bool IsGrounded()
{
    Vector3 origin = transform.position + Vector3.up * (probeRadius + 0.05f);
    int n = Physics.SphereCastNonAlloc(origin, probeRadius, Vector3.down, hits,
                                       probeDistance + 0.05f, groundMask, QueryTriggerInteraction.Ignore);
    for (int i = 0; i < n; i++)
        if (Vector3.Angle(hits[i].normal, Vector3.up) < 50f) return true;   // walkable slope only
    return false;
}
```
A sphere cast is steadier than a single ray on edges and bumps. `QueryTriggerInteraction.Ignore` stops pickup and checkpoint triggers from counting as floor.

## Moving platforms

Make the platform a kinematic Rigidbody moved with `MovePosition` in `FixedUpdate`. For a `CharacterController` player, add the platform's movement this step to the player's own move (`platformDelta = rb.position - lastPosition`). Parenting the player to the platform also works for simple cases, but breaks if the platform scales or rotates oddly.

## Layers and the collision matrix

- Put things on layers by role: `Player`, `Enemy`, `Ground`, `Pickup`, `Projectile`, `Ragdoll`.
- Project Settings → Physics → Layer Collision Matrix: untick pairs that never need to collide (Pickup–Pickup, Projectile–Projectile). Fewer pairs = less work and fewer surprises.
- Every query takes a `LayerMask`; set masks in the Inspector rather than building them from strings.

## Raycasts and overlaps without garbage

- `Physics.Raycast(origin, dir, out hit, dist, mask)` for one hit.
- `RaycastNonAlloc`, `SphereCastNonAlloc`, `OverlapSphereNonAlloc` with a reused array for many; results aren't sorted, sort by `distance` if order matters.
- Tapping or clicking an object: `Camera.main.ScreenPointToRay(pointer)` then raycast against a `Clickable` layer.
- Many queries a frame (crowds, bullets): `RaycastCommand.ScheduleBatch` runs them on jobs.

## Joints in one table

| Joint | Use |
|---|---|
| Fixed | glue two bodies, breakable with *Break Force* |
| Hinge | doors, wheels, flaps (limits, motor, spring) |
| Spring | bouncy links, soft attachments |
| Configurable | anything else (ragdolls, custom constraints) |
| Character | ragdoll limbs |

For vehicles use `WheelCollider` (suspension and tyre friction) or a raycast-wheel controller you write; joints are wrong for wheels on a car.

## 2D

- Rigidbody2D *Dynamic* for a platformer hero: raise **Gravity Scale** (2–4) and fall faster than you rise for a snappy jump; set *Collision Detection* to Continuous and *Interpolate* on.
- Ground check: `rb.IsTouching(groundFilter)` with a `ContactFilter2D` that has a layer mask and a normal angle range (only floors, not walls). It uses contacts the physics step already found, so it's cheap.
- Kinematic Rigidbody2D in Unity 6 can call `rb.Slide(velocity, Time.fixedDeltaTime, slideMovement)`, which handles slopes and walls for a code-driven character.
- One-way platforms: `PlatformEffector2D` with *Use One Way* on the platform's collider (and *Used By Effector* ticked).
- Don't mix 2D and 3D components: a `BoxCollider` never touches a `BoxCollider2D`.

## Fixing common problems

| Symptom | Fix |
|---|---|
| Fast things go through walls | *Continuous* (or *Continuous Dynamic* on the fast one, *Continuous Speculative* for spinning), thicker colliders, or raycast ahead for bullets |
| Jitter when the camera follows | Interpolate on the body; move the camera in `LateUpdate`; never move the body in `Update` |
| Stacks wobble and explode | keep mass ratios under ~10:1, more solver iterations (`rb.solverIterations`), avoid tiny colliders |
| Player sticks to walls | physics material with 0 friction on the player (*Friction Combine: Minimum*) |
| Bodies fall asleep floating | something moved the collider without waking the body: use `rb.WakeUp()` or move via the Rigidbody |
| Scale problems (floaty or twitchy) | keep 1 unit = 1 m; a 100-unit-tall character feels like it falls in slow motion |

## Check it

- Turn on Physics Debugger (Window → Analysis) to see colliders, contacts and queries.
- Play Mode test: drop a body on the floor for 2 s of `WaitForFixedUpdate` and assert it rests at the expected height; fire a fast projectile at a thin wall and assert it hits.
- Profile the Physics module on the target phone when many bodies are active.

Related: `unity-csharp-scripting`, `unity-navmesh` (AI movement on top of physics), `rapier-physics` (the same ideas on the web), `game-feel`.
