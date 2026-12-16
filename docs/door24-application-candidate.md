# Apply the original Flat 24 leaf art to a verified architecture copy

This art application is deliberately not a replacement game map. It was designed against local architecture d45523f (straight entrance, complete reveal and gasket). Review `docs/landing-door24-art.md` for the separately versionable native models and mounting details.

## Scope

- Keep the game's real door, PhysX constraints, attachments, jamb, latch/hinge rebates, both moving seals, fixed weather felt and transom, existing enamel apartment number, and all original collision. The script hides only the 14 legacy non-colliding art pieces attached to the native leaf plus the leaf's old render component. It does not change the body actor/gameplay hidden state and does not weld any new component.
- Add four **NoCollision** render children, all attached to the actual simulated leaf. Fitted wood envelope matches the checked old visible leaf. New hinge-side trim aligns with the constraint pin, not the center of the collision box. The candidate intentionally **keeps the existing fitted frame**; importing the authored frame over the verified rebate would risk reverting the closed-door fit.
- Only a neighboring strip of wall and the nine treads plus two landings on F02-B get finish material changes. The two dedicated 2 m UV samples are no-collision scratch layers generated from their versioned tool, not production mesh geometry. No other door or apartment room material gets edited. Newly authored woven mat is not placed in this candidate, to keep route and visuals clearly scoped.
- The script asserts the expected topology, labels, closed leaf transform, approved trim, and native collision. If future architecture changes those signatures, re-fit the script for that version rather than bypassing guards or copying this map.

## Run (Unreal 4.27 Windows)

1. Make a separate checkout/copy of verified `d45523f` or a revalidated descendant; hydrate LFS for material/door assets. If testing save mode, its folder must be exactly `rayon-1992-door24-integration` (deliberate guard). Never run over the live editor map.
2. Run regular installed `UE4Editor-Cmd.exe <project> -run=pythonscript -script=<absolute path to tools/build_stairwell_lookdev_panels.py> -nullrhi -unattended` to produce the unversioned temporary UV wall mesh assets in `LookDevScratch`. Do not add them to source.
3. Run **regular** `UE4Editor.exe <project> -NullRHI -unattended -ExecCmds="py <absolute path to tools/apply_door24_and_flight.py>"`. Default does not write the map. For disposable gameplay/visual testing only, set `RAYON_DOOR24_APPLY_SAVE=1` and repeat in the named scratch checkout. On rerun only the application’s identified NoCollision children are refreshed; the old hidden art remains reversible with the source map. Look for `RAYON_DOOR24_APPLY_OK`.
4. Keep this scratch map uncommitted. To check room access and collision, set `RAYON_SCRATCH_HINGE_QA=1` and run the existing `tools/verify_straight_vestibule_walk.py` under regular UE4Editor with `-NullRHI -UseFixedTimeStep -FPS=30 -unattended`. This QA adds its own scratch test pawn. Do not copy that pawn or the disposable map to a different checkout.
5. For actual lighting previews of the saved candidate, set `RAYON_DOOR24_APPLY_PREVIEW` to an external output folder and run regular UE4Editor with `-RenderOffScreen -ExecCmds="py <absolute path to tools/preview_mounted_door24_and_flight.py>"`. It reuses the map lighting and saves no map. This is placement QA, not a graphics performance or E-key test.
