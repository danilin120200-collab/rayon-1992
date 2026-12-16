# Stairwell PBR material kit

## Start here

These are additive materials, not changes to the level. They're intended for the 1990s stairwell, using three physically sourced 1K maps per material and a small editable UE material graph.

| Unreal material under `/Game/Rayon1992/Materials/StairwellPBR` | Use | Physical width of one repeat | Design |
|---|---|---:|---|
| `M_LandingOilPaint` | Lower wall, up to the old paint line | 2 m | Green enamel with softened scan contrast so bare spots are local; finish shifts from satin paint to rougher damaged areas |
| `M_UpperWallPlaster` | Upper wall and landing surround | 2 m | Warm, desaturated plaster with restrained stain/pit contrast and matte response |
| `M_WornStairConcrete` | Treads, risers and floor landings | 2.1 m | Subtle normal detail and diffuse variation; roughness never falls below 0.62, without shiny or glittery stone |

For final mesh UVs, map one period of UV0 to the width above; `UV Repeat` defaults to 1.0 and can be overridden in a material instance. Nonuniformly scaled prototype boxes can stretch UVs: bake dimensions and use correctly scaled mesh UVs for final geometry rather than assuming a projected world scale. Avoid repeating major visible chips at adjacent panels by varying mesh UV placement. Keep paint-band shape, extra impacts near doors/rail brackets, and the final balance of graffiti separate from these base materials.

All maps are 1024 × 1024 and use default mip generation/streaming. Color is sRGB; DirectX tangent normals are linear normal-map compression (no Y flip), with material-level detail strength; packed ARM is linear and feeds R into AO and G into Roughness. The input B channel contains metallic but is intentionally unused: all three are dielectric. No tessellation, pixel depth offset, scene effects, or high-resolution displacement. These design choices are not a performance benchmark.

## Built from source

Official Poly Haven photo/scan sources are [Painted Concrete](https://polyhaven.com/a/painted_concrete), [Painted Plaster Wall](https://polyhaven.com/a/painted_plaster_wall), and [Concrete Floor](https://polyhaven.com/a/concrete_floor). All are covered by the [Poly Haven CC0 asset license](https://polyhaven.com/license) and usable in commercial distribution. Paint and plaster tint, contrast, normal strength, and roughness ranges were tuned for this project. These are not extracts from any other game and do not include personal references. Canonical URLs, filenames, dimensions, and upstream MD5 / verified SHA-256 are in [stairwell-pbr-sources.json](stairwell-pbr-sources.json). Keep that file for third-party provenance.

1. Download only the nine listed PNG files into a source directory outside Git, naming each according to its manifest record's `file` field. Set `RAYON_PBR_SOURCE` to that directory. The import script verifies SHA-256 before using each file.
2. Run the existing UE 4.27.2 editor commandlet from the repository root, with the game's editor-only Python tooling enabled:
   ```powershell
   $project = (Resolve-Path .\Rayon1992\Rayon1992.uproject).Path
   $script = (Resolve-Path .\tools\build_stairwell_pbr.py).Path
   & "C:\Program Files\Epic Games\UE_4.27\Engine\Binaries\Win64\UE4Editor-Cmd.exe" $project "-run=pythonscript" "-script=$script" "-nullrhi" "-unattended"
   ```
   Look for `RAYON_PBR_BUILD_OK`. This intentionally re-creates the three graphs and overwrites their texture imports, so don't run it over hand-authored variations; create variants as instances.
3. For an engine-rendered preview, set `RAYON_PBR_PREVIEW` to an external output folder and run regular `UE4Editor.exe` with that project and `-ExecCmds="py <absolute path to tools/preview_stairwell_pbr.py>" -RenderOffScreen -unattended`. This temporarily substitutes the materials when the older stairwell slots are found, captures two contextual review frames and a controlled left-to-right paint/plaster/concrete sample, then closes without saving the map. Do not use the script in a live editing session.
