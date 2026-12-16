# Four apartment entrances per floor

Windows Unreal Engine 4.27.2. Inspired by the user's five-storey walk-up in
Lyubertsy and reference photos, not a verified recreation of a real plan.
The five landings have four numbered entrances (17 to 36); flat 24 remains
playable. Neighbor entrances are closed and have no furnished interiors.
The first-floor fourth facade is in the vestibule so the side exit stays open.
Floor numerals are anchored to the actual enamel plaque centers. The public
partition is cream above muted mint without changing the apartment wallpaper.

An original procedural loft produces the soft hanging jacket, cuffs and zip
detail, and low lace-up shoes with separate soles and laces. OBJ files are
generated locally by the source script and imported as native UE static
meshes. No purchased or reference-image assets are used.

Order from the b452e80 checkout: build_four_flat_landings.py,
build_original_entryway_props.py, finalize_landing_and_props.py. Each is an
UE editor Python authoring step, not a runtime dependency. Use
capture_four_flat_landing.py for native offscreen stills.
