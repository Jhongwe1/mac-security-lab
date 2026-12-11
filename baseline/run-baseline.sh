#!/usr/bin/env bash
# SPDM 1.4 baseline: ML-DSA-87 + ML-KEM-1024 vs ECDSA P-384 + SECP384R1 with DMTF spdm-emu.
# usage: run-baseline.sh <spdm-emu Debug bin dir> <spdm-emu Release bin dir> <out dir> [runs]
#  sizes: Debug build, MCTP transport (spdm-emu writes pcap only for MCTP and PCI_DOE)
#  timing: Release build, TCP and MCTP, N runs each
set -uo pipefail
DBG=$1; REL=$2; OUT=$3; RUNS=${4:-10}
mkdir -p "$OUT"
FLOW="--exe_conn DIGEST,CERT,CHAL,MEAS --meas_op ALL --exe_session KEY_EX"
PQ="--ver 1.4 --pqc_asym ML_DSA_87 --req_pqc_asym ML_DSA_87 --kem ML_KEM_1024 --asym NONE --req_asym NONE --dhe NONE"
CL="--ver 1.4 --pqc_asym NONE --req_pqc_asym NONE --kem NONE --asym ECDSA_P384 --req_asym ECDSA_P384 --dhe SECP_384_R1"
one(){ # bindir trans name pcap(0/1)
  local bin=$1 trans=$2 name=$3 pcap=$4 algs extra="" rp="" qp=""
  if [ "$name" = pqc14 ]; then algs=$PQ; extra="--pqc_first TRUE"; else algs=$CL; fi
  [ "$pcap" = 1 ] && rp="--pcap $OUT/rsp-$name.pcap" && qp="--pcap $OUT/req-$name.pcap"
  ( cd "$bin" && ./spdm_responder_emu --trans $trans $algs $extra $rp > "$OUT/rsp-$name-$trans.log" 2>&1 ) & local rpid=$!
  sleep 0.8
  local t0 t1 rc; t0=$(date +%s%N)
  ( cd "$bin" && timeout 600 ./spdm_requester_emu --trans $trans $algs $FLOW $qp > "$OUT/req-$name-$trans.log" 2>&1 ); rc=$?
  t1=$(date +%s%N); wait $rpid 2>/dev/null
  echo "$name $trans rc=$rc ms=$(( (t1-t0)/1000000 ))"
}
one "$DBG" MCTP pqc14 1; one "$DBG" MCTP p384 1
for trans in TCP MCTP; do for name in pqc14 p384; do for i in $(seq 1 "$RUNS"); do one "$REL" $trans $name 0; done; done; done | tee "$OUT/timing.txt"
awk '{split($4,a,"="); k=$1" "$2; n[k]++; s[k]+=a[2]} END{for(k in n) printf "%-12s runs=%d mean_ms=%.0f\n", k, n[k], s[k]/n[k]}' "$OUT/timing.txt" | sort
