# 绝地潜兵2FX启动器 integration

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
