---
name: game-art-style
description: Choose a game's art style early and on purpose. Read when starting a new game or a big visual refresh (Last Chamber, Snorefire, Kitten Boom, Tapau Run), or before asking an image model for game art. Lists 10 common styles with the genres they suit, and a method for comparing 3–5 styles on the same screen before committing.
---

# Choosing a game art style

Source: "10 art styles to know before making a small AI game" (@luxiya0102, Dec 2026), plus how to apply it to Chen's games.

The same match-3 can feel like a different product in a different style. Style sets who the game is for, how it feels, how much the art costs to make, and whether people recognise it in a store or a feed. Pick it at the start: it is part of the design, not a skin added at the end.

## The 10 styles

| Style | Feels | Suits |
|---|---|---|
| 3D toy | round, plump, tactile, rich materials | match, sort, merge |
| Pixel retro | instantly recognisable, nostalgic | adventure, management sims, puzzles |
| Hand-drawn picture book | warm, detailed, story-like | cosy, story, exploration |
| Flat illustration | clean, information is clear | light puzzle, brain games |
| Clay | soft, handmade | stress relief, shaping, creative toys |
| Low poly | geometric, strong sense of space | building, management sims |
| Minimalist | fewest elements that still show the rule | logic and clever puzzles |
| Japanese cosy | soft palette, comfortable | farming, raising, idle |
| Chinese ink wash | empty space, mood | cultural themes, exploration, narrative puzzles |
| Miniature / diorama | tiny detailed worlds | exploration, management, collecting |

These are starting points, not rules. A strong mismatch (cute style, harsh game) can also be a hook if it is deliberate.

## Method: same screen, several styles

1. Freeze the gameplay, the layout and the interaction first (wireframe or greybox of one key screen: for a card game the table mid-round; for Tapau Run a street with a delivery in progress).
2. Make 3–5 versions of only that screen, changing style and nothing else. Use the same prompt skeleton for each so only the style words differ.
3. Put them side by side at phone size and at store-thumbnail size.
4. Score each 1–5 on:
   - **Fit**: does it make the core action clearer (can you read card values, dice faces, whose turn)?
   - **Recognisable**: would it stand out in a feed or store row next to competitors?
   - **Asset cost**: how many assets does the full game need in this style, and can you make them consistently (AI, kit-bash, or by hand)?
   - **Room to grow**: new characters, seasons, cosmetics without breaking the look.
5. Pick on the total, not the single prettiest screenshot.

## Rules

- Lock a short style sheet once chosen: palette (5–7 colours), line or edge treatment, lighting, 2–3 reference images, and words to avoid in prompts. Every asset is checked against it.
- AI images drift: generate in batches from the same reference, and reject anything off-sheet rather than "fixing it later".
- UI follows `web-design-taste` (type, spacing, motion) but takes colours and shapes from the game's style sheet.
- Never copy a recognisable existing game's look, characters or logo; aim for an original look in a style family.
- Unity / Tapau Run already has an art bible (`docs/14-art-bible.md` in the tapau-run repo). Use this skill only to test changes against it.
