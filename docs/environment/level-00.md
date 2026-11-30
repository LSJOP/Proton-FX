# Phase 02 · Level 00

| Check | 2026-12-01 |
| --- | --- |
| Host and filesystem | Apple Silicon, 24 GiB unified memory, external APFS, about 1.0 TiB available |
| Production and historical images | Protected. Existing historical master explicitly contains Steam login and game data. |
| Host load | Observed memory pressure warning and 14.4 GiB swap in use. VM boot and heavy builds deferred. |
| Independent local storage | Directories created for Native, Legacy, baseline and build. Both DEV directories contain separate signature-verified FX 1.9.17 bundles. No guests provisioned. |
| Seed, shutdown and active writers | Official CLI preflight with a dedicated Native preference domain exited at Valve's agreement prompt and created no image. Existing historical master is excluded. |
| Unique disk, actual writes and restore | NOT RUN on a real new SteamOS disk |
| Dedicated FX domain, SSH trust, Guest mount and Steam state | NOT RUN |
| BUILD runtime | Dedicated Linux environment pending |
| Level 00 | BLOCKED on Valve agreement acceptance and safe host resources for live checks |

Keep the private environment receipt fail-closed. On first boot, use the new test disk and separate settings, with host shares disabled. Verify actual FX process and disk identity, SSH listener and host key, guest boot and mount identity, independent Steam state and all writable paths. Verify real test writes and recovery on an independently identified test disk before deploying Proton.

The signed launcher logged a writable Metal compiler cache at its common bundle-ID cache path during CLI startup. Separate preferences and app paths alone do not establish host cache isolation. Check actual cache paths before live validation and resolve overlapping writable state.

Official seed creation requires acceptance of the [SteamOS agreement](https://store.steampowered.com/steamos/download/?ver=steamframe) and [Steam Subscriber Agreement](https://store.steampowered.com/subscriber_agreement/). The CLI preflight was run without recording acceptance.
