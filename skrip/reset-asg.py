#!/usr/bin/env python3
"""Kembalikan moodle-asg ke 1 instance sehat sebelum skenario berikutnya.
Pemakaian: python3 ~/reset-asg.py KEBIJAKAN [JEDA_DETIK]
KEBIJAKAN: simple | step | target (dicek hanya kebijakan ini yang aktif)
"""
import sys, time, boto3
REGION, ASG = "us-east-1", "moodle-asg"
KEY = {"simple": "simple", "step": "step", "target": "target"}
pol = sys.argv[1].lower() if len(sys.argv) > 1 else ""
jeda = int(sys.argv[2]) if len(sys.argv) > 2 else 300
if pol not in KEY:
    sys.exit("Pemakaian: python3 ~/reset-asg.py simple|step|target [jeda_detik]")
asg = boto3.client("autoscaling", region_name=REGION)
elb = boto3.client("elbv2", region_name=REGION)

aktif = [p["PolicyName"] for p in asg.describe_policies(AutoScalingGroupName=ASG)["ScalingPolicies"] if p.get("Enabled", True)]
print("Kebijakan aktif:", ", ".join(aktif) or "(tidak ada)")
if not aktif or any(KEY[pol] not in n.lower() for n in aktif):
    sys.exit(f"STOP: yang aktif harus hanya kebijakan '{pol}'. Atur dulu di tab Automatic scaling.")

g = asg.describe_auto_scaling_groups(AutoScalingGroupNames=[ASG])["AutoScalingGroups"][0]
if g["DesiredCapacity"] != 1:
    asg.set_desired_capacity(AutoScalingGroupName=ASG, DesiredCapacity=1, HonorCooldown=False)
    print("Desired diset ke 1")
t0 = time.time()
while True:
    g = asg.describe_auto_scaling_groups(AutoScalingGroupNames=[ASG])["AutoScalingGroups"][0]
    ins = g["Instances"]
    ok_asg = g["DesiredCapacity"] == 1 and len(ins) == 1 and ins[0]["LifecycleState"] == "InService" and ins[0]["HealthStatus"] == "Healthy"
    states = []
    for tg in g.get("TargetGroupARNs", []):
        states += [t["TargetHealth"]["State"] for t in elb.describe_target_health(TargetGroupArn=tg)["TargetHealthDescriptions"]]
    ok_tg = states == ["healthy"]
    print(f"  {time.strftime('%H:%M:%S')} instance={[i['LifecycleState'] for i in ins]} target={states}", flush=True)
    if ok_asg and ok_tg:
        break
    if time.time() - t0 > 1800:
        sys.exit("STOP: lebih dari 30 menit belum kembali ke 1 instance sehat, cek console.")
    time.sleep(30)
print(f"1 instance sehat. Stabilisasi {jeda} detik...", flush=True)
time.sleep(jeda)
print("SIAP", time.strftime('%F %T'))
