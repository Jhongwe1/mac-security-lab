# mac-security-lab

A reproducible security-chip lab on one Apple Silicon MacBook Air (M5, 24 GB): SPDM 1.4 post-quantum baselines with DMTF spdm-emu and libspdm 4.0.0, OpenBMC spdmd builds, and the Caliptra emulators, all inside an arm64 Lima VM.

| Path | What |
|---|---|
| `bootstrap-mac.sh` | Host tools (Homebrew, Tamarin + Maude, OSS CAD Suite, Secretive, QEMU, LLVM). Re-runnable. |
| `lima/create-dev.sh` | The `dev` VM: Ubuntu 26.04 arm64, `vz`, nested virtualization, only `~/w/share` mounted. |
| `lima/vm-provision.sh` | Packages inside the VM (GCC 15, meson, Rust, cargo-nextest, tss2, tshark). |
| `baseline/run-baseline.sh` | SPDM 1.4 baseline: ML-DSA-87 + ML-KEM-1024 vs ECDSA P-384 + SECP384R1, fixed flow, pcap and timing. |
| `tools/spdm_pcap_sizes.py` | Message sizes from spdm-emu pcaps; `--logical` undoes CHUNK_SEND/CHUNK_GET. |
| `.github/workflows/spdm-pqc-baseline.yml` | Reruns the baseline on a GitHub `ubuntu-24.04-arm` runner and publishes the size tables. |
| `TOOLS.md` | Exact tool versions. |

## Baseline (2026-12-12, spdm-emu `198bb15`, libspdm 4.0.0)

Fixed flow: `--exe_conn DIGEST,CERT,CHAL,MEAS --meas_op ALL --exe_session KEY_EX` (spdm-emu's defaults add mutual authentication and two sessions). Logical message sizes, chunking undone:

| Message pair | ECDSA P-384 + SECP384R1 (B) | ML-DSA-87 + ML-KEM-1024 (B) |
|---|---:|---:|
| GET_CERTIFICATE / CERTIFICATE (3-cert chain) | 17 / 1,672 | 17 / 22,743 |
| CHALLENGE / CHALLENGE_AUTH | 45 / 239 | 45 / 4,769 |
| GET_MEASUREMENTS / MEASUREMENTS (all, signed) | 46 / 675 | 46 / 5,205 |
| KEY_EXCHANGE / KEY_EXCHANGE_RSP | 167 / 303 | 1,639 / 6,305 |
| FINISH (mutual auth) | 151 | 4,681 |
| Whole flow on the wire | 14,181 | 179,414 |

Every PQC response above needs CHUNK_GET with the default DataTransferSize; none of the P-384 ones do.

The CI job reproduces these on a GitHub `ubuntu-24.04-arm` runner (first run: 179,402 B and 14,192 B for the whole flow, within 12 bytes of the local numbers).

## Notes

- spdm-emu writes pcap files only for the MCTP and PCI_DOE transports, so sizes are captured with `--trans MCTP`.
- Most `bin/test_*` programs in a libspdm build are fuzzing harnesses that need an input file; libspdm's CI runs only `test_spdm_requester`, `test_spdm_responder`, `test_spdm_crypt`, `test_spdm_secured_message`, `test_spdm_transport`, `test_spdm_common` and `test_crypt` as unit tests.
- Homebrew 7 refuses third-party tap formulae until you `brew trust` them; Tamarin's tap needs `maude` and `libbuddy` trusted.

License: Apache-2.0.
