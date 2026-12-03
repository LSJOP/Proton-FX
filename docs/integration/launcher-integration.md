# 绝地潜兵2 FX启动器 integration

FX Steam Launcher provides the isolated Guest, Metal host service and signed read-only layer. Proton-FX Compatible provides a standard Steam tool, Wine, wineserver, RF FEX, DXMT and WineMetal. It applies the HELLDIVERS 2 launch profile inside the tool. The launcher reads and selects the AppID 553850 Steam mapping, deploys a verified local installer when supplied, and shows installation and runtime evidence.

| Item | Value |
| --- | --- |
| Compatible Steam tool ID and directory | `proton-fx-compatible-reclaim` |
| Stable rollback ID | `proton-je-11.0-20261014-3-dxmt-local` |
| Prefix suffix | `-proton-fx-reclaim` |
| Compatible receipt | `compatibilitytools.d/proton-fx-compatible-reclaim/.proton-fx-compatible.json` |
| Receipt fields | `schema` (2), `version`, `tool`, `display_name`, `sha256` (relative critical paths) |
| Launcher-supported application | `553850` |

Use the observed Steam mapping for selection. During a change, require an idle game and safely stop Steam before writing only that title's entry. Re-read the mapping before launch after Steam signs in. Verify that the running FX instance exposes D3D11 on Metal before dispatch. Automatic recovery from an FX boot without host Metal support is pending. An existing external tool remains a valid manual choice. Keep the saved JE graphics preferences and the JE rollback intact when selecting Compatible. On Compatible, show DX11 on and lock the switch. Do not edit the game's launch options or apply JE's DXMT deployment to the Compatible tool.

Installation and upgrades use a separately staged private package. A launcher candidate can receive the verified installer files under `~/.local/state/proton-fx/launcher-inbox/installer` and the locked upstream archive and RF FEX tree beside it. Supply the archive as `proton-je-11.0-20261014-3.tar.xz` and the tree as `rf-fex`. The current source candidate pins the exact approved installer members. An absent or different package leaves the existing Steam mapping available. Use the [installation and rollback procedure](../development/build.md#standalone-compatible-installation) for manually managed installs and upgrades.

Report the installed version from the validated receipt. The Steam mapping can establish a selected or applied configuration. Only a live game process with the expected DX11 argument, Proton-FX Wine and WineMetal mappings, and matching D3D11 DLL supports a verified renderer result. See the [DEV acceptance evidence](../testing/acceptance.md#standalone-compatible--2026-12-03).

## Stable distribution contract

The [Stable releases page](https://github.com/LSJOP/Proton-FX/releases/latest) exposes the installer, `build-manifest.json`, `SHA256SUMS`, its SSH Ed25519 signature `SHA256SUMS.sig`, and corresponding Wine source. Resolve the release tag, fetch the assets from that explicit tag, and verify with a previously trusted [release signer](../../manifests/release-signers) using identity `proton-fx` and namespace `proton-fx-release`. Verify the signed manifest and installer hashes before extracting or executing the installer. The `fetch_stable.py` client performs these steps and accepts an explicit tag independently of the launcher version. Initial signer trust comes from the integrating project's reviewed source.

The ordinary FX Guest path uses `manage_compatible.py --fx-guest` and `select_compatible.py --fx-guest` with the authenticated boot ID, signed read-only layer and Steam stopped for changes. Installing registers the compatibility tool. Use `check` for the structured version and installed hashes, `install` for updates, and `rollback` for the previous verified installation. Select JE before disabling or uninstalling an active Compatible mapping. The installer takes the locked JE archive and matching RF tree as inputs. The launcher can reuse its verified input archive or fetch the locked URL in the manifest, and use a matching existing RF tree. Release assets exclude those external inputs and the FX graphics layer. The launcher v1.4.0 candidate consumes the signed version metadata. It signs in to the selected authenticated Guest and verifies the public installer before invoking the Guest manager. The existing graphics card exposes explicit update and rollback actions for the selected Compatible tool. The public package was downloaded anonymously, then the ordinary Guest CLI installed v0.3.1, verified 53 files and rolled back to v0.3.0 in bound offline DEV. App-to-Guest live interaction remains a separate acceptance check.
