# rayon-1992
Open-world crime action game set in 1990s Russia. Unreal Engine 4.27.

## Windows development baseline

- Unreal Engine **4.27.2**. Open `Rayon1992/Rayon1992.uproject` in the installed Epic Launcher 4.27 editor. The descriptor uses the portable `4.27` engine association.
- This local slice opens Flat 24 on floor 2 of the five-story walk-up. See [play instructions and verification](docs/walkup-playtest.md). The original UE4 Third Person example is still available unchanged.
- Install Git LFS before checkout or staging. The existing attributes track Unreal maps/assets and source models. Do not commit generated caches, developer-local content, or baked lighting.
- The copied project assets come from the installed Epic Unreal Engine 4.27 Third Person template; no third-party assets were added. Track the source and commercial terms for future assets.
- A prior baked-lighting asset was excluded intentionally. Rebuild lighting in Unreal once the level is ready.

## Local import provenance

The project was first prepared against the GitHub archive for `e6734223dfeafa4dcd93b70aea57675a30b30b5c`. This branch applies the verified import directly on top of that actual `ai/bootstrap` commit. The offline snapshot commit is not part of this branch.

See [first playable slice](docs/first-slice.md) for the next milestone.

## Verified Windows smoke

Ran the Third Person map on Unreal Engine 4.27.2 in unattended `-game -NullRHI` mode. The game world loaded for play and the process exited with status 0. The expected missing baked-lighting warning is due to the intentionally excluded generated lighting file. This does not verify graphics, player input, performance, or packaging.
