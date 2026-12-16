# Standalone Windows build

The Git checkout is source, not a game download. It contains project assets (Git LFS), config, editor-authoring scripts and documentation. Generated binaries, caches and game builds must remain outside it. Use the same validated UE **4.27.2** version on Windows, hydrate LFS and work from a clean commit. The current playable entry is `/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox`.

From PowerShell in a dedicated clean checkout:

```powershell
git lfs pull
.\tools\Package-Win64.ps1 -OutputRoot C:\CityRunnerStudio\RayonBuilds -Configuration Development
```

With a copy already hydrated, a preflight without a full cook is available via `-VerifyContentOnly`. The current Blueprint-only project can use the installed UE4 Win64 game target, provided UE4 AutomationTool confirms a valid receipt and no native module is needed. The Python, editor utility and Sequencer scripting extensions are restricted to the Editor target; native Sequencer playback and its cooked content remain part of the game; if native code is adopted, revisit compiler requirements and do not silently reuse the precompiled target.

The script makes a new revision-named directory and writes the build provenance separately from the distributable. Run **WindowsNoEditor/Rayon1992.exe**. For a direct download, archive the **whole WindowsNoEditor folder**, including the engine/requirements and game content, not just the executable. Extract before running. A development preview is not a signed Shipping game, clean-machine validation, or Steam release.

## Later: Steam

- Use a tested Windows Shipping cook and preserve its release manifest/asset registry outside Git for reproducibility. Test both direct and Steam-provided Windows prerequisites on a clean Windows machine; no Editor should be required.
- Upload the complete Windows build into the Windows depot via SteamPipe. Configure the relative launch executable and necessary redistributables in Steamworks. Use a private test branch before any public release.
- Keep Steam credentials, personal face-reference photos and Steam build/upload secrets out of Git and out of packages. Record every third-party commercial-use license/attribution before publishing. Don't bundle Rockstar mod files or assets; only original work or clearly licensed dependencies.
- Test first-run and save locations, packaged assets, input, and sustained frame times on the target PC. Installing the editor/prerequisites on a dev PC does not substitute for a clean-machine test.

References: [Epic UE4.27 Build Operations](https://dev.epicgames.com/documentation/en-us/unreal-engine/build-operations-cook-package-deploy-and-run?application_version=4.27), [Epic UE4.27 Releasing](https://dev.epicgames.com/documentation/en-us/unreal-engine/releasing-your-project?application_version=4.27), [SteamPipe](https://partner.steamgames.com/doc/sdk/uploading?language=english), [Steam review](https://partner.steamgames.com/doc/store/Review_Process).
