# Tool versions (2026-12-12)

## macOS host

| Tool | Version | Install |
|---|---|---|
| macOS | 27.3 (beta/seed), Apple M5, 24 GB | — |
| Homebrew | 7.0.21 | brew.sh |
| Tamarin / Maude | 1.12.0 / 3.5.1 | `tamarin-prover/tap` (needs `brew trust`) |
| OpenSSL | 3.5.10 | brew `openssl@3` |
| QEMU / LLVM | 11.1.4 / 23.1.7 | brew |
| cmake / ninja / meson | 4.5.1 / 1.13.2 / 1.12.1 | brew |
| Lima | 2.3.1 | official tarball |
| OSS CAD Suite | 2026-12-10: yosys 0.71+230, verilator 5.055, iverilog 14.0, SBY v0.71-7, cocotb 2.1.0.dev0 | official tarball |
| Secretive | 4.1.0 | brew cask |

## Lima VM `dev`

| Tool | Version |
|---|---|
| OS | Ubuntu 26.04.1 LTS, kernel 7.0.0-44, aarch64, `/dev/kvm` available |
| Compilers | GCC 15.2.0, clang 21.1.8 |
| Build | cmake 4.2.3, meson 1.10.1, ninja 1.13.2 |
| Other | OpenSSL 3.5.5, Python 3.14.4, Rust 1.100.1, cargo-nextest 0.9.152, libtss2 4.1.3 |
