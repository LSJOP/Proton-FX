# Build workflow

After Level 00, first compare the signed FX layer with the release metadata. If a matching Native payload is available, verify and reuse it. Otherwise use the pinned FX `host/dxmt/build.sh` optional targets `pe-arm64ec client-arm64 payload-arm64ec` in isolated BUILD. Verify the Wine crt, LLVM/MinGW and recursive component sources before building. Record all toolchain versions, input digests and output digests.

Build Valve ARM64 on Linux ARM64 with its pinned Proton SDK if a source build is required. Use independent build storage without access to game or production images. Verify PE hybrid metadata and exports, AArch64 ELF headers and NEEDED dependencies, then test WMTR against the matching signed FX Host Executor. GitHub CI initially checks repository structure and metadata. Runtime acceptance belongs to the local FX environment.
