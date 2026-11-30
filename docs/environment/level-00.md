# Phase 02 · Level 00

| Check | 2026-12-01 |
| --- | --- |
| Host and filesystem | Apple Silicon, 24 GiB unified memory, external APFS, about 1.0 TiB available |
| Production and historical images | Protected. Existing historical master explicitly contains Steam login and game data. |
| Host load | Observed memory pressure warning and 14.4 GiB swap in use. VM boot and heavy builds deferred. |
| Independent local storage | Directories created for Native, Legacy, baseline and build. No guests provisioned. |
| Seed, shutdown and active writers | Clean seed pending. Obtain a new disk with the official FX installer under isolated preferences. |
| Unique disk, actual writes and restore | NOT RUN on a real new SteamOS disk |
| Dedicated FX domain, SSH trust, Guest mount and Steam state | NOT RUN |
| BUILD runtime | Dedicated Linux environment pending |
| Level 00 | BLOCKED on safe boot resources and creation/acceptance of the clean seed |

Keep the private environment receipt fail-closed. On first boot, use the new test disk and separate settings, with host shares disabled. Verify actual FX process and disk identity, SSH listener and host key, guest boot and mount identity, independent Steam state and all writable paths. Verify real test writes and recovery on an independently identified test disk before deploying Proton.
