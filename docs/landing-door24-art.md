# Original apartment door 24 kit

Art-only, no dependencies on map, physics or interaction changes. Built for UE 4.27.2 from the versioned procedural source `tools/build_original_landing_door24.py`. The restrained varnish, two unequal recessed fields, dark oxidized hardware, everyday scuffs, and slightly brighter thumb area are original project art inspired by period materials, not redrawn from another game.

## Asset paths and mounting

All packages are in `/Game/Rayon1992/Props/LandingDoor24`. Dimensions below are centimetres, checked in Unreal after import. Asset local axes are **X = thickness, +Y = toward the latch, +Z = up**. The moving art pieces share one local origin **X=0 Y=0 Z=0** on the nominal centre of the pin at threshold height.

| Asset | Envelope (X × Y × Z) | Placement |
|---|---:|---|
| `SM_Door24_Frame` | 10.6 × 105 × 212 | Fixed half of assembly, relative origin matches leaf in closed position. Jambs and top rail only; no trip-bar across the floor. |
| `SM_Door24_Leaf_HingePivot` | 4.3 × 91 × 204 | Visual child of the verified moving physics leaf. Its long span is local Y=0..91 and starts at local floor Z=0; thickness is symmetrical about X. |
| `SM_Door24_LeverPlateAndPeephole` | 15.4 × 41.3 × 59.2 | Visual child at the same leaf-local origin; paired handles, backing plates and lens bezel are non-interactive art. Lever at local Y≈82.65 Z≈103.7, peephole centre Y=45.5 Z=151.8. |
| `SM_Door24_LockAndLens` | 7.68 × 38.3 × 54.32 | Visual child at same origin; dark lock and peephole insert. |
| `SM_Door24_Hinges_LeafSide` | 2.62 × 4.55 × 161.2 | Visual child at same origin; dark pin and leaf-side fittings at 24/101/177 cm above threshold. |

A verified existing project physics leaf (not edited here) measured **102.5 × 217 cm** across Y/Z, has world **X=17 Y=-56 Z=381** as the pin's rotation origin and extends from Z=272.5 to 489.5 when closed. Its hinge-side edge is 2.75 cm from the axis. To retain that silhouette, start the **art-only assembled leaf** at relative **(0, +2.75, -108.5)** from the checked physics pivot (same local axes), with visual scale **Y=102.5/91 ≈ 1.1264** and **Z=217/204 ≈ 1.0637** applied uniformly to leaf and leaf-mounted hardware. The nominal pin axis stays at the physics pivot; for the leaf-side hinge decoration use **Y=0** from that physical pivot if fitting it separately. Confirm shape and contact visually before adoption. Keep decorative X thickness close to authored 4.3 cm; the existing physics slab is intentionally thicker and collision must not be changed just to match art.

Use **NoCollision** and no simulation on all decorative static meshes. On an independent future door only, a single simple box approximating the core slab is sufficient for the moving leaf; use three jamb/header boxes only if the wall opening has no geometry collision. The hardware and hinge are decorative and must not become interactable targets or physical obstructions. Continue using the current door controller, hinge constraint, handle hitbox and sweep. Test both directions after installing. Fit the frame to actual opening measurements, not by scaling it from the leaf automatically.

## Surface and provenance

The leaf and frame share 1024 × 1024 diffuse, DirectX tangent normal, and linear packed ARM sources. Roughness is restricted around a restrained semimatte wood response with small hand-contact and worn variations; no material requires height displacement or transparent layers. One full texture tile spans most of one door face: approximately 11 px/cm along Y and 5 px/cm along Z before existing-door scaling, with most grain intended to run vertically. Bevel depth is geometric, not baked shadows in the color map. Painted wear is procedural from fixed seed 92024: light contact along edges/latch and a low toe scuff, no downloaded datasets, fonts, or masks.

To regenerate, open an isolated source copy or run `UE4Editor-Cmd.exe <project> -run=pythonscript -script=<absolute path to tools/build_original_landing_door24.py> -nullrhi -unattended`. The build writes to the approved source art folder only. Look for `RAYON_DOOR24_KIT_OK`. Asset changes are not automatically placed or cooked unless referenced by a game level/actor.

The source mesh set totals 2,564 triangles (frame 360, leaf 772, lever/plate/bezel 800, lock/lens 272 and leaf-side hinges 360). Each package has one material slot. For a permanently shut neighbour door, mount the same kit as static components; use merged rendering proxies or simplified hardware for many distant doors after profiling, not an extra simulated hinge.

For isolated art QA, set RAYON_DOOR24_PREVIEW to an output folder and use regular UE4Editor.exe with the scratch project, -RenderOffScreen and -ExecCmds="py <absolute path to tools/preview_original_landing_door24.py>". It renders full door, hardware and a 25 degree fixed-pivot image without saving a level. The QA only verifies art geometry and mount centre; it is not a physics/E-key test.
