# Phase 01 findings

| Evidence | Finding |
| --- | --- |
| Static source and release inspection | FX v1.9.17 provides the ARM64EC Overlay installer and optional Native build targets. Its inspected signed layer contains x86_64 DXMT payloads. |
| Historical | FX 1.9.15 and 1.9.17 with JE 11.0-20261014-3 and RF FEX reached the HELLDIVERS 2 bridge with DXMT. Earlier DX12 runs reached gameplay. |
| Historical | GE 11-14 and 11-15 x86_64 hit an early Wine/FEX assertion, including the fsync comparison. The trigger and GE ARM64 behavior remain unknown. |
| Historical | FX 1.9.17 demonstrated simultaneous playback and physical DualSense capture in the Legacy setup. Multiplayer voice needs separate acceptance. |
| Unknown | Native HELLDIVERS 2, current multiplayer, long-run stability and performance gains. |

The [handoff record](../handoff/README.md) locates the original materials and fingerprints. For new experiments use a stock Valve ARM64 control and vary one component at a time. Collect frame times and repeat matched cold and warm runs.
