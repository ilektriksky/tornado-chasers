# Next steps

What to do next, in order. Keep it short: when a step is done, delete it here and add it to **Shipped** in [BACKLOG.md](BACKLOG.md).

## Now: the ten-feature sprint (picked 2026-12-13)

The owner picked all ten ideas offered on 2026-12-13 and said to carry on in the next session if this one runs out. Build in this order, one commit (pushed) per feature, and tick each off here as it ships. Graphics and realism lead; speed work is there to make room for them (see [LEARNINGS.md](LEARNINGS.md)).

- [x] 1. Freeze still things, cheaper shadows: shipped as batching + fog culling (draw calls at HQ 995 → 685). Freezing matrices was measured and skipped (0.45 ms → 0.29 ms, not worth it); shadows already only cover ±70 m around you and a smaller map would look worse.
- [x] 2. Better lightning
- [x] 3. Tornado types (multi-vortex, rain-wrapped, stovepipe)
- [x] 4. Rival tornado (Be the Tornado)
- [x] 5. Lake and waterspout (Be the Tornado; the lake is a fixed spot, no `R()`)
- [ ] 6. Weather probes (Storm Chaser)
- [ ] 7. Scout drone (Storm Chaser)
- [ ] 8. Dashcam view
- [ ] 9. Real storm motion (SW to NE, cyclic tornadoes, gusts on the truck)
- [ ] 10. Smart AUTO graphics + speed meter

Details of each are under **Picked** in [BACKLOG.md](BACKLOG.md).

Still waiting from the last sprint: the kids' play-test of Be the Tornado (is FIGHT BACK too hard or too easy? tune `fightDrain`), and a check on the iPhone 17 Pro Max of everything since night mode.

## Known rough edges (small fixes, do when nearby)

- The light bar sits a little high on the Dually and Ironclad: it lands on the tallest thing on the roof (antenna, amber light).
- Lit windows: the gas station has none (its glass wasn't picked up by the mask script), the fire station barely glows, and the modern office's lit patches don't line up exactly with its window grid.
- Garage points are saved per browser, so each device keeps its own bank.
- The supercell's hail is white sparks and reads a bit like snow; real hail streaks and bounces would look better.

## After that

See **Roadmap** in [BACKLOG.md](BACKLOG.md).
