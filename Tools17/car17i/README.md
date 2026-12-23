# Steering, FM and fuel contacts

Run the following inside the main UE commandlet after the usual source backup, with scratch pointing to work.

```python
from pathlib import Path
for tool in ('bake.py', 'bakefuel.py'):
    p = Path(scratch) / 'car17i' / tool
    exec(compile(p.read_text('utf8'), str(p), 'exec'), {'scratch': scratch})
```

The two UE passes require car_tracks.json, refuel_tracks.json and ../motion17/rig17.json. All edits are on pre-existing local tracks, preserving sample rates and durations. Bake.py modifies A17_DriverC and A17_BoardC/BoardRC thumbs, plus A17_RadioC fingers and right arm. Bakefuel.py adjusts the right arm and fingers of A17_RefuelC only. Confirm CAR17I COMPLETE 4 and FUEL17I COMPLETE 1, plus decoded rotation samples in BakedI.json and BakedFuelI.json. These output files are produced only after UE edits.

Optional source transform hud.move_progress_17i(source) changes only the refuel caption X coordinate in the existing Block16.dsl generator if it is being rebuilt. This avoids covering the hand and nozzle. It does not rebuild the HUD itself.

To recreate offline inputs, run author.py, gas.py 0 and fitpump.py with the bundled Python and -B. They depend on calibrated keys in ../act17c and ../act17e from the same project. Offline checks in clearance.json and nozzle_clearance.json are distances from phalanx centre lines to approximated torus and capsule surfaces in centimetres. No skin collision or engine timing is simulated.

Validate in game on Cockpit through steering, FM interaction and return, then Pump14 through the entire pump motion. Compare with run17_e1Cockpit frames 36, 73, 114, 168 and run17_e1Pump14 frames 84, 155 and 228. Check door handle release, contact at full lock and the nozzle hand while the hose swings.
