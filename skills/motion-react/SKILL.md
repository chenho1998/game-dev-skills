---
name: motion-react
description: Motion 15 (formerly Framer Motion) for React and plain JS games and sites. Use for card flips, dealing, layout moves between hand and table, enter/exit of cards and dialogs, drag to reorder, springs, gestures and imperative sequences with useAnimate.
---

# Motion for React games

MIT, very active. Import from `motion/react` (React) or `motion` (plain JS). `framer-motion` imports are the old name; switch to `motion/react`.

## Core patterns

```jsx
import { motion, AnimatePresence, LayoutGroup, MotionConfig } from 'motion/react'

<MotionConfig reducedMotion="user">            {/* honour OS reduced motion */}
  <LayoutGroup>
    <AnimatePresence mode="popLayout">
      {hand.map(card => (
        <motion.div
          key={card.id}
          layoutId={card.id}                      // same id in hand and on table = it flies between them
          initial={{ opacity: 0, y: -40, rotate: -8 }}
          animate={{ opacity: 1, y: 0, rotate: 0 }}
          exit={{ opacity: 0, scale: 0.9 }}
          transition={{ type: 'spring', visualDuration: 0.35, bounce: 0.25 }}
          whileHover={{ y: -8 }}
          whileTap={{ scale: 0.96 }}
        />
      ))}
    </AnimatePresence>
  </LayoutGroup>
</MotionConfig>
```

- **Move a card from hand to table:** render it in the new parent with the same `layoutId`; Motion animates the jump. Wrap both areas in one `LayoutGroup`.
- **Enter/exit:** children of `AnimatePresence` need stable `key`s. `mode="popLayout"` lets the rest reflow while one leaves; `"wait"` plays exit before the next enters (good for round banners).
- **Stagger a deal:** parent `variants` with `transition: { delayChildren: stagger(0.05) }`, children use the same variant names.
- **Card flip:** `animate={{ rotateY: faceUp ? 180 : 0 }}` on the wrapper, `style={{ transformStyle: 'preserve-3d' }}`, faces with `backfaceVisibility: 'hidden'`.

## Sequences (dice, revolver, reveals)

```jsx
import { useAnimate } from 'motion/react'
const [scope, animate] = useAnimate()

async function spinCylinder(steps) {
  await animate(scope.current, { rotate: `+=${360 * 2 + steps * 60}` }, { duration: 1.6, ease: [0.16, 1, 0.3, 1] })
  await animate('.chamber.hit', { scale: [1, 1.3, 1] }, { duration: 0.25 })
}
// <div ref={scope}>...</div>  selectors are scoped to this element
```

`animate` returns a promise-like control (`.then`, `.stop()`, `.speed`, `.time`). Use it for local presentation order only; game state never waits on it.

## Numbers and continuous values

`useMotionValue`, `useSpring`, `useTransform` drive styles without React re-renders, e.g. a score counter: spring a motion value to the new score, `useTransform(v => Math.round(v))`, render with `<motion.span>{rounded}</motion.span>`. `useMotionValueEvent` reacts to changes; `useAnimationFrame` for per-frame logic.

## Drag

`drag`, `dragConstraints={tableRef}`, `dragSnapToOrigin`, `onDragEnd={(e, info) => …}` (use `info.point` / `info.velocity` to decide the drop slot). `Reorder.Group` + `Reorder.Item` for sorting a hand.

## Plain JS (no React)

```js
import { animate, stagger, spring } from 'motion'
animate('.card', { y: [-40, 0], opacity: [0, 1] }, { delay: stagger(0.05), type: spring, bounce: 0.2 })
```

## Performance

- Animate transforms and opacity; Motion runs them on the compositor where it can.
- Bundle: `LazyMotion` + `domAnimation` + the `m` component cuts the initial size when only basic animations are needed.
- Many identical cards: keep props stable, avoid re-creating `variants` objects every render.

## Paid parts

Motion+ (examples, premium APIs, AI kit extras) is paid and not needed. The free `npx motion-ai` skill and the docs MCP server (`https://mcp.motion.dev`) give an agent current docs.
