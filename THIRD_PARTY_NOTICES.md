# Third-party review

The repository currently ships original project documentation and tooling. Upstream components remain external dependencies.

- FX Steam Launcher, DXMT and WMTR require review at their exact source locks. The FX-pinned DXMT tree differs in licensing from DXMT v0.80.
- Valve Proton includes separately licensed dependencies. Review Wine source and relinking obligations and the applicable notices for FEX, DXVK and VKD3D-Proton.
- JE and RF historical provenance is recorded in the local handoff. Audit any new artifact independently.
- Obtain SteamOS, Steam Runtime and games through their official channels. Record source, build recipe, architecture, digest, notices and redistribution rights per artifact before publication.

See [locked upstream references](manifests/upstreams.json).
