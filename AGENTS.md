# RAYON: 1992 — AI Development Rules

## Project
- Commercial single-player open-world crime drama set in Moscow and Lyubertsy in the 1990s.
- Engine: Unreal Engine 4.27.2. Target: Windows PC and Steam.
- Use UE4.27-compatible C++ and Blueprints. Do not introduce UE5-only APIs.
- Performance baseline: GTX 1650 4GB, i5-10400F, 16GB RAM.
- Prioritize high-quality licensed 3D assets, believable environments, and optimization.

## Safety
- Work only inside this repository.
- Never modify main directly. Use dedicated task branches.
- Never delete existing project assets without approval.
- Never publish releases, push changes, or merge branches without approval.
- Never access personal files, credentials, browser data, or unrelated directories.
- Do not install software, use paid APIs, or download third-party assets without approval.
- Record asset sources and commercial license terms.

## Workflow
- Inspect existing files and requirements before changing anything.
- Make small, reviewable changes with clear descriptions.
- Never claim Unreal compilation or visual testing succeeded unless actually verified.
- The Mac is used for code and documentation; Windows performs Unreal builds.
- Report changed files, tests performed, limitations, and next steps.
- Preserve compatibility with Git LFS and Unreal binary assets.
