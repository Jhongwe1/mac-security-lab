#!/usr/bin/env bash
# Create the Lima VM "dev": Ubuntu 26.04 arm64 on Apple's Virtualization.framework.
# Only ~/w/share is visible to the guest (no ~/.ssh, no gh token, no ~/Vault).
set -euo pipefail
mkdir -p "$HOME/w/share"
limactl create --name=dev --tty=false --vm-type=vz --cpus=8 --memory=12 --disk=200 --nested-virt \
  --mount-only "$HOME/w/share:w" template:ubuntu-26.04
limactl start dev
limactl shell dev -- bash -lc 'uname -m; nproc; free -g | sed -n 2p; ls -l /dev/kvm'
