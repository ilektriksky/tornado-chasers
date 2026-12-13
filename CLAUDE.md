# Storm Chaser: notes for Claude

A 3D browser game the repo owner is building for their two young sons. You drive a storm chasing truck into tornadoes, scan them with fireworks, then knock them out with an absorber trailer. Loosely inspired by the idea of the movie *Twisters*, but original: don't use the film's characters, names, logos or story.

Keep it fun and forgiving for a young child. **Rookie** mode, the default, is tuned for the youngest and has no game over. Don't make Rookie harder without asking.

## How it's built

- **One file:** `index.html` holds the HTML, CSS and all the JavaScript. There is no build step and no package.json. Serve the folder over http to play (e.g. `python3 -m http.server`). Opened from `file://` the GLB models can't load, so the game falls back to the procedural models.
- **three.js r128**, loaded from cdnjs, plus six r128 `examples/js` scripts from jsDelivr for bloom (`EffectComposer`, `RenderPass`, `ShaderPass`, `UnrealBloomPass`, `CopyShader`, `LuminosityHighPassShader`). Keep CDN URLs pinned to exact versions. These are global (UMD) scripts, not ES modules.
- **Hosting:** GitHub Pages from `main`, root folder (`.nojekyll` is present). The same file is also published as a private claude.ai artifact. Artifact pages only allow scripts from cdnjs, jsDelivr, unpkg and a few other CDNs, and fonts from Google Fonts, so don't add other hosts.
- **Fonts:** Bungee (display) and Nunito (body) from Google Fonts.

### Map of `index.html`

The script is split into sections, each marked by a `// ================= NAME` banner. Search for the banner.

| Section | What it does |
|---|---|
| RENDERER / SCENE | Renderer, camera, lights, fog |
| TEXTURES / MATERIALS | Canvas textures, the `M(color)` material cache, shared geometries, and helpers `box`, `cyl`, `prism`, `mesh` |
| GROUND | 1024px canvas texture for fields, roads and town. Tornado scars and rubble are drawn onto it (`scarAt`), and it re-uploads at most every 0.3s |
| (after GROUND) | Storm sky dome shader, camera-following rain streaks (`updateRain`) |
| TERRAIN | `bakeTerrain(farms, flats)` builds a 257² heightmap (roads, town, HQ, farmyards and `SPOTS` are flat) and displaces the ground mesh. Call `hAt(x,z)` for the ground height anywhere |
| GRASS & CROPS | One instanced shader mesh that wraps around the camera. It reads color from the ground texture and height from the heightmap texture |
| GLOW & GRAPHICS QUALITY | Bloom composer, `applyQuality('high'|'low')`, `renderFrame()` |
| WORLD PROPS | Builders for barns, houses, silos, trees, hay, poles, cows, town buildings, water tower, HQ garage, fire station, the blue refill rings, and simple stand-ins for the newer props. `PROP_MODELS` (the GLB table), `SPOTS` (school, church, gas station), `buildWorld(seed)` lays out the county (seed 1337) |
| VEHICLES | The `VEH` stats table (dually, scout, ironclad), the `DIFF` table (rookie, pro), and `buildVehicle(key)`, which returns `{root, body, wheels, steer, tr, trWheels, hitch, L}` |
| TORNADOES | Storm shaders (`STORM_VERT`/`STORM_FRAG`, with layer kinds 0 funnel, 1 wall cloud, 2 rain curtain, 3 cloud base), `makeTornado`, `updateTornadoVisual`, movement and targeting, capturing props, the gas station explosion (`explodeGas`, `updateFire`), debris, animals wandering (`updateCows`, used by cows, pigs and horses) |
| PARTICLES | A 5000-spark pool with additive blending (fireworks, absorber spray), `burst`, rockets |
| AUDIO | Web Audio synthesized sounds (wind, engine, pops, thunder, siren, moo, oink, neigh, boom). No audio files |
| HUD | Toasts, minimap, compass arrow, the target panel |
| PLAYER | Driving, wind push, damage, collisions, fireworks and absorber, refills, wrecks, the trailer hitch |
| CAMERA | Chase camera. It stays above the ground and lifts over buildings (box-aware for square ones) |
| WAVES | Wave lists and spawn pacing |
| RAMPAGE | "Be the Tornado" mode: `startRampage`, `updateMe` (your tornado), growth (`rampEat`, `levelUp`), traffic (`updateTraffic`), storm chasers (`updateChasers`), its camera and HUD. `rampUpdate` replaces the chase update when `game.mode==='rampage'` |
| MAIN LOOP / FLOW / INPUT | `frame`, `startGame`, `toMenu`, keyboard, touch buttons, menu wiring |

### Gameplay rules

- **Coordinates:** the world spans x and z from -600 to 600 (`HALF`), with y up. The original county is the middle ±400; the outer ring (14 fixed `OUTER_FARMS`, more trees and hay, the power station) was added for the bigger map Bridger asked for. Roads run along x=0, x=150, z=0 and z=-150. The town is the block from x 75–225, z -225 to -75. HQ is at (-18, 22) and the fire station refill ring is at (89, -97.5).
- **Truck heading:** forward is `(sin h, cos h)`. The vehicle models face +z.
- **Stopping a tornado:** be inside its core (`coreR(t)`), fire fireworks until `t.scan` reaches 100, then hold the absorber to drain `t.power`. Absorbing shrinks the tornado.
- **Wind:** the bend formula in `bendAt` is duplicated in GLSL as `bendXZ` (`BEND_GLSL`, shared by `STORM_VERT` and `VOL_FRAG`). Change both together, or debris and rockets drift away from the visible funnel (also the particle loops in `updateTornadoVisual`). Its per-tornado knobs are `t.bk` (amount), `t.bf` (wiggle) and `t.bp` (how low the bend starts), passed to the shader as `uK`/`uBF`/`uBP`. Every layer bends with the tornado's own seed (`uBS`), not its noise seed, so the layers stay lined up. `t.lx`/`t.lz` is the drift: the top trails behind the base when it moves (`t.lag` seconds of travel, capped at 0.7×H), sent as `uLag`.
- **Rope tornadoes** (requested by the owner's 6-year-old): EF1 and EF2 set `t.rope` in `makeTornado`: taller, a long snaking bend, thin rain and no puffy wisps. EF1 is a thin white rope that sweeps far sideways with a small dust cloud; EF2 is a thicker dark tube that curls, with a full dust cloud. Ropes drift more (`t.lag` 2.6 vs 1.2).
- **Realism touches:** a bright gap of sky low on the horizon (sky shader `gap`) so funnels stand out; funnels have torn, wispy edges and a ragged gap above the ground; dust uses smaller, lighter sprites. When stopped, a tornado **ropes out** (`t.out` 0→1 over 3s, `uOut` in the shader): it thins, the bend grows and twists, then it breaks into pieces and fades, gone at 4s. `bendAt` includes the rope-out bend too. The hit zone (`coreR`) is unchanged so they're as easy to catch.
- **EF10 mega tornado** (requested by the owner's 6-year-old): from wave 4 each spawn has a 5% chance, +5% per wave (max 50%), at most one per wave, and wave 10 always has one. Built in `makeTornado` with `t.mega`: nearly black (was purple until the owner asked for darker), sized like an EF7.5 with a fat funnel (`t.base` 1.15), power 90 (one dually tank). Wind, damage, lift and scan difficulty read `t.fx` (the EF capped at 6), not `t.ef`, so it stays beatable. Use `t.fx` for any new force or damage formula.
- **Breaking buildings** (requested by Bridger): a captured building is removed and replaced by big jagged chunks (`JAGGED`: extruded jagged slabs and lumpy rubble, built once) using the building's own materials (`propMats`), sized from `p.r`. They go in with `addDebris(...,swirl=true)`: slower climb, higher throw, wider orbit, so they swirl longer; they land lying flat.
- **Tough buildings:** a tornado can only destroy props whose `tough` value is no higher than its EF rating.
- **Gas station:** when a tornado reaches it, `explodeGas` sets off a fireball, smoke and sparks, a boom and a camera shake, then puts the `gasWreck` model in the same group. The wreck burns for 30s and you can drive through it (it leaves `solids`). The fire effects draw after the tornado layers so they show inside the storm.
- **Animals:** props with `animal:true` (cows, pigs, horses) wander around `home` within `roam` metres at `spd`. They fly safely in tornadoes and land on their feet. Pigs stay in a small fenced pen.
- **Spinning parts:** `spinners` turn on y each frame, or on z when `userData.spinZ` is set. `swapProp` registers GLB nodes named `dish` (HQ radar) and `blades` (windmill).
- **Rampage mode** (`game.mode==='rampage'`, picked on the menu as BE THE TORNADO): open-ended, no losing. You steer a tornado flagged `t.player` (`updateTornados` skips its AI steering). Sucking things up adds `MASS` per kind; `RAMP.need` sets the thresholds for EF1 → 2 → 3 → 4 → 5 → 10. Each level-up swaps in a bigger tornado that starts at the old size and swells. The normal `tough <= ef` rule gates what you can wreck, so the town opens up as you grow (HQ and the fire station are tough 5 in this mode). Flattening every solid prop in the town shows TOWN FLATTENED! with a KEEP SPINNING button. BOOST (Space or the FIREWORKS button) and ROAR (E or the ABSORB button, 6s cooldown, grabs everything you can wreck within 2.8× your core) reuse the chase controls. Traffic cars drive the four main roads and speed up near you; storm chasers (1 + level, max 4) drive out to circle you and pop fireworks but can't hurt you. Both are props (`kind` `car`/`chaser`) that get flung and respawn. `P` is kept on your tornado (`syncP`) so sounds, the minimap and the compass work unchanged.
- **Rampage size** (`game.rSize`, the HOW BIG? row on the menu): `'grow'` starts at EF1 and grows by eating; a number (1–5, 10) starts at that EF and never levels up (HUD says STAYING EFn).
- **Smooth growing:** `levelUp` builds the new tornado with the old seed, then `morphFrom(nm,old)` copies the old shape (`base, flare, pow, bk, bf, bp, H, rw, lag, wisp, dust`) and layer colours/density into it and stores the new values in `t.tgt`/`L.tgt`; `updateTornadoVisual` eases toward them (~1.6s). Shape uniforms are now set every frame from `t`. `t.rw` is the cloud-layer radius, `t.wisp` (0–1) how many outer wisps show, `t.dust` the dust spread.
- **3D funnel (Fancy only):** the last layer of each tornado (`L.vol`) is raymarched by `VOL_FRAG` (36 steps, one self-shadow sample toward the sun). It is drawn on the back faces of the funnel tube padded by `uPad` 1.5, so it bends with the same vertex shader; `uOrigin` is the group position. Fancy shows it and hides the two core shells; Fast shows the shells (now lit from the sun, with a silver rim when backlit). It copies the core colours; EF10 uses density 3 to stay dark.
- **Photo sky:** `textures/sky.jpg` is Poly Haven's "Overcast Soil (Pure Sky)" (CC0), a 2048×1024 equirectangular picture. The sky shader uses it above the horizon (darker as the storm closes in, drifting slowly) and keeps the drawn horizon and fog colour below, so the ground still fades into it. From `file://` it can't load and the drawn sky stays. On Fancy the outer wisp puffs are hidden because the 3D funnel makes its own edges.
- **Dust puffs:** `textures/puffs.png` packs 4 puffs from Kenney's CC0 "Smoke Particles" pack. `dustMat` patches PointsMaterial so each particle picks one puff and a spin from its `pf` attribute (whole part = puff, fraction = spin). It uses the round `puffTex` until the file loads.
- **Night mode** (menu DAY OR NIGHT?, `game.night`): sky, fog and lights go dark (`updateNight` runs in `commonUpdate`; sun shadows off). The storm shaders are self-lit, so `NIGHT.lit` (uniform `uLit`, also the dust colour) dims them and lightning lifts it: the tornado is hard to see until a flash. Lightning is more frequent, flickers twice, and the clouds flicker between bolts. 42 street lamps (`mkLamp`, kind `lamp`, fixed spots at the end of `buildWorld`: town streets plus two at HQ) light a cone and a ground pool; they flicker as a storm nears and go dark when knocked over or sucked up (with a zap, 80% at night). Vehicles get head/tail glow sprites (`addCarLights`, shared `LAMP.head`/`LAMP.tail`, shown only at night). Your truck's headlights are drawn per pixel on the ground and grass (`HEAD_GLSL`, `GU.uHead`). `fxLight` is one point light for explosions, zaps and the burning gas station (`nightGlow`).
- **Lit windows** (night): `PROP_MODELS` entries with `win` (a mask PNG in `textures/win-*.png`, white where the model's atlas has window glass, same UVs, `flipY=false`) or `glass` (a material-name regex: office-modern, HQ garage). `litWindows` gives each building its own material copies; `winMat` patches the shader so masked pixels glow warm when `p.win.on` is 1. 3 m world cells (seeded per building) decide which windows are lit. Masks were made by colour (grey/blue panes, small rectangular regions) with `tools/window-masks.py` and checked in game; the gas station is left out (its glass isn't picked up) and the fire station shows little glow.
- **Power cuts:** `poleZap` calls `powerCut` (windows and lamps within 70 m go dark for 8–20 s). Wrecking the power station's turbine hall calls `blackout()`: every window and lamp goes out over ~2.5 s with a BLACKOUT! toast, until the next game.
- **Phone speed:** `adaptRes` watches the frame time; below ~45 fps it lowers the render resolution (`resScale`, down to half) and after 5 smooth seconds raises it again. The composer keeps its own ratio (1 with the MSAA target) times `resScale`. Touch devices raymarch the 3D funnel with 24 steps instead of 36. Flying debris casts no shadows and at most 160 pieces are kept.
- **Debris swarm:** `makeSwarm` gives each tornado one instanced mesh of tiny cards (shingles, boards, leaves, clods; 260 + 180×EF) moved entirely in `SWARM_VERT` (orbit, climb, tumble, same `bendXZ`), lit from `hemi`/`sun` intensity so night hides it until lightning. Each bit has a field and a town colour; `t.town` eases to 1 inside the town box or for 15 s after a building is wrecked (`t.ate`). It replaced the old sprite specks (`t.specks` is now this mesh).
- **Wreckage left behind:** captured trees leave a snapped trunk 65% of the time (`STUMPS`, one InstancedMesh, max 400, reset in `buildWorld`); poles, lamps and stop signs lean over instead of flying 40% of the time (`leanPole`: not alive, `fallen`, so wires and lamps go dark); every wrecked building leaves one merged mesh (`leaveWreck`/`mergeParts`, vertex colours): foundation slab, boards on and around it, heaps, and broken wall stubs. All use runtime `Math.random`, not `R()`.
- **Storm look (Fancy only):** a `GRADE` ShaderPass after bloom: less colour as `game.storm` rises, slight green-grey, soft contrast, film grain, vignette.
- **Ground wind:** dust particles also come in types 2 (dust dragged inward along the ground) and 3 (four low, wide dust swirls circling the base, EF4 and up; they were tall columns until the owner asked for swirling), after the dust cloud and wisps in the same Points.
- **Ground detail:** the 1024px ground canvas holds only colours (fields, roads, scars). `GROUND_DETAIL`, patched into the ground material, adds what it can't hold: crop rows and furrows (fade out past ~90 m), wide tractor bands and dry patches seen from far, asphalt grain, tyre tracks, and sharp lane lines on the four main roads (only on bare asphalt, so scars stay on top). `FIELD_GLSL` is shared with the grass shader: `fieldKind` picks per 50 m cell pasture or rows along x/z, and crops are snapped into those rows. No grass grows on roads (`roadDist`) or bare soil. `drawGroundBase` still makes its old `R()` calls so the seeded layout doesn't move.
- **Roads in detail:** `drawGroundBase` draws every shoulder/sidewalk first and every asphalt strip second, with a round patch at each junction, so nothing crosses a junction and corners curve. In `GROUND_DETAIL` each pavement pixel finds its nearest north-south and east-west road (main roads half-width 5; town streets 4, inside the town box), then draws centre dashes, edge lines (country), stop bars on the lane entering a junction (drive on the right), zebra crosswalks (town), curbs and sidewalk joints. Markings only paint bare asphalt. The HQ yard and town lots get 4 m concrete slabs with faint joints and oil stains.
- **Weather on the ground:** `GU` (uTime, uWet, uSkyCol, uWind) feeds the ground and trees. `uWet` rises with rain and dries slowly; wet pavement darkens and mirrors the sky at low angles, most in puddles. Cloud shadows drift over everything.
- **Trees:** `TREES` builds 4 oak and 2 pine variants once (Math.random): a trunk and branches plus crossed leaf cards with canvas leaf/needle textures, shaded darker inside (vertex colours), alpha-tested shadows (`customDepthMaterial`), and wind sway from `uWind`. `mkTree` still makes its old `R()` calls, then swaps in a variant. The old tree GLBs are no longer loaded.
- **Power lines:** `buildWires` strings two sagging wires between neighbouring poles on each pole line (at the GLB's insulators, ±1.16 m, 9.9 m up); `updateWires` runs every frame, sways them with `uWind`, and hides a span when either pole has fallen or flown.
- **Bigger map, without moving anything:** `drawGroundBase` still walks the original 16×16 field cells with `R()`, then paints the outer cells with its own `mulberry32(4242)`. The outer farms, trees and hay are built at the very end of `buildWorld`, after every other `R()` call, so the original county keeps its exact layout (checked by diffing every prop position). Keep anything new before them free of `R()`, or add it after them. Chase tornadoes only pick targets within 350 m, so they don't cross the whole county.
- **Power station** (`PLANT`, out west at (-470,-205), south of the z=-150 road): turbine hall (`plant`, tough 4), two smokestacks (tough 4), a cooling tower (tough 5) with a steam plume (`steam`, sprites, gone once the tower is wrecked), 8 transformers (tough 2) and a line of 7 lattice pylons (`PYLON_GEO`, one merged geometry, tough 3) toward town with 4 sagging wires each (`buildWires` takes per-line wire spots and sag).
- **Zaps:** when a power pole goes (45% of the time), or any transformer or pylon, `poleZap` sets off a blue-white flash, sparks and a buzzing crack at `p.zapY` (default 9.5).
- **Big rigs** (requested by Bridger): `mkRig`, kind `rig`, solid boxes driving the four main roads. Chase mode keeps 4 of them (`updateTraffic` now runs in both modes; they brake and honk when your truck is in their lane); in Rampage 15% of traffic is rigs. They are tough 3: an EF1–2 tips them onto their side (`tipRig`, they stay there as a wreck), EF3+ sucks them up, tipped or not.
- **3D funnel draw side:** the volume mesh is DoubleSide. From outside the funnel it marches in from the front wall (the back wall near the base hides behind the ground); from inside, from the back wall as before.
- **Stop signs** stand on the right of every road entering a junction (fixed spots, kind `pole`, so they fall over and fly like poles).
- **Crops:** grass blades in wheat get a fat golden head; some grass tips are dry.
- **Draw order:** the storm layers don't write depth, so `renderOrder` decides what covers what. The rain curtain is two meshes: its far wall (`back:true`, BackSide, renderOrder 0.5) draws before the funnel and its near wall (FrontSide) after, so rain behind a tornado never paints over it.
- **Rampage camera** zooms out from EF4 up (`R_ST.zoom` from your current radius) and pushes the fog back to match.
- **Debug hook:** `window.__game` exposes `{game, P, tornados(), props(), startGame, me(), cars(), chasers(), rampEat(p)}` for tests.

## Testing

There's no test suite. Check changes in headless Chromium with Playwright:

- The GLBs load over http, so run a local server (`python3 -m http.server 8765` in the repo) and point Playwright at it.
- Use SwiftShader for WebGL: `chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']})`.
- With no network access, serve three.js from a local `npm i three@0.128.0` by routing `**/three.min.js` and `**/examples/js/**` to `node_modules/three/...`.
- To test the core loop, start a game and wait for a tornado (`__game.tornados()[0].age > 5`). Move `__game.P` into it, press Space a few times, hold E, and check `game.kills`.
- Before committing, syntax-check the inline script with `new Function(...)`.
- Headless runs at a low frame rate, so time-based checks there are slower than in a real browser.

## Status

Done:
- Core loop, three vehicles, Rookie and Pro modes, waves, minimap and compass, touch controls (left-thumb floating joystick: sideways steers, up is gas, down is brake/reverse; the right side holds only FIREWORKS and ABSORB), synthesized sound
- Menacing shader tornadoes: rope-to-wedge funnels, wall cloud, rain curtains, debris cloud, storm sky, lightning
- Rolling hills, swaying grass and wheat, bloom, Fancy/Fast graphics setting
- Rampage mode, step 1 of "be the tornado" (see Gameplay rules)

## Next up

1. **Meshy models.** All done. Every prop and vehicle in `models/` falls back to its procedural model if it fails to load (e.g. from `file://`). The owner keeps Meshy's full-size originals in `models/src/` (gitignored) and they are shrunk before committing.
   - **Vehicles:** `MODEL_FILES` and `GLB_FIT` sit just above `buildVehicle`. GLB_FIT sets facing, scale and `steerMax`, the front wheel turn limit (the ironclad's Meshy rig says ±25°). `rigGLB` re-parents the nodes named "wheel"/"tire" and "steer" into spin and steer groups in the truck frame.
   - **Props:** the `PROP_MODELS` table is in WORLD PROPS. The procedural prop is always built first, so the seeded layout and `R()` sequence never change. **Anything new added to `buildWorld` must not call `R()`** (use fixed spots, as the farm extras and `SPOTS` do), or every tree, hay bale and cow moves. `useModel(obj,key,rot)` tags a prop (`userData.modelScale` sizes it, as trees do), and `swapProp` puts the model in its group (now, or when the file loads) and resizes the collider (box `hx`/`hz`, or round `r`) and the camera height `h`.
   - **Where things go:** storefronts on the small town lots (by position hash, facing their street), the two office buildings on the big lots, school, church and gas station at `SPOTS` (flattened in `bakeTerrain` and kept clear of trees). Each farm also gets a windmill, tractor, parked pickup, a pig pen (8 fence sections, 2 pigs) and 2 horses at fixed local spots.
   - **`like`:** a `PROP_MODELS` entry with `like:'gas'` (the wreck) is not re-centred or re-fitted. It reuses the intact model's scale and origin, as Meshy asked, so the pumps line up.
   - `prepModel` turns untextured materials into Lambert, since shiny PBR blooms to white with no env map.
   - Keep each file under 15 MB, and a few MB if it can be. Meshy textures are often 2048–4096px: move the original to `models/src/` and run `python3 tools/shrink-glb.py models/src/x.glb models/x.glb` (textures to 1024px, metal/roughness 512; use 512 for small props).
   - Every model's front is +z, except the cow, pig, horse and parked pickup, which get `rotY: π/2` (animals walk along +x; the pickup's nose is at -x).
2. **Rampage step 2** (after the kids have tested step 1): chasers that fight back, e.g. scanning and absorbing your tornado so you shrink, and you have to outrun or outgrow them. Step 3 is brother vs brother (one tornado, one chase truck), which shares the work with two players below.
3. **Two players.** Split-screen co-op with separate cameras, keyboard plus Gamepad API controls, and team-up bonuses. Possibly also a shared-truck mode where one player drives and the other runs the fireworks and absorber.
4. **Multi-device mode**, hosted on the owner's home server (a Mac). Planned for after the models.
5. **Nice to have:** cameras that avoid tornado clipping, a dust trail behind the truck.

## Working agreements

- Commit messages explain what changed and why. Push to `main` (the owner asked for this; the repo exists only for this game).
- After a change, tell the owner what to try in the game, and keep it plain. The players are kids.
