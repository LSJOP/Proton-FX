# Runtime acceptance

- Level 00 requires actual DEV image identity, write isolation, authenticated SSH and boot identity, independent Steam state and recovery.
- Level 01 requires validated architectures, dependencies, tool VDF and Steam readback.
- Level 02 requires loaded Wine/FEX, DXMT and WineMetal module identities, WMTR communication and actual Metal presentation.
- Level 03 requires ordinary x86_64 and DX11 programs with input, sound, cold launch, exit and repeat launch.
- Level 04 covers HELLDIVERS 2 through official Steam launch, security checks, bridge and movement, plus distinct mission, audio, multiplayer and voice cases.
- Levels 05 and 06 require matched reproducible measurements and verified independent installation, update, rollback, compliance and release.

Mark each case PASS, FAIL, BLOCKED or NOT RUN. Retain versions, digests, evidence and test scope.

## Native smoke test

After Level 00 and the historical DX11 recheck, stage the verified payload inside DEV-NATIVE. Use the pinned FX ARM64EC Overlay with its `STEAMAC_DXMT_DIR` option and the Steam-provided Valve Proton ARM64 depot. Confirm the Native tool and compatdata resolve to independent paths before running anything. Keep the existing JE mapping available to restore.

Use FX's x86-64 `d3d11_device_test.exe` from the Linux build artifact. It exercises actual D3D11 device creation and GPU readback. Record its exit status, Wine and FEX process architecture, mapped modules and WMTR evidence from that run. This probe does not present a swapchain. Collect actual Metal presentation evidence separately during the game test.

## Experimental tool install and rollback

After Level 00, copy the assembled payload and `scripts/manage_native_overlay.py` into private DEV storage. As the ordinary guest user with Steam stopped, pass the boot ID from the current verified Level 00 receipt to `manage_native_overlay.py install --boot-id BOOT_ID --payload PAYLOAD_DIR`. The script checks the installed FX installer and uses its staging logic, a private Steam tool ID and a distinct compatdata suffix. Run `check` with the same options to verify the stock Proton receipt, prefix guard and deployed payload against the build. Select the experimental entry corresponding to `proton_fx_native_experimental` and verify the mapping before launch.

To roll back, restore the previous Steam tool selection, exit Steam, then run `manage_native_overlay.py disable --boot-id BOOT_ID`. Disabling moves the experimental tool outside Steam's compatibility-tools directory. It preserves the isolated prefix and leaves the stock and historical tool trees intact. Confirm the original mapping before resuming the historical baseline.
