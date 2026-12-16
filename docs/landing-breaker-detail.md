# Landing electrical cabinet and wear

A small reference-led art pass on the same playable Flat 24 project as
80cdbd8. The closed gray enamel cabinet is mounted below the second-floor
plate, clear of cabinet access, doors and the capsule. The old stair paint
material carries a muted oxblood lower edge and faint scuffing in the color,
not as overlapping geometry. Original nearby graffiti and cigarette butts
remain. No live electrical detail, external meshes, or downloaded images
were added; the cabinet is a decorative closed object.

Author with tools/dress_landing_breaker.py; inspect using
tools/capture_landing_detail.py. Offscreen GPU views showed the actual saved
panel and finish. The exact saved map was also checked using the real
ThirdPersonCharacter in a disposable copy: idle door stayed shut, opened
outward under inside contact, stayed out of the occupied capsule, allowed
a return through the still-open door and closed after a second clear exit.

The exterior return from a CLOSED door is not yet a playable interaction.
The original tested hinge is preserved. A prototype physical exterior lever
was confined to disposable QA, not shipped; the closed outside handle needs
a deliberate gameplay input and a tested outward-only implementation.
