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
removed. Local warm practicals and window bounce use a fixed exposure. The integrated stair finish replaces the 82 separate, formerly coplanar paint meshes with one paint model drawn directly on the two original structural walls. Its brush edge follows each flight at a steady relative height. Full temporal playtest coverage depends on the local graphics setup.

Reproduce on the clean hinged layout at 60b28bb via tools/build_interior_art.py
then tools/refine_interior_light.py in UE4 editor Python. Optionally apply the second checkpoint with tools/integrate_stair_finish.py. Do not run the authoring scripts twice on an edited map. The refinement retains movable key lights and dynamic world/player shadows while removing distracting shadows from minute details.
tools/capture_interior_art.py renders review angles to .git/interior (make that
directory first) without saving changes. Set RAYON_CAPTURE_STAIR_FINISH=1 to check only the finish from three slightly different angles and floor 4. The final two full-review frames stage the same template character at two positions to compare directional shadows; they are not a recorded walk cycle. The existing native SIE QA is
tools/verify_hinged_landing.py.

Later: further courtyard dressing, a bespoke unbranded two-stripe tracksuit
with an original cut, and custom walk/run/jump animation are separate passes.
