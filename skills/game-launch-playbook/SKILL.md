---
name: game-launch-playbook
description: What happens after the first playable build of a small game, from polish to tests to finding players. Read when a game "works" and the question is whether to ship it, how to test it, where retention or ads fit, or where the next players come from. Based on a former Tencent game publisher's notes on WeChat mini games, applied to Chen's web and Steam games.
---

# From first build to a game that lasts

Source: "If you can bear this loneliness, you can make WeChat mini games" (@tracyyun66, Dec 2026). WeChat-only details are marked; the rest applies to any small game.

AI gets you from "an idea I can't build" to "a game people can open" in days. Everyone else can get there too, so that point is now ordinary. Earning money means getting into the top slice, and most of the work, and the waiting, sits between those two points. Many developers spend years there.

## 0. Why this game?

- Would you play it yourself? If you would not, others probably will not either.
- Can you finish it? A huge competitive game as a solo project has already failed.

## 1. The first version is the start: polish

- AI turns months of building into days. The bar for feel and quality does not drop.
- Watch a new player: if they get stuck on the first screen, add onboarding. If a hit feels "a bit off", tune it and try it again in a real round.
- Solo projects often ship odd, "plastic" UI. Follow `web-design-taste` and the game's art style sheet (`game-art-style`).
- One polished game for 3–12 months beats many quick ones.

## 2. Test in order: tech, then retention, then money

**Tech test.** Stutter, frame drops, phone heating, crashes, device compatibility. A game that runs hot after one minute or crashes after two is not ready, however good the idea. (In the author's review of dozens of player-made games, over half ran hot.) Use `game-playtesting` and test on a mid-range phone for 10+ minutes.

**Retention test.** Of 100 people who play on day 1, how many come back on day 2 (D1)? Casual games watch D1 most; longer games also D3, D7, D14. Plan 7–14 days to watch a test group. Design for it from the start: why would today's player come back tomorrow?
- Add analytics events before the test: game start, each level or round end, where players quit, session length. Check the data arrives before inviting anyone.
- Poor retention: change the build and test again. This loop can take a month or half a year; a game that never lifts is cut.

**Money test** (only after retention passes). For ad-funded games, test ad placements inside real rounds: does a player who needs something (a reroll, an extra card, a shovel) choose to watch a rewarded ad? Does an ad shown while they are thinking make them quit?

## 3. After launch, every day is an exam

Read player feedback, look at what they actually play and where they stop, ship the next version, then check whether it fixed the problem and whether the new feature gets used. New channels each have their own rules, materials and sometimes builds.

## 4. Getting players is the second half

- Your first batch of players is precious, even if it is 300 people. Have onboarding, levels, ad placements and analytics ready before they arrive. (WeChat: the official new-game "seed" traffic plan gives the first batch; good numbers can earn more.)
- Then answer: when that wave ends, where does the next batch come from? Community playtests, short videos on several platforms, ongoing publishing and brand work. One person now does what brand, ops and business teams used to.
- For Chen's games: web party games can use itch.io, web game portals, Reddit and Discord groups, and short clips (`remotion-trailers`, `gifenc-share-gifs`); Tapau Run follows its Steam plan docs (wishlists, festivals).

## Expectations

- Trying out whether AI can make a game: build what you like in a week or two.
- Trying to earn from it with no experience: give it six months to a year to learn these steps.
- Even after all of it, a game can fail. Most successful developers repeat this 10–20 times before one works.

## WeChat mini game notes (only if targeting WeChat)

- Main package 4 MB: load music and big assets from sub-packages or the network.
- Pause audio before rewarded ads and resume in `onClose`; handle calls and alarms with `wx.onAudioInterruptionBegin` / `End`.
