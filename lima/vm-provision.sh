#!/usr/bin/env bash
# vm-provision.sh: packages for the Lima VM "dev" (Ubuntu 26.04 arm64). Re-runnable.
# Run inside the VM:  limactl shell dev -- bash -l ~/w/share/vm-provision.sh
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
echo "wireshark-common wireshark-common/install-setuid boolean false" | sudo debconf-set-selections
sudo apt-get update -q
sudo apt-get install -y -q --no-install-recommends \
  build-essential gcc g++ git git-lfs curl ca-certificates wget unzip xz-utils file jq ripgrep \
  cmake ninja-build meson pkg-config ccache \
  python3 python3-venv python3-pip pipx python3-mako python3-yaml python3-inflection python3-jsonschema \
  libssl-dev openssl clang lld llvm libclang-dev \
  libsystemd-dev systemd-dev libboost-dev libboost-context-dev libboost-coroutine-dev libboost-url-dev \
  nlohmann-json3-dev libgtest-dev libgmock-dev libfmt-dev libcli11-dev libi2c-dev \
  bc bison flex libelf-dev libncurses-dev dwarves rsync cpio kmod \
  qemu-system-arm qemu-utils \
  socat tcpdump tshark dbus dbus-user-session
# Rust (user-level) and cargo-nextest (Caliptra integration tests)
if ! command -v rustup >/dev/null; then
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal
fi
. "$HOME/.cargo/env"
command -v cargo-nextest >/dev/null || cargo install --locked cargo-nextest
pipx install b4 >/dev/null 2>&1 || true
echo "--- versions ---"
. /etc/os-release; echo "os: $PRETTY_NAME"; uname -r
gcc --version | head -1; clang --version | head -1; cmake --version | head -1
echo "meson $(meson --version)"; ninja --version | sed 's/^/ninja /'; openssl version
python3 --version; rustup --version 2>/dev/null | head -1; cargo --version; cargo nextest --version | head -1
echo PROVISION-DONE
