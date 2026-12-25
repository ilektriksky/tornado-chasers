# Learnings

Things that were not obvious and cost time to find out. Add one when a bug or a test surprises you; say what happened and what to do instead.
Rules that describe how the game works belong in [CLAUDE.md](../CLAUDE.md); this file is for the why and the traps.

## Working with the owner and the kids

- **Priority is balance, not raw speed** (owner, 2026-12-13): the kids want good graphics and realism; the game just has to perform well enough. Speed work is worth it when it buys room for better looks (no visible loss), not as a goal on its own. Don't recommend performance over graphics/realism by default.
- The owner tests on an **iPhone 17 Pro Max**. Fancy mode was slow there at EF3 and up, worse as debris piled up (2026-12-12). Anything that adds draw calls, shadows or per-frame CPU work needs a phone thought.
- Bridger (6) asks for things in his own words ("make it look better!", "be the tornado", rope tornadoes, big rigs). Requests from the kids are noted in CLAUDE.md next to the feature so they aren't undone.
- The owner likes **a list of 5 ideas with at least 2 graphics ones**, then picks by number. Give a recommendation, keep each idea to a few plain sentences.

## Rendering (three.js r128)

- **EffectComposer with an MSAA render target has pixel ratio 1.** Passing the renderer's pixel ratio to it doubled the resolution. Use the composer's own ratio (`cpr0`) times `resScale`.
- **Frame-time targets must be reachable at 60 Hz.** A "good" threshold of 15 ms can never be hit on a 60 Hz screen, so resolution never climbed back. `adaptRes` uses < 18.5 ms for 5 s.
- **Flying debris casting shadows doubled the draw calls** of a big storm. Debris now casts none, and is capped at 160.
- **Draw calls are the lever, not matrix updates** (measured 2026-12-13): a chase frame made ~1000 draw calls (poles alone 254), while updating all 6000 object matrices took 0.45 ms. Batching identical standing props and skipping props past the fog cut calls ~31% with no visible change. Measure with `renderer.info.render.calls` after one `renderer.render` (set `info.autoReset=false`).
- **Prefer one draw call for many small things:** the debris swarm is one instanced mesh moved entirely in the vertex shader; stumps are one `InstancedMesh`; each building wreck is one merged mesh with vertex colours.
- **Self-lit `ShaderMaterial`s ignore scene lights**, so night mode had to dim the storm shaders itself (`uLit`).
- **Lambert lighting is per vertex**, so truck headlights on the big ground mesh looked blotchy. They are drawn per pixel in the ground and grass shaders instead.
- **`PMREMGenerator.fromScene` renders into an RGBE target.** A custom `ShaderMaterial` in that scene must end with `gl_FragColor=linearToOutputTexel(gl_FragColor)`, or the environment map decodes as huge values and every PBR model turns white.
- **`scene.environment` only lights `MeshStandardMaterial`.** Lambert ignores it, so the sky lighting only reaches textured GLB parts.
- **No sRGB output in this renderer.** `prepModel` converts glTF linear colours to sRGB and marks textures Linear so models match the hand-made materials. Shiny PBR with no env map bloomed to white, which is why untextured parts became Lambert.
- **GLB clones share materials.** Change a material for one object (lit windows, paint) only on a clone, and give a patched clone a `customProgramCacheKey` so three.js doesn't reuse the unpatched program.
- **Masks made from glTF atlases need `flipY=false`** to line up with the model's UVs.
- **Noise that turns at different speeds winds up.** `angle + time*speed(h)` looks fine for the first seconds and after a minute is a stack of tight rings. Every screenshot test before 2026-12-25 ran at a small `game.time` and missed it. Test looks at `game.time` 100 or more. Turning the pattern as one piece fixes the rings but looks solid (the owner spotted it at once): blend two sheared copies that restart out of step (`swirl`).
- **A texture that drifts with time needs `RepeatWrapping`.** The sky photo was clamped, so a wedge of smeared stripes grew across the sky as `game.time` rose (15% of the horizon after 100 s).
- **`cameraPosition` is 0 in Lambert, Basic and Points shaders** (three.js r128 only sets it for Shader, Phong, Toon and Standard materials). The shared fog chunk now builds the view vector from `mvPosition` and `viewMatrix`.
- **A see-through layer drawn after the funnel tints it even when it is behind.** The cloud deck was drawn last and greyed the funnel; a flying tree in front of the deck then looked white, because it blocked the deck and showed the true funnel colour. When something looks oddly bright, check what is missing there.
- **Fog on a see-through sprite or layer high in the sky makes it pale**, because fog goes toward the horizon colour and the sky behind is dark. Scud has fog off; the fog colour darkens with view height.
- **To find which layer draws an artifact, hide them one at a time** (`t.layers[i].m.visible=false`, `t.dbr`, `t.scud`, `t.pts`) and for a two-sided layer zero the alpha of one face. Don't set `visible=true` on the core shells in Fancy: `updateTornadoVisual` hides them.
- **Storm layers don't write depth**, so `renderOrder` decides what covers what. The rain curtain is split into a far and near wall so rain behind a tornado never paints over it.

- **A `rep()` anchor can match twice on one line** (the menu handlers repeat `querySelectorAll('[data-s]')` inside themselves). Use a longer anchor; the patch helper asserts the count, so nothing is half-applied.
- Raymarching inside a mesh only works for rays that hit one of its faces. `STORM_GEO` is an open tube (no caps), so from above, rays that go out through the open bottom draw nothing. The debris cloud uses a capped cylinder and works out the exit point itself. Also: `PointsMaterial` has one size for all its points, so puffs that need to be much bigger (scud) get their own Points.

## World and gameplay

- **`buildWorld` uses a seeded `R()`.** One extra `R()` call anywhere before the end moves every tree, hay bale and cow. New things use fixed spots, or go after the last `R()` call; runtime effects use `Math.random`.
- **Keep the funnel bend in step:** `bendAt` in JS and `bendXZ` in GLSL must match, or debris and rockets drift off the visible funnel. New shaders that follow the funnel (the debris swarm) include `BEND_GLSL` and get the same uniforms.
- **Use `t.fx` (EF capped at 6), not `t.ef`, for forces and damage**, so the EF10 stays beatable. Change looks freely, but leave the hit zone (`coreR`) alone.
- **Module-level state must be reset per game.** `NIGHT.black` stayed true after one blackout, so the next game's blackout never fired. Reset per-game flags in `buildWorld` or `startGame`.

## Testing in headless Chromium

- **Headless can be extremely slow:** in one run only ~1.6 game seconds passed in 6 real ones, so a fresh tornado hadn't touched down (`grow` < 0.9 means it captures nothing). Set `t.age=10;t.grow=1` and jump timers (`c.scan`, `CLEAR.fx[i].t`) instead of waiting. A test that teleports a tornado must also set `t.pSpeed`, or the per-distance work (scars, flattened crops) never runs.
- **Game time runs slowly headless** (low frame rate, capped `dt`). Timed effects look broken when they're just slow: wait longer, or jump their timers forward in the test.
- **Reloading the page fires `pagehide`**, which saves the garage over anything a test put in localStorage. Set state through `__game` instead of localStorage plus reload.
- **The Rampage camera has its own `camera.lookAt(lookAt)`.** A test hook that overrides the camera must patch every occurrence, not only the chase camera's.
- **Real GPU headless on this Mac:** launch the Chromium in `ms-playwright` with `--use-angle=metal --enable-gpu --ignore-gpu-blocklist` and it runs at 60 fps on the M1 Max. Much better than SwiftShader for timing and long tests. Time a frame with `renderFrame()` + a 1-pixel `readPixels`, averaged.
- **Reach inside the closure:** route `index.html` and add `window.__ev=s=>eval(s);` in front of `window.__game={`. `page.wait_for_function` never fired there; poll with `evaluate`.
- **A frozen test camera must also move the sky** (`sky.position.copy(camera.position)`), or the far plane clips the sky dome into a pale disc that looks like a bug.
- **A cross-origin stylesheet hides its fonts** from `performance.getEntriesByType('resource')`, so `sw.js` reads the font URLs out of the CSS. Fonts also need CORS responses; an opaque cached copy fails.
- Menu buttons can be hidden or covered: click them with `element.click()` in `evaluate` rather than Playwright's click.
- For screenshots of something specific, move the camera there and hide traffic: a big rig parked in front of the camera ruined the first night shots.
- **Check a field name is free before adding it to a tornado:** `t.type` already holds the dust particle type list; writing a string there made every tornado invisible with no error. Grep `t.<name>` first.
- **Don't append a `//` comment to a long one-line statement mid-line:** the comment swallows the rest of the line. A tornado spawn lost its `x=...;z=...` that way and every tornado touched down at (0,0); the syntax check passed. Put the comment at the very end of the line or on its own line.
- The scratchpad can be partly cleaned between sessions (seen 2026-12-16: the venv's `pyvenv.cfg` and parts of Playwright were gone, and so was `shot.py`, which holds the Chromium path). Don't patch it: delete the venv, make a new one and `pip install playwright==1.60.0`. The Chromium binary in `~/Library/Caches/ms-playwright` survives.
- **Don't raymarch from the walls of a bent mesh.** Choosing the front or back wall breaks when the camera is near the wall (hard edges, blocky tearing). Use a screen quad, and work out the ray's start in the shader.
- **Test the look with the camera where the player's really is**, with every truck, driving in from outside: fixed test cameras missed the tearing the owner found in a minute.
- **Pin AUTO when timing** (`adaptRes=()=>{}`, set `autoL`): slow test frames make it switch effects off, and you time a scene without them.
