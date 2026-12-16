# Apartment and stairwell art pass (UE 4.27.2)

Open Rayon1992/Rayon1992.uproject and play the startup map
/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox. The spawn is in flat 24
on floor 2. Look around for the furniture, then approach the wooden door
and allow it to swing out before walking onto the landing. Controls are
unchanged. The fourth-floor fitting intentionally has an empty socket.

This pass keeps the existing staircase, layout and door mechanics. Interior
finishes, props and the small exterior view were made from engine primitives,
procedural materials and level-authored meshes with no external asset imports.
The yard beyond the sash is a backdrop, not a full playable street.

The old shadowless directional fill and overpowered apartment point light were
removed. Local warm practicals and window bounce use a fixed exposure. The
82 separate landing/flight paint overlays are spaced 0.65 cm off the wall plane
instead of sharing it. This addresses the identifiable coplanar geometry;
full temporal playtest coverage depends on the local graphics setup.

Reproduce on the clean hinged layout at 60b28bb via tools/build_interior_art.py
then tools/refine_interior_light.py in UE4 editor Python. Do not run the authoring script twice on an edited map. The refinement retains movable key lights and dynamic world/player shadows while removing distracting shadows from minute details.
tools/capture_interior_art.py renders review angles to .git/interior (make that
directory first) without saving changes. The final two frames stage the same template character at two positions to compare directional shadows; they are not a recorded walk cycle. The existing native SIE QA is
tools/verify_hinged_landing.py.

Later: further courtyard dressing, a bespoke unbranded two-stripe tracksuit
with an original cut, and custom walk/run/jump animation are separate passes.
