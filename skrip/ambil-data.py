#!/usr/bin/env python3
"""Ambil data CloudWatch untuk satu skenario dan gabungkan dengan hasil JMeter.

Pemakaian : python3 ~/ambil-data.py NAMA_SKENARIO KEBIJAKAN
Contoh    : python3 ~/ambil-data.py R1-S1-simple-100 simple
KEBIJAKAN : simple | step | target

Output:
  - ringkasan di layar
  - satu baris di ~/hasil/rekap.csv (untuk Tabel BAB IV)
  - ~/hasil/NAMA-permenit.csv (data per menit untuk grafik)
"""
import csv, datetime as dt, math, os, sys, collections

REGION, ASG, RDS = "us-east-1", "moodle-asg", "moodle-db"
PRICE = 0.0416                      # USD per jam, t3.medium On-Demand us-east-1
THRESH = {"simple": 70.0, "step": 50.0, "target": 60.0}
HASIL = os.path.expanduser("~/hasil")


def pct(v, p):
    if not v:
        return 0
    v = sorted(v)
    return v[max(0, math.ceil(p / 100 * len(v)) - 1)]


def minute(ts):
    return ts.replace(second=0, microsecond=0)


def main():
    if len(sys.argv) < 3 or sys.argv[2].lower() not in THRESH:
        sys.exit("Pemakaian: python3 ~/ambil-data.py NAMA simple|step|target")
    name, pol = sys.argv[1], sys.argv[2].lower()
    import boto3

    rows = list(csv.DictReader(open(f"{HASIL}/{name}.jtl", newline="", encoding="utf-8")))
    if not rows:
        sys.exit("File .jtl kosong")
    t0 = min(int(r["timeStamp"]) for r in rows) / 1000
    t1 = max(int(r["timeStamp"]) + int(r["elapsed"]) for r in rows) / 1000
    utc = dt.timezone.utc
    start = minute(dt.datetime.fromtimestamp(t0, utc))
    end = minute(dt.datetime.fromtimestamp(t1, utc)) + dt.timedelta(minutes=1)

    # ---------- JMeter ----------
    el = [int(r["elapsed"]) for r in rows]
    err = sum(r["success"] != "true" for r in rows)
    jm = dict(samples=len(rows), avg_ms=round(sum(el) / len(el)), p90_ms=pct(el, 90),
              p95_ms=pct(el, 95), throughput=round(len(rows) / (t1 - t0), 2),
              error_pct=round(100 * err / len(rows), 2))
    per_min = collections.defaultdict(lambda: [0, 0, 0])   # n, sum_ms, err
    for r in rows:
        m = minute(dt.datetime.fromtimestamp(int(r["timeStamp"]) / 1000, utc))
        b = per_min[m]
        b[0] += 1; b[1] += int(r["elapsed"]); b[2] += r["success"] != "true"

    # ---------- CloudWatch ----------
    cw = boto3.client("cloudwatch", region_name=REGION)

    def q(i, ns, metric, dims, stat):
        return {"Id": i, "ReturnData": True, "MetricStat": {"Period": 60, "Stat": stat, "Metric": {
            "Namespace": ns, "MetricName": metric,
            "Dimensions": [{"Name": k, "Value": v} for k, v in dims.items()]}}}

    queries = [q("cpu", "AWS/EC2", "CPUUtilization", {"AutoScalingGroupName": ASG}, "Average"),
               q("cpumax", "AWS/EC2", "CPUUtilization", {"AutoScalingGroupName": ASG}, "Maximum"),
               q("inst", "AWS/AutoScaling", "GroupInServiceInstances", {"AutoScalingGroupName": ASG}, "Average"),
               q("desired", "AWS/AutoScaling", "GroupDesiredCapacity", {"AutoScalingGroupName": ASG}, "Average"),
               q("rds", "AWS/RDS", "CPUUtilization", {"DBInstanceIdentifier": RDS}, "Maximum")]
    series, token = {x["Id"]: {} for x in queries}, None
    while True:
        kw = dict(MetricDataQueries=queries, StartTime=start, EndTime=end, ScanBy="TimestampAscending")
        if token:
            kw["NextToken"] = token
        res = cw.get_metric_data(**kw)
        for r in res["MetricDataResults"]:
            series[r["Id"]].update({minute(t): v for t, v in zip(r["Timestamps"], r["Values"])})
        token = res.get("NextToken")
        if not token:
            break

    minutes, m = [], start
    while m < end:
        minutes.append(m); m += dt.timedelta(minutes=1)

    inst, last = [], None
    for m in minutes:                      # isi menit kosong dengan nilai terakhir
        v = series["inst"].get(m, last)
        last = v if v is not None else last
        inst.append(v if v is not None else 1.0)
    cpu = [series["cpu"][m] for m in minutes if m in series["cpu"]]
    cost = sum(n / 60 * PRICE for n in inst)

    # ---------- Scaling latency ----------
    th = THRESH[pol]
    breach = next((m for m in minutes if series["cpu"].get(m, 0) >= th), None)
    base = inst[0] if inst else 1
    first_up = next((m for m, n in zip(minutes, inst) if n >= base + 0.5), None)
    launch = ready = None
    try:
        asc = boto3.client("autoscaling", region_name=REGION)
        acts = asc.describe_scaling_activities(AutoScalingGroupName=ASG, MaxRecords=100)["Activities"]
        acts = [a for a in acts if "Launching" in a["Description"] and start <= a["StartTime"] <= end]
        acts.sort(key=lambda a: a["StartTime"])
        if acts:
            launch = acts[0]["StartTime"]
            ready = acts[0].get("EndTime")
    except Exception as e:                  # izin LabRole bisa berbeda; tidak fatal
        print("  (riwayat aktivitas ASG tidak terbaca:", type(e).__name__, ")")

    def secs(a, b):
        return round((a - b).total_seconds()) if a and b else ""

    out = dict(skenario=name, kebijakan=pol, mulai_utc=start.strftime("%F %T"),
               selesai_utc=end.strftime("%F %T"), **jm,
               cpu_rata2=round(sum(cpu) / len(cpu), 1) if cpu else "",
               cpu_puncak=round(max(cpu), 1) if cpu else "",
               cpu_max_instance=round(max(series["cpumax"].values()), 1) if series["cpumax"] else "",
               instance_rata2=round(sum(inst) / len(inst), 2), instance_maks=round(max(inst)),
               biaya_usd=round(cost, 4),
               throughput_per_usd=round(jm["throughput"] / cost, 1) if cost else "",
               cpu_lewat_ambang_utc=breach.strftime("%T") if breach else "",
               reaksi_detik=secs(launch, breach), scaling_latency_detik=secs(ready, breach),
               instance_naik_utc=first_up.strftime("%T") if first_up else "",
               rds_cpu_puncak=round(max(series["rds"].values()), 1) if series["rds"] else "")

    os.makedirs(HASIL, exist_ok=True)
    rek = f"{HASIL}/rekap.csv"
    new = not os.path.exists(rek)
    with open(rek, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out))
        if new:
            w.writeheader()
        w.writerow(out)
    with open(f"{HASIL}/{name}-permenit.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["menit_utc", "cpu_rata2", "cpu_maks", "instance_inservice", "desired",
                    "rds_cpu_maks", "request", "avg_ms", "error"])
        for m, n in zip(minutes, inst):
            b = per_min.get(m, [0, 0, 0])
            w.writerow([m.strftime("%T"), round(series["cpu"].get(m, 0), 1),
                        round(series["cpumax"].get(m, 0), 1), n,
                        series["desired"].get(m, ""), round(series["rds"].get(m, 0), 1),
                        b[0], round(b[1] / b[0]) if b[0] else "", b[2]])

    print(f"\n=== DATA SKENARIO {name} ({pol}) ===")
    for k, v in out.items():
        print(f"  {k:<22}: {v}")
    print(f"\nTersimpan: {rek} dan {HASIL}/{name}-permenit.csv")


if __name__ == "__main__":
    main()
