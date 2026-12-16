# Compact rooms off the Flat 24 hall

This checkpoint is separate from the open playtest. It keeps Flat 24's outer
apartment footprint and the functioning apartment entry door. It is a
period-inspired layout, not an exact reconstruction of the reference address.

- A small galley is behind a 120 cm opening. The real north-wall window has a
  timber sash, sill, and radiator. Original pale enamel sink, gas stove,
  ivory refrigerator, Formica counter, backsplash, small shelf table and
  tucked round stool; kettle and cups remain. No copyrighted mesh was
  imported; the generated OBJ describes only the original fixture forms.
- A combined bathroom is behind a 115 cm opening. The ajar interior door is
  static in this pass. There is a deep seated enamel bath, shallow washbasin,
  cistern and ceramic pan, service pipes, faded tile and a warm ceiling light.
  Service fixtures are decorative, not yet interactable.
- The room flooring comes from one structural apartment slab. The finishes
  are selected in one material, with no overlay and no new coplanar floor
  geometry. The hall keeps its parquet, coat and shoes; the closet props were
  moved out of the wet room. The existing living-room light and door behavior
  were not changed. Existing stairwell marks, cigarette butts and original
  details were kept as before.

Author with tools/build_galley_bath.py from the verified 3e0f969 local version
using UE4.27 editor Python, then tools/polish_galley_bath.py for the small buff-brick window backdrop and final placements. The backdrop is not a new walkable yard. tools/capture_compact_apartment.py creates five
native offscreen angle checks. Validate with tools/test_flat24_rooms.py on a
disposable exact project copy only (set RAYON_SCRATCH_ROOM_QA=1 because it
saves a temporary test pawn). The normal ThirdPersonCharacter and its
original 84 cm capsule entered the galley to y=158.8, came into the hall,
entered the bathroom to y=-159.4 and returned without teleporting or height
changes. Only the fixture movement speed was limited in scratch. Saved
level rendering and actual movement were checked; standalone frame rate,
fixture interactions and a fully dressed courtyard are separate work.
