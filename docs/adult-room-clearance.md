# Flat 24: adult room clearance

- Kitchen gross usable interior footprint is 8.13 m² after the wall refit. The table is 75 cm high; the stool is 45 cm by 37 cm. The stool and table are separate; use the route beside them from the arch to the window.
- The 5.97 m² bathroom has an approximately 148 cm bath, a freestanding toilet across from the seat/knee space and a basin at the opposite side of the room. Bath-side tile and corridor plaster use separate faces of single-surface materials. The hall coat strip follows the structural wall, and trim/shoes are kept out of the bathroom.
- Template player scale, camera settings, exterior, first-floor route and the apartment's main entry mechanism are unchanged. This checkpoint does not add closed-door return or hand/seating animation.

Reproduce the saved room layout from d45523f using `tools/resize_rooms_for_adult_clearance.py` in UE 4.27.2. `tools/walk_to_adult_room_fixtures.py` is an editor simulation harness, not game code: run in a disposable copy, with `RAYON_ADULT_ROOM_QA=scratch` and fixed 60 Hz simulation. It saves a test pawn to that copy. Check for `RAYON_FIXTURE_WALK ALL_PASS` after 16 physical walk waypoints through the kitchen and bathroom, including returning from all three fixtures. Solver reached all sites at the stock capsule floor height rather than climbing furniture.
