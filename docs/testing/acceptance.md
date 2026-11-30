# Runtime evidence and release acceptance

| Level | Evidence |
| --- | --- |
| 00 | DEV image, authenticated access, boot identity, write isolation and recovery |
| 01 | Component architectures, dependencies and Steam discovery and selection |
| 02 | Native module loads, WMTR transport and actual Metal window presentation |
| 03 | General Windows and DX11 compatibility, input, audio and process lifecycle |
| 04 | Official HELLDIVERS 2 launch and security checks, bridge, movement, menus, audio and exit |
| 05 | Matched frame-time, CPU, FEX and Host/Guest memory measurements after bridge success |
| 06 | Release-scope compatibility, stability, installation, update, rollback and redistribution |

Use these levels to track work in any order. Run checks relevant to the change and reuse evidence for unchanged inputs. An authenticated serial console is sufficient for a bound offline Guest. Check account authorization, Steam Cloud protection and recovery before online Steam use. Multiplayer and voice are outside the current bridge milestone.

## Native smoke test

Stage verified payloads in DEV-NATIVE after confirming the disk, authenticated session and isolated writable paths. Use the pinned FX ARM64EC Overlay with its `STEAMAC_DXMT_DIR` option and the Steam-provided Valve Proton ARM64 depot. Keep the existing JE mapping available for the historical DX11 recheck and restoration.

Reuse the GPU readback result below while its component versions and configuration match. FX's x86-64 `d3d11_device_test.exe` covers device creation and offscreen readback. Use the triangle probe for swapchain presentation.

## Experimental tool install and rollback

From the bound DEV Guest, copy the assembled payload and `scripts/manage_native_overlay.py` into private DEV storage. As the ordinary guest user with Steam stopped, run `manage_native_overlay.py install --boot-id BOOT_ID --payload PAYLOAD_DIR` using the boot ID read from that session. Installation reuses FX staging, registers a distinct tool ID and compatdata suffix, and checks the deployed payload. Use `check` to inspect an existing installation. Restart Steam to enumerate the tool. Select `Proton-FX Native DXMT (Experimental)` and verify the title's mapping before launching it.

To roll back, restore the previous Steam tool selection, exit Steam, then run `manage_native_overlay.py disable --boot-id BOOT_ID`. Disabling moves the experimental tool outside Steam's compatibility-tools directory. It preserves the isolated prefix and leaves the stock and historical tool trees intact. Confirm the original mapping before resuming the historical baseline.

## 2026-12-01 offline DEV result

The signed layer is attached explicitly as a read-only second disk. The VM has no external network device and no host share. The payload was transferred through the authenticated serial console and verified against the assembly checksums inside the Guest. With DEV Steam stopped, the experiment installed and checked the isolated Steam tool, keeping the probe prefix separate from the game.

Run the existing x86-64 probe using the installed `SteamLinuxRuntime_4-arm64/_v2-entry-point` and the experimental tool's `run` entry. Pass the Guest graphical session's X11 display and user runtime directory when starting from serial. The first attempt without a display timed out after WMTR connected. With `DISPLAY=:0` and the Guest runtime directory, a Windows command file captured the probe's own output and exit code.

Observed results include:

- AArch64 probe process ELF and actual mappings for `libarm64ecfex.so`, the isolated Prefix D3D11 PE and the installed AArch64 `winemetal.so`.
- Loader events for the x86-64 probe, ARM64EC FEX builtin, DXGI, D3D11 and WineMetal PE. The loaded overlay payload matched the verified ARM64X build.
- WMTR ring connection with 64 slots. The probe reported D3D11 device creation and `D3D11 GPU readback: passed` with exit code 0.
- The probe uses an offscreen buffer. Swapchain presentation and Steam's own tool selection still need verification. Neither the legacy nor the Native game was launched.

The real DEV tool was then disabled, removed from the compatibility-tools directory, and reinstalled from the verified payload. The probe prefix survived and the stock Proton entry point, version file and tool manifest digests were unchanged. This verifies tool-level recovery. A full disk restoration, isolated SSH transport and Steam Cloud/account acceptance remain pending.

## Window probe

The [DXVK D3D11 triangle sample](https://github.com/doitsujin/dxvk-tests/blob/257d9e47c1e6092df1f5da4ab36367769cb13f35/d3d11/d3d11_triangle.cpp) renders through a Win32 swap chain. The project patch writes the result after 180 successful Presents or on a failed Present. It retains the sample's renderer. The [ARM64 build](https://github.com/LSJOP/Proton-FX/actions/runs/46481283132) produced x86-64 PE SHA-256 `2481dacb36cd57e4a314f341c198476956c228d1a0b2dbcfcd9e55218edeafbb`, which matched the downloaded executable.

Reuse the bound offline Guest, ARM64 Runtime 4, signed 1.9.17 executor, experimental tool and independent probe prefix. Record the Present count, exit status, WMTR Host Executor drawable timestamps under `WMTR_PRESENT_TRACE=1`, and Wine, FEX and DXMT mappings. The readback log and the five-file [payload fingerprints](../research/native-payload-20261201.md) remain the baseline evidence.

On 2026-12-01 the reused probe exited 0 after 180 successful Presents. In the direct serial launch, the Host Executor logged 180 drawable callbacks and zero positive presentation timestamps. FX keeps the WMTR game layer hidden while Gamescope focuses Steam. A repeat with a temporary Gamescope ID for the probe window, on the game Xwayland display, recorded the FX focus transition and 174 positive drawable timestamps across the same 180 callbacks. The probe exited 0 and the original Gamescope focus order was restored.

DEV Steam registered `proton_fx_native_experimental`, loaded its manifest and resolved the ARM64 Runtime 4 command prefix. In the actual HELLDIVERS 2 compatibility menu, Valve Proton, Proton-JE and `Proton-FX Native DXMT (Experimental)` were present. Choosing Proton-FX and then restoring the historical Proton-JE produced both per-title mapping entries in Steam's compatibility log. This verified discovery and selection with the installed Steam depot. The window probe used its own compatdata.
