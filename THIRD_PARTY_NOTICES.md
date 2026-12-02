# Third-party review

The repository currently ships original project documentation and tooling. Upstream components remain external dependencies.

- FX Steam Launcher, DXMT and WMTR require review at their exact source locks. The FX-pinned DXMT tree differs in licensing from DXMT v0.80.
- Valve Proton includes separately licensed dependencies. Review Wine source and relinking obligations and the applicable notices for FEX, DXVK and VKD3D-Proton.
- JE and RF historical provenance is recorded in the local handoff. Audit any new artifact independently.
- Obtain SteamOS, Steam Runtime and games through their official channels. Record source, build recipe, architecture, digest, notices and redistribution rights per artifact before publication.

See [locked upstream references](manifests/upstreams.json).

The Phase 03 runner delegates to FX’s pinned build instructions. Build output stays local and includes no cleared redistribution grant. Review the precise FX, DXMT, Wine crt, LLVM and ELF artifacts before any distribution.

## Native DXMT investigation

- [FX 1.9.17](https://github.com/fxgl/steamac/blob/v1.9.17/LICENSE) provides the WMTR source, tests and overlay under the upstream repository terms. Keep the matching FX source and DXMT patch set in the provenance record.
- [The pinned DXMT revision](https://github.com/3Shain/dxmt/blob/e94c312f5c054263acf261cfa109edf13e757587/LICENSE) uses LGPL-2.1-or-later. Review exact PE inputs and notices, including [Wine 11.2](https://github.com/3Shain/wine/blob/wine-11.2/LICENSE) crt linkage and the pinned MinGW runtime.
- Private build artifacts support development verification. Distribution review still requires file-level source correspondence, dependency notices and applicable relinking terms.

The window probe uses the Zlib-licensed [DXVK test sample](https://github.com/doitsujin/dxvk-tests/tree/257d9e47c1e6092df1f5da4ab36367769cb13f35). The build artifact includes its license and source revision. The project patch adds bounded execution and result reporting for acceptance.

The internal Compatible overlay reuses the tested Wine Unix module under LGPL-2.1-or-later. Its local package includes Wine's license, the exact source identity and the backport. It depends on the separately installed JE tool and its FX DXMT overlay.

The FEX lab uses [MIT-licensed FEX source](https://github.com/StonkGuy/FEX/blob/87c57f0a5f2a0e87c6b994e9d91f72ac6d512ab8/LICENSE) and the verbatim upstream dispatcher change. The lab receipt lists dependency submodules. An artifact intended for redistribution needs the applicable dependency notices.
