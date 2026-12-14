# Concept Studio

Concept Studio plays visual lessons. The catalog lists the full software map. Only a lesson whose registry status is `published` has a player. Twenty-one lessons are published: Paging, fourteen computer-cutaway lessons, and six process-floor lessons. Seventy-nine stay planned.

## Folder structure

```
frontend/src/features/conceptStudio/
  registry.ts                 lesson ids, modules, difficulty, assets, simulation, status
  engine/clock.ts             play, pause, replay, step clock, camera blend
  engine/CutawayPlayer.tsx    shared player for every cutaway lesson after Paging
  assets/computer/            one computer cutaway and its lesson layers
  assets/process-floor/       one floor: rooms, one core, a run queue, locks, a waiting bench
  simulations/                paging, address, blocks, hierarchy, cycle, cores, schedule, trust
  catalog/                    module navigation, search, filters, study marks
  lessons/<domain>/<module>/<concept>/
    lesson.ts                 steps, explanations, inputs, checkpoint

backend/app/concept_studio/simulations/   the same formulas, tested without a database
```

A new domain is a new folder under `lessons/`. A new profession is a new domain name in the registry plus its own asset pack under `assets/`. Do not copy an SVG or a simulation into a lesson folder.

## How the visualization engine works

`useLessonClock` keeps a step index and a progress value from 0 to 1. While playing, progress advances and then the clock holds before the next step. Replay returns to step 1. `lerpCamera` moves the SVG view from the previous step's camera to the current one. A lesson whose `present` returns a `floor` draws `ProcessFloor`. Every other cutaway draws `ComputerScene`. The picture does not invent the numbers. The simulation function does.

## How to create a new lesson

1. Add one row to `registry.ts` with `status: "planned"` until the scene exists.
2. Create `lessons/<domain>/<module>/<concept>/lesson.ts` with steps, choices, a checkpoint, and a `present` function.
3. Reuse `ComputerScene` and a function from `simulations/`. Add a simulation module only when none of the existing families can answer the lesson.
4. Export the spec from `lessons/index.ts` and set the registry row to `published` in the same change. `ConceptStudioPage` renders `CutawayPlayer` for every published spec. Paging keeps its own player.

## How to reuse assets

Reference the asset id on the registry row, for example `computer-cutaway` or `process-floor`. Import the scene from `assets/`. Pass the lesson's camera and the simulation result. Do not paste the SVG into the lesson. Two cores stays on the computer cutaway and `cores.pair`. It is not drawn again on the process floor.

## How to create animations and simulations

A step is data: id, title, caption, explanation, and a camera rectangle. The clock and the camera blend are already in `engine/clock.ts`. A simulation is a pure function with tests. Paging lives in `simulations/paging.ts` and `backend/app/concept_studio/simulations/paging.py`. Both must agree on the worked example: virtual address `0x0325`, page 3, offset `0x25`, frame 7, physical address `0x0725`. The page table occupies physical frames 0 and 1.

Interactive inputs live in the lesson's `lesson.ts`. They call the shared simulation. They do not contain a second copy of the formula.

## How to validate and test

- `frontend`: `npm run test:unit` runs registry, lesson, and simulation tests.
- Backend formulas: `cd backend && uv run pytest tests/concept_studio -q`. Those tests are marked `pure`. When every collected test has that marker, the suite skips the Postgres and Mongo preflight and does not open a database. Any run that also collects a database test still requires both services. Do not treat a preflight exit as a passed formula.
- Browser: open `/concept-studio`. A published row says Open. A planned row says "Not published". Paging's physical readout for `0x0325` is `0x0725`.

## How to publish a lesson

Set `status` to `"published"` and export the spec from `lessons/index.ts`. Until both are true, the catalog row stays "Not published" and the route does not render a scene. Publishing does not mark the lesson studied. A correct checkpoint stores the lesson id in this browser under `localStorage` key `ic.conceptStudio.studied`. That list is not interview mastery, coverage, or hire signal.

The same list can later be stored on the signed-in account so another device sees it. The shape is the lesson ids only, loaded after sign-in and written after a correct checkpoint, in its own record. It must not be written into `user_concept_mastery`. Adding that record needs a migration, which is not part of this phase. Until then, a second browser starts with an empty study list.

The Docker frontend image builds this same `frontend` source and nginx already falls back to `index.html`, so a normal image build serves the lesson routes. Docker runtime verification stays pending while Docker Desktop is not running.

## Other professions

Add a domain, modules, and lesson rows to the registry. Add asset packs under `assets/` and simulation modules under `simulations/` when the mechanism is new. The catalog, clock, and player shell stay the same. Leave `status` as `planned` until that lesson's scene is actually built.
