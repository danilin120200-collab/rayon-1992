# First playable graybox: apartment to courtyard

Open Rayon1992/Rayon1992.uproject in Unreal Engine 4.27.2. The startup map is
/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox. In the loaded editor,
press Play (Alt+P), then click the viewport for mouse control.

- Move with WASD, look with the mouse, and use Space to jump.
- Follow the yellow route markers to the blue sliding door. It runs on a
  roughly ten-second automatic cycle. Wait for it to clear the opening;
  no E-key interaction is bound in this graybox.
- Cross the landing, walk down the sixteen steps, and reach the COURTYARD sign.
  The route uses real mesh collision and the template third-person player.
- Esc ends Play In Editor. Press Play again to restart in the apartment.

The blockout uses Engine cubes, simple new color materials and the imported
Unreal Third Person template player. The open-roof arrangement is deliberate
for layout testing, not final architecture or rendering. No external assets
were added. The map and Level Sequence are saved assets; Python is not needed
to walk the route or open the automatic door during a regular play session.

## Checks performed on Windows

- Loaded the saved map in UE4.27.2 with NullRHI, brought the world up for play,
  and exited with code 0.
- Validated the saved PlayerStart, collision profiles, sixteen 17.5 cm treads,
  and the automatic Level Sequence binding and keyframes.
- In the visible editor, a one-time PIE test applied ordinary pawn movement
  input. It observed the closed door blocking the route, waited until the
  door moved 163 cm, then crossed the landing and stairs and reached the
  courtyard at X=1213.5, Z=98.9. A native play-viewport image confirmed the
  player at the courtyard sign.
- The smoke did not test a packaged build, frame-rate target, or the return trip.

The editor generator lives in tools/build_graybox.py. Run it from a normal
Unreal Editor Python console rather than the bare Python commandlet; the
full editor supplies the required actor factory and viewport context.
tools/check_graybox_layout.py verifies saved geometry; tools/demo_graybox.py
is optional PIE test instrumentation, not runtime game logic.
