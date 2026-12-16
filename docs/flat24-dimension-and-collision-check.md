# Flat 24 proportion and collision checkpoint

UE 4.27.2; playable map /Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox. This pass changes the apartment and the specified common-space fixtures only.

| Item | As built / checked |
| --- | --- |
| Template mannequin | Approx. 183 cm actual skeletal bounds at scale 1, native 84 x 192 cm collision capsule. No changes to model, controls or shipped camera. |
| Ceiling and interior opening | 250 cm from slab finish to ceiling; kitchen finished trim 207 cm above floor and bathroom hinge leaf approx. 206 cm tall. |
| Kitchen | Approx. 7.02 m² inside walls without moving exterior or window; counter about 89 cm, table 68 x 51 cm at 75 cm height, 26 cm stool tucked beneath, table / closest cabinet footprint separated by at least 20.5 cm along their nearest approach axis. |
| Blocking geometry | 105 x 192 cm capsule makes the kitchen opening and dog-leg to the center of the appliance aisle. Actual template movement entered and left both rooms and crossed the hall. The working door still pushes outward from inside, holds the occupied gap and closes after clearance. |
| Camera / visual checks | Captures use the solved camera component inside SIE, tagged fixed diagnostic shots separately. Default 300 cm spring arm can shorten aggressively near a stair corner; a sampled tight pose was about 80 cm. That makes the correctly sized mannequin fill the image. Local camera obstruction handling is separate from changing human or apartment scale. |
| Landing corrections | Four old 24 x 32 cm scratch planes had remained at the previous height, casting detached shadows. Removed the planes, seated the real sills into masonry and retained glazing collision. Floor 4 has a hollow ceramic rim and recessed metal threads, no bulb or emitter there. |

Reference for future finish: reference 1 sets thin metal uprights, dark grip, worn concrete, green/cream paint and warm practicals; use reference 2 only for believable edge wear. Separate art proportions, blocking collision and gameplay clearance before adding detail. Keep window location consistent between inside and any future facade pass.

Reproduce authoring with tools/correct_apartment_scale.py on 46aad4a (one-time only). Both QA scripts save temporary fixtures, **never run them against the user-facing project**. Use disposable copies with RAYON_SCRATCH_HINGE_QA=1 or RAYON_SCALE_QA_COPY=1 and RAYON_SCALE_REVIEW_DIR set for capture.

Closed return through No. 24 and hand animation are not implemented by this checkpoint. The work requires a runtime graph: outside-only E while close/facing the actual handle, temporary motor target only in the existing outward range, continued occupation protection, and automatic closing only once clear. The model must be able to move through the open doorway from either side while an idle/bump case stays closed on the landing. No auto-play substitute.
