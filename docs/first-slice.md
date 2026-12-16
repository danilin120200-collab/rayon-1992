# First playable slice: apartment to courtyard

Goal: one continuous traversal in UE 4.27.2, from a small apartment through the landing and stairwell into the courtyard. Keep the existing Third Person template map as a comparison baseline.

1. Create a separate graybox map with apartment spawn, landing, stairwell and courtyard, at real scale. Use only simple geometry and existing template assets.
2. Add one reusable Blueprint door interaction, with a clear prompt, and one visible exterior exit. Do not add combat, driving, or streaming to this milestone.
3. In Windows PIE, walk the route in both directions. Check stairs and door collision, camera clipping and respawn. Package a Development Windows build only once PIE passes.
4. Capture frame time in the courtyard against the GTX 1650 / i5-10400F / 16 GB baseline. Replace placeholders with period-appropriate assets only after recording sources and licenses.

Done means a first-time player can reach the courtyard and find their way back without instructions, getting stuck, or clipping through doors.
