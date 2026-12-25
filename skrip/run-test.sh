#!/usr/bin/env bash
# Pemakaian: bash run-test.sh NAMA JUMLAH_PENGGUNA RAMPUP_DETIK DURASI_DETIK
# Contoh   : bash run-test.sh smoke 5 10 180
set -e
NAMA=${1:?isi nama pengujian}; T=${2:-5}; R=${3:-30}; D=${4:-180}
JM=~/apache-jmeter-5.6.3/bin/jmeter
mkdir -p ~/hasil
rm -rf ~/hasil/"$NAMA"-report ~/hasil/"$NAMA".jtl
echo "MULAI   $NAMA | $T pengguna | ramp-up ${R}s | durasi ${D}s | $(date -u '+%F %T') UTC"
JVM_ARGS="${JVM_ARGS:--Xms1g -Xmx2g}" "$JM" -n -t ~/moodle-uji.jmx \
  -Jthreads="$T" -Jrampup="$R" -Jduration="$D" \
  -Jjmeter.save.saveservice.subresults=false \
  -l ~/hasil/"$NAMA".jtl -j ~/hasil/"$NAMA".log -e -o ~/hasil/"$NAMA"-report
echo "SELESAI $NAMA | $(date -u '+%F %T') UTC"
python3 ~/ringkas.py ~/hasil/"$NAMA".jtl
