#!/usr/bin/env python3
"""Ringkasan hasil JMeter (.jtl CSV): per langkah dan total."""
import csv, sys, collections, math

def pct(v, p):
    if not v: return 0
    v = sorted(v); k = max(0, math.ceil(p / 100 * len(v)) - 1)
    return v[k]

rows = list(csv.DictReader(open(sys.argv[1], newline="", encoding="utf-8")))
if not rows:
    sys.exit("File hasil kosong.")
by = collections.OrderedDict()
for r in rows:
    by.setdefault(r["label"], []).append(r)

def line(name, rs):
    el = [int(r["elapsed"]) for r in rs]
    err = sum(r["success"] != "true" for r in rs)
    return f"{name[:24]:<24}{len(rs):>8}{sum(el)/len(el):>9.0f}{pct(el,90):>9}{pct(el,95):>9}{100*err/len(rs):>8.2f}%"

print(f"{'Langkah':<24}{'Jumlah':>8}{'Avg ms':>9}{'P90 ms':>9}{'P95 ms':>9}{'Error':>9}")
print("-" * 68)
for k in sorted(by):
    print(line(k, by[k]))
print("-" * 68)
print(line("TOTAL", rows))
t0 = min(int(r["timeStamp"]) for r in rows)
t1 = max(int(r["timeStamp"]) + int(r["elapsed"]) for r in rows)
print(f"Throughput: {len(rows) / ((t1 - t0) / 1000):.2f} req/detik selama {(t1 - t0) / 1000:.0f} detik")
fails = collections.Counter(
    f'{r["label"]} | {r["responseCode"]} | {(r.get("failureMessage") or r["responseMessage"])[:80]}'
    for r in rows if r["success"] != "true")
if fails:
    print("\nError terbanyak:")
    for m, c in fails.most_common(8):
        print(f"  {c:>5}x  {m}")
