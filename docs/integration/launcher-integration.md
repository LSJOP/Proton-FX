# 绝地潜兵2 FX启动器 integration

Follow the [Stable development policy](../../AGENTS.md#stable-development). Retain the v1.6.5 baseline for rollback. Support FX 1.14.0 and later through verified trusted interfaces and capabilities. Default to DX11 + DXMT with Compatible 0.3.3 and use stock Proton-JE automatically for DX12. Keep DXMT MetalFX upscaling separate from Guest scaling. FX alone provides frame generation, initially off. The launcher must not bundle or operate a second Presenter.

FX Steam Launcher provides the isolated Guest, Metal host service and signed read-only layer. Proton-FX Compatible provides a standard Steam tool, Wine, wineserver, RF FEX, DXMT and WineMetal. It applies the HELLDIVERS 2 launch profile inside the tool. The launcher reads and selects the AppID 553850 Steam mapping, deploys a verified local installer when supplied, and shows installation and runtime evidence.

| Item | Value |
| --- | --- |
| Compatible Steam tool ID and directory | `proton-fx-compatible-reclaim` |
| Historical JE rollback ID, when verified | `proton-je-11.0-20261014-3-dxmt-local` |
| Prefix suffix | `-proton-fx-reclaim` |
| Compatible receipt | `compatibilitytools.d/proton-fx-compatible-reclaim/.proton-fx-compatible.json` |
| Receipt fields | `schema` (2), `version`, `tool`, `display_name`, `sha256` (relative critical paths) |
| Launcher-supported application | `553850` |

Use the observed Steam mapping for selection. During a change, require an idle game and safely stop Steam before writing only that title's entry. Re-read the mapping before launch after Steam signs in. For the Compatible DX11 route, verify that the running FX instance exposes D3D11 on Metal before dispatch. Preserve the current mapping, saved preferences and a verified rollback. Do not infer DX12 support from a DX11 check.

Verify coverage of both graphics choices, migration and recovery before retiring an unnecessary manual JE selector and its obsolete deployment logic. Keep JE inputs, tool IDs and Prefix data that supported installations still use. Do not edit the game's launch options or apply JE's DXMT deployment to the Compatible tool.

The launcher uses [the Compatible 0.3.3 installer](../../scripts/launcher_compatible.py) from a pinned commit. It verifies the installer archive before execution, the authenticated boot and read-only FX source files before installation, and the 54-file inventory and tracked Prefix dependencies before use. Only the Wine module is reused from the signed v0.3.2 installer. RF and JE come from the existing verified deployment inputs. The launcher never distributes FX renderer binaries. It uses automatic stock Vulkan dependencies for DX12.

Keep the Steam tool ID and Prefix unchanged. A recognized previous install can be backed up but cannot satisfy current integrity checks. A failed final check reverses the exchange. For a deliberate rollback, stop the game and Steam, verify the previous installation and mapping and use the existing rollback slot. If occupied, leave that slot alone and keep the prior tool in its private before-install directory.

### Standalone release and recovery

The [Stable releases page](https://github.com/LSJOP/Proton-FX/releases/latest) exposes the installer, `build-manifest.json`, `SHA256SUMS`, its SSH Ed25519 signature `SHA256SUMS.sig`, and corresponding Wine source. Resolve the release tag, fetch the assets from that explicit tag, and verify with a previously trusted [release signer](../../manifests/release-signers) using identity `proton-fx` and namespace `proton-fx-release`. Verify the signed manifest and installer hashes before extracting or executing the installer. The `fetch_stable.py` client performs these steps and accepts an explicit tag independently of the launcher version. Initial signer trust comes from the integrating project's reviewed source.

The ordinary FX Guest path uses `manage_compatible.py --fx-guest` and `select_compatible.py --fx-guest` with the authenticated boot ID, signed read-only layer and Steam stopped for changes. Installing registers the compatibility tool. Use `check` for the structured version and installed hashes, `install` for updates, and `rollback` for the previous verified installation. Verify a usable replacement mapping before disabling or uninstalling an active Compatible mapping. Preserve the existing Stable installer’s JE prerequisite where it applies. The installer takes the locked JE archive and matching RF tree as inputs. The launcher can reuse its verified input archive or fetch the locked URL in the manifest, and use a matching existing RF tree. Release assets exclude those external inputs and the FX graphics layer. The launcher v1.4.0 candidate consumes the signed version metadata. It signs in to the selected authenticated Guest and verifies the public installer before invoking the Guest manager. The existing graphics card exposes explicit update and rollback actions for the selected Compatible tool. The public package was downloaded anonymously, then the ordinary Guest CLI installed v0.3.1, verified 53 files and rolled back to v0.3.0 in bound offline DEV. App-to-Guest live interaction remains a separate acceptance check.
