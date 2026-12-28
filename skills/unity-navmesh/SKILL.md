---
name: unity-navmesh
description: Unity AI navigation with the AI Navigation package - baking a NavMeshSurface (in the Editor or at runtime for generated levels), NavMeshAgent settings, chasing without re-pathing every frame, checking a target is reachable, NavMeshLinks for jumps and gaps, obstacles, areas and costs, and driving animation from the agent. Use when enemies, pedestrians or traffic in a Unity game need to walk around a level.
---

# Unity NavMesh

Unity 6 uses the **AI Navigation** package (`com.unity.ai.navigation`, 2.x). The old Navigation window bake is gone; bake with a `NavMeshSurface` component.

## Setup

1. Add `NavMeshSurface` to an empty object (or the level root). Pick the **Agent Type** (radius, height, max slope, step height in Window → AI → Navigation → Agents).
2. *Collect Objects*: All, Volume (only inside a box: good for big levels), or Children. *Use Geometry*: Render Meshes or Physics Colliders (colliders are usually simpler and closer to what blocks movement).
3. Press **Bake**. The blue overlay is where agents can stand.
4. Add `NavMeshAgent` to characters. Set speed, angular speed, acceleration, stopping distance, and *Obstacle Avoidance* quality.

One `NavMeshSurface` per agent type: a car needs a wider radius than a pedestrian, so traffic and people bake separately.

## Move and chase

```csharp
using UnityEngine;
using UnityEngine.AI;

[RequireComponent(typeof(NavMeshAgent))]
public class Chaser : MonoBehaviour
{
    [SerializeField] Transform target;
    [SerializeField] float repathEvery = 0.25f, repathIfMoved = 0.5f;
    NavMeshAgent agent; float nextRepath; Vector3 lastGoal;

    void Awake() => agent = GetComponent<NavMeshAgent>();

    void Update()
    {
        if (Time.time < nextRepath) return;
        nextRepath = Time.time + repathEvery;
        if ((target.position - lastGoal).sqrMagnitude < repathIfMoved * repathIfMoved) return;
        lastGoal = target.position;
        agent.SetDestination(lastGoal);              // async path; agent.pathPending is true meanwhile
    }

    public bool Arrived =>
        !agent.pathPending && agent.remainingDistance <= agent.stoppingDistance &&
        (!agent.hasPath || agent.velocity.sqrMagnitude < 0.01f);
}
```
- Calling `SetDestination` every frame for many agents wastes CPU and can make them stutter. Re-path on a timer and only when the goal moved.
- `remainingDistance` is `Infinity` until the path is known; check `pathPending` first (as `Arrived` does).
- Spread timers (`nextRepath = Time.time + Random.value * repathEvery` at start) so 50 agents don't all path on the same frame.

## Is the target reachable?

```csharp
static readonly NavMeshPath scratch = new NavMeshPath();

public static bool IsReachable(NavMeshAgent agent, Vector3 goal, out Vector3 snapped)
{
    snapped = goal;
    if (!NavMesh.SamplePosition(goal, out var hit, 2f, agent.areaMask)) return false;  // nearest point on the mesh
    snapped = hit.position;
    return agent.CalculatePath(snapped, scratch) && scratch.status == NavMeshPathStatus.PathComplete;
}
```
`PathPartial` means the agent would walk to the closest point and stop: treat it as unreachable for gameplay decisions (give up the chase, pick another spot). Use `SamplePosition` before spawning agents too; an agent placed off the mesh can't move and logs "not close enough to the NavMesh".

## Levels made at runtime

```csharp
[SerializeField] NavMeshSurface surface;
void OnLevelGenerated() => surface.BuildNavMesh();            // full bake, blocks for a moment
// after small changes: surface.UpdateNavMesh(surface.navMeshData) returns an AsyncOperation
```
Bake once after generation, not per piece. For a big streamed city, bake each chunk with its own surface (Volume collection) and connect chunks with links.

## Links, obstacles, areas

- **NavMeshLink**: connects two points the bake couldn't (a jump down, a gap, a ladder, a door between chunks). Set *Bidirectional* and *Width*. When an agent is on a link, `agent.isOnOffMeshLink` is true; play a jump animation, move it yourself, then call `agent.CompleteOffMeshLink()`.
- **NavMeshObstacle** for things that move (a parked car, a crate): *Carve* cuts a hole in the mesh so paths go around it. Carve only obstacles that stop for a while (*Carve Only Stationary*); carving every frame is costly. Moving obstacles without carve are avoided locally but not planned around.
- **Areas and costs**: mark road as cost 5 and pavement as 1 (*NavMeshModifier* → Override Area) so pedestrians prefer pavements but can still cross. `agent.areaMask` limits where an agent may go at all.

## Animation from the agent

Let the agent compute, but drive visuals yourself:
```csharp
anim.SetFloat(SpeedHash, agent.velocity.magnitude / agent.speed, 0.1f, Time.deltaTime);
```
For root-motion characters set `agent.updatePosition = false`, apply root motion in `OnAnimatorMove`, and set `agent.nextPosition = transform.position` so the two don't drift apart.

## Check it

- Scene view with the AI Navigation overlay: show the NavMesh and agent paths.
- Play Mode test: place an agent and a goal, wait up to N seconds, assert `Arrived`; assert `IsReachable` is false for a point on a rooftop with no link.
- With 50+ agents, profile on the target device and lower *Obstacle Avoidance* quality for background characters.

## Gotchas

- Rebake after moving level geometry in the Editor; the NavMesh doesn't follow.
- Agent radius bigger than a gap means no path through it; bake per agent type.
- Two agents with the same avoidance priority push each other in circles at doorways: give leaders a lower priority number.
- NavMesh agents and a dynamic Rigidbody on the same object fight; make the body kinematic.

Related: `game-ai` (when to use a navmesh vs grid A*), `ai-behavior-trees-utility-ai` (deciding where to go), `unity-animation`, `unity-physics`.
