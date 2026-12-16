# Playtest: second-floor flat in the five-story walk-up

Open this checkout's Rayon1992/Rayon1992.uproject in Unreal Engine 4.27.2.
The default map remains /Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox.
Press Alt+P (Play), click the viewport for mouse control, and use the unchanged
WASD, mouse and Space controls.

Start in flat 24 on floor 2. Wait briefly for the wooden door to swing outward
onto the landing; it opens automatically once after spawn and holds open, so
it cannot swing shut on the player. There is no E-key interaction in this pass.
Take the near flight down, make the 180-degree turn at the half-landing window,
descend the return flight, then follow the first-floor hall to the separate
vestibule and turn into the courtyard. The farther flight on floor 2 leads up.

## Layout and visuals

- Five connected floors at 2.70 m spacing with four two-pane windows on the
  intermediate landings. There are 72 colliding treads at 15 cm rise across
  eight flights. Floors 3–5 have accessible landings, not modeled flats.
- Door rotates 92 degrees around its actual jamb pivot. The leaf is wood with
  inset panels, hinge knuckles, brass hardware and a number plaque. The old
  sliding sequence asset is retained only as an unused checkpoint reference.
- Worn green lower paint, warm plaster above, concrete treads, dark metal
  handrails, a first-floor service panel and a separate vestibule establish
  the look. These are simple graybox materials, not final scanned assets.
- Period-informed, not a reconstruction of a specific address or series.
  The approximate scale follows the 1963 1-464A explanatory note:
  https://vunivere.ru/work12736?screenshots=1
  The half-landing window motif is documented in the discussion of 1-464:
  https://elib.sfu-kras.ru/bitstream/handle/2311/32090/mag_makrushina_s.g._dissertaciya.pdf?sequence=#page=36

## Verified in the isolated Windows check

- Reopened the saved map and checked five floor levels, four half-landings,
  all 72 treads with collision, the vestibule and the door binding.
- Ran native Unreal simulation: closed assembly blocks a pawn-sized capsule;
  the leaf sweeps outward about the hinge and the same capsule fits through
  the open aperture both ways. It remains at -92 degrees after sequence end.
- Swept an 84 cm by 192 cm test capsule through both flight centerlines
  with stair clearance, the half-landing turn, lower landing, side vestibule
  and courtyard. The hidden simulation did not establish a full keyboard or
  possessed-character walk; do that in the normal Play window next.
- Character, controls and walk/run/jump animations are unchanged. Plan custom
  movement and animation separately when the direction is chosen.

The Unreal Editor authoring order is tools/build_hinged_landing.py followed by
tools/build_walkup_core.py starting at the first playable baseline. Both
scripts guard against rerunning over the completed scene. The verification
script is tools/verify_hinged_landing.py.
