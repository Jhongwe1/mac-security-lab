#!/usr/bin/env bash
# bootstrap-mac.sh: host tools for a security-chip lab on an Apple Silicon Mac. Re-runnable.
# Needs Homebrew (https://brew.sh); its installer asks for your password once.
set -euo pipefail
mkdir -p "$HOME/w"/{src,share,notes,offline,qemu,bin,lab,logs}
command -v brew >/dev/null || { echo "Install Homebrew first: https://brew.sh"; exit 1; }
export NONINTERACTIVE=1 HOMEBREW_NO_ENV_HINTS=1

brew install git-lfs ripgrep fd tmux coreutils wget cmake ninja meson pkg-config \
             openssl@3 uv go graphviz socat mdbook qemu llvm

# Tamarin and Maude come from the official tap. Homebrew 7 refuses formulae from
# third-party taps until you trust them, one by one (the error names the next one).
brew tap tamarin-prover/tap
brew trust --formula tamarin-prover/tap/maude || true
brew trust --formula tamarin-prover/tap/libbuddy || true
brew install tamarin-prover/tap/tamarin-prover

# Secure Enclave SSH keys for commit signing (create the key in the app, Touch ID)
brew install --cask secretive

# Lima: Homebrew's lima is fine; this lab used the official v2.3.1 tarball in ~/.local/opt
command -v limactl >/dev/null || brew install lima

# OSS CAD Suite (yosys, yosys-slang, SBY, Verilator, Icarus, cocotb), darwin-arm64 build
OCS_DATE=2026-12-10
if [ ! -x "$HOME/.local/opt/oss-cad-suite/bin/yosys" ]; then
  mkdir -p "$HOME/.local/opt" "$HOME/w/offline" && cd "$HOME/w/offline"
  f=oss-cad-suite-darwin-arm64-${OCS_DATE//-/}.tgz
  [ -f "$f" ] || curl -fLO "https://github.com/YosysHQ/oss-cad-suite-build/releases/download/$OCS_DATE/$f"
  tar -xzf "$f" -C "$HOME/.local/opt" && xattr -dr com.apple.quarantine "$HOME/.local/opt/oss-cad-suite"
fi

echo "versions:"
tamarin-prover --version | grep -m1 -oE 'tamarin-prover [0-9.]+'
"$(brew --prefix openssl@3)/bin/openssl" version
limactl --version
