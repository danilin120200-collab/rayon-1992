# Player camera comfort checkpoint

Stock ThirdPersonCharacter, UE 4.27.2. The camera spring arm's world target offset is now +42 cm in Z. Its 300 cm maximum length, native trace channel, probe, 90-degree lens, look input, model scale, movement and collision all stay unchanged. No global graphics effect was added.

A 12-pose/8-profile comparison used the actual spring-arm component with a reproducible aim on the saved level. At the same downward angle, the tight stair-window pose improved from about 1.17 m to 2.55 m of camera-to-pawn distance; the most cramped bathroom turn from 36 cm to 64 cm. A fresh PIE with the persisted Blueprint and no setting override rehoused the original pawn camera; at level aim the stair-window pose measured 0.81 m before and 1.76 m after, kitchen-side 1.53 m before and 1.61 m after, living-room corner 1.96 m before and 2.46 m after.

The tight bathroom turn can still bring the camera to about 60 cm. The centered stair-window angle is still visually obstructed in the captured view. These are work items, not falsely treated as fixed by altering pawn size or disabling room collision. No frame-rate claim is part of this change.

To re-author the single stock Blueprint setting against effeb73, run tools/set_player_camera_height.py once from that exact project's Unreal Python console (or hidden editor). It identifies the packaged generated-class SpringArmComponent template, saves the containing asset, and checks a new pawn inherits the value. It does not write map files. Use disposable clones for fixture-based capture checks.

Future landing art reference: individually beveled timber panels, wear concentrated near handles/edges and thresholds, varied door mats and shoes placed by specific doors. Inherit the period lighting and materials research; no pixels or assets taken from another game. Performance target for separate packaging/playtests: evaluate 1080p on the user's GTX 1650 before publishing any requirements claim.
