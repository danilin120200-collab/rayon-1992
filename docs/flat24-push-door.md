# Flat 24 push door

UE4.27 physics constraint, closed in the absence of a push. The previous
timer/autoplay controller is absent from the playable map; its sequence asset
is preserved with the earlier local checkpoint. Move into the leaf from
inside flat 24 to push it outward. When the body clears the swing, the
damped hinge brings it back to the stop. The capsule blocks the leaf while
standing in its way. It is possible to walk back through while it is open.
Once closed, the outward-opening door does not support opening from the
landing yet; an exterior handle/pull interaction is a separate task.

The QA copy of the exact shipped map used the real ThirdPersonCharacter,
the standard capsule and physics interaction, with a 165 cm/s walking
speed set on the test instance. It verified: remained closed during idle;
first outward pressure; capsule kept the door open; return to the flat while
still open; second outward pass; smooth self-close after clear in about one
second. A hidden NullRHI QA process only threw in OculusEditor during module
shutdown after all pass markers; gameplay had finished and no source files
were affected. No performance or all-speed guarantee.

Reproduce authoring after the committed four-flat layout using editor
Python build_pressure_hinge.py then tune_pressure_hinge.py. The runtime is
native physics—no editor scripts needed during Play. For verify_pressure_walk.py
make a disposable full project copy and explicitly set RAYON_SCRATCH_HINGE_QA=1;
this test places and saves a test pawn only in that copy. Keep the
production map free of its fixture.
