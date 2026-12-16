# House playtest corrections (UE 4.27.2)

Load /Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox and press Play. Walk from the apartment hall toward the kitchen window, back across the hall, and through the ajar bathroom door. Upstairs, the guard is along the exposed part of the fifth-floor edge; the intentional descending stair opening is left clear.

- Kitchen: approx. 5.78 square metres, nominal 120 cm arch and a detached table with a stool tucked underneath. Plain wall beyond the kitchen replaces the old extended partition; the footprint stays within the same exterior.
- Bathroom: approx. 3.75 square metres, 118 cm opening, single partition material with hallway plaster and wet-room tile faces, and a physical painted wooden door initially ajar.
- No. 24: matte outward-moving leaf carries its enamel number and outside hardware. The outside hardware is currently visual; neither closed return from the landing nor a character reach/pull animation is part of this checkpoint.
- Common space: 122 x 89 cm stair windows, sills 110 cm above half-landings, enclosed under-flight service bay, no English exit sign, No. 19 in the first-floor hall and a collision-backed fifth-floor railing. One flight has a rounded handrail, joined posts and shaped nosings; the rest retain their previous finish.
- Yard, exterior facade, bench interaction and player animations are out of scope.

Authoring: run tools/replan_playtest_apartment.py in editor Python against the original 2722835 layout, not twice against the corrected map. It writes the working level and materials. tools/verify_apartment_replan.py adds a test pawn and saves it: always use a scratch clone with RAYON_SCRATCH_HINGE_QA=1, never the normal project. tools/capture_apartment_replan.py uses offscreen Unreal captures and does not save the level.

## Verified in Unreal

The unmodified template character, driven by normal movement input in Simulate, entered and exited both rooms and crossed the hall without teleporting. No. 24 stayed shut when idle, opened outward under input/contact, remained open with the pawn in the opening, let the pawn return while still open, and closed in 0.93 s once clear. An 84 x 192 cm pawn capsule sweep checked both descending flights, the turn and vestibule, and confirmed a blocked drop but a clear intentional exit from floor 5. That stair check is a collision sweep, not a manual playthrough or a performance benchmark.
