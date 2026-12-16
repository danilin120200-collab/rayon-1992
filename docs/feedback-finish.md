# Finish corrections from the 3be5e76 playtest (UE 4.27.2)

The square under the side table was two coplanar meshes, not a light effect.
The apartment floor and the roof of the ground-floor vestibule both presented
a top face at Z=270 cm within the table footprint. Moving the view four
centimetres changed which areas drew plaster and which drew parquet; turning
off the sun did not remove the patch. The vestibule roof now tops out at
Z=261 cm while its underside stays at exactly Z=250 cm and the exposed
apartment floor stays at Z=270 cm. No new visible overlay was added.

The basket-weave parquet uses a gentler wood-grain pattern and derivative-based
filtering of the seams and wallpaper details. Its sheen was reduced without
altering the directional light, practical fixtures, exposure, or dynamic
shadow settings.

Old stand-off graffiti strokes and paint chips were removed. The two marks
now evaluate as faded pigment in the existing structural wall material,
without geometry or shadows. The pictures are two original flat prints
(a sepia fern study and a silkscreen-style cottage and birch print), with no raised features. The new unbranded TV references 1989-1992 tabletop CRT proportions:
charcoal plastic shell, 4:3 flat-forward curved-corner bezel, speaker grille,
and small side controls; no copied logos, textures or models.

Period references (for silhouette only): the MTUCI museum's Rubin 51/54Ts-402
catalogue entry at https://museum.mtuci.ru/lp/catalogue/ and the 1992 Horizont
51Ts-418D appearance/manual at
https://rw6ase.narod.ru/index1/tw/tw_cw_stand/gorizont51tc418.html.

To reproduce on the clean local 3be5e76 snapshot, run
tools/refine_feedback_finish.py once, then tools/finish_feedback_closeups.py once, in UE4 editor Python. Use
tools/capture_feedback_finish.py to reload and capture six inspection angles
and 24 ordered viewpoints crossing the affected segment, then
tools/verify_hinged_landing.py for the native door and route tests.
In the old under-table comparison a fixed sample region moved from 11.41% to 66.24% bright, near-neutral pixels as the camera shifted four centimetres (four RGB thresholds). None of the 24 corrected samples showed that patch. This is a scoped image check, not a whole-game performance or sharpness claim.
