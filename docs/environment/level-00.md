# Level 00 · Environment evidence

See the [2026-12-02 isolation audit](isolation.md) for the current named FX, split Guest bindings and offline runtime readback. The original clone procedure follows.

| Check | 2026-12-01 evidence |
| --- | --- |
| Historical source identity | The cold-regression script identified the same work image as the FX host log paired with the final 1.9.17 DXMT boot. The historical renderer log reports loaded DXMT modules and D3D feature level 12.1. |
| Shutdown and source ownership | The final host log shows Guest unmount of /home, deactivation of swap and System Power Off. No competing handle was observed around cloning, and the exclusive lock used by FX was acquired. The historical source stayed in place. |
| APFS CoW | Two strict clonefile calls produced distinct same-volume file identities, each 144,286,154,752 logical bytes. Sixty-five 64 KiB regions matched among source and both clones. Source identity, size and modification/change times matched before and after. |
| BASELINE | Read-only and user-immutable. Kept offline. |
| DEV-NATIVE | Private writable clone, separate vendor-signed FX app, dedicated preference domain, explicit DXMT host library and offline first-boot entry point. |
| Existing project images | No project VM images existed before this step. Migrated both project-owned FX app copies into the consolidated environment directories. |
| Shared Metal cache | FX's startup probe uses a unique exclusive temporary file and unlinks it. The directory is a per-user, bundle-ID system compiler cache. Keep normal cache behavior and avoid deleting, redirecting or changing permissions on the shared tree. Guest shader and game caches remain on the isolated image. Live cache behavior is pending. |
| Initial host load | An early boot attempt was deferred while the host reported memory pressure and roughly 14.4 GiB swap in use. |
| Live binding, writable layer, SSH and recovery | Pending. No DEV VM was booted. |
| Historical gameplay recheck | Pending. No new bridge, movement, menus, sound or exit evidence. |

Historical component anchors for DEV readback are Proton-JE 11.0-20261014-3 with ntdll prefix `a699b73899f8`, active RF FEX `ce93cadae7b7`, Runtime 4 `4.0.20261021.265997`, active DXMT D3D11 `139a2752b292` and WineMetal `187eb37633f1`. These values come from the historical run. Read them back from the clone after boot.

Use `bash scripts/boot-dev-offline.sh` for the bound DEV clone when the host can accommodate it and FX is idle. It verifies the image and signed app and boots without a host share, network or SSH. Before Guest writes, confirm the FX worker opened the bound DEV disk and the authenticated Guest has isolated write paths. Use a distinct localhost port and host trust file if an experiment needs SSH. Verify account use, Steam Cloud state and recovery before online Steam use. Keep game settings intact and preserve the historical tool mapping for comparison.

## Subsequent offline boot

After the host returned to normal with stable swap, a four-vCPU, 6 GiB offline boot reached the Guest multi-user target, mounted /home and exited after a graceful shutdown request. The FX process opened the bound DEV image. Its mtime advanced; BASELINE remained read-only, immutable and unchanged. SSH was disabled for the offline boot. Level 00 remains incomplete. See the [boot record](../research/native-payload-20261201.md).

The serial retry used a controlling foreground PTY. FX's console otherwise only forwards output. The ordinary Guest account authenticated, and read-only commands confirmed AArch64, a boot ID, a machine identity hash, writable /home, SSH host-key fingerprints and the Steam-managed Proton 11.0 (ARM64) directory. Guest identity evidence remains private. The Steam configuration readback did not establish Steam Cloud protection. SSH transport, cloud/account isolation, recovery and full Level 00 are still open.

## Offline integration scope

For the disconnected graphics probe, the host checked the FX worker and DEV disk binding, the authenticated Guest confirmed its own writable home, and no host filesystem share or default network route was present. A test file written beneath the private Guest state directory survived a shutdown and reboot. The BASELINE stayed immutable with unchanged metadata. The existing DEV image was the only writable VM image in the test. Full image restoration remains untested.

An explicit FX disk argument suppresses FX's default secondary-disk setup. The offline launcher now explicitly attaches the signed FX layer as a read-only secondary disk, which restores the official Guest graphics and overlay tools.
