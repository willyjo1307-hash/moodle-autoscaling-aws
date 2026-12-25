#!/usr/bin/env bash
# Pemakaian: bash ~/jalan-seri.sh R3 step   (3 skenario satu kebijakan: 100, 500, 1000 pengguna)
set -e
R=${1:?isi ulangan, mis. R3}; POL=${2:?simple|step|target}
case $POL in simple) S=(1 4 7);; step) S=(2 5 8);; target) S=(3 6 9);; *) echo "kebijakan salah"; exit 1;; esac
L=(100 500 1000)
for i in 0 1 2; do
  N="$R-S${S[$i]}-$POL-${L[$i]}"
  echo "===== $N ====="
  python3 ~/reset-asg.py "$POL"
  bash ~/run-test.sh "$N" "${L[$i]}" 600 1800
  sleep 180
  python3 ~/ambil-data.py "$N" "$POL"
done
python3 ~/reset-asg.py "$POL" 0
echo "SERI $R $POL SELESAI $(date -u '+%F %T') UTC"
