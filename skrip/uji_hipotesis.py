"""Pengujian hipotesis skripsi (jalankan setelah R3 lengkap).
Pemakaian: python3 uji_hipotesis.py [folder_data]
Folder berisi rekap.csv dan file *-permenit.csv untuk skenario 500 & 1000.
"""
import csv, glob, os, sys
import numpy as np
from scipy import stats

DIR = sys.argv[1] if len(sys.argv) > 1 else 'data'
ALPHA = 0.05
POL = ['simple', 'step', 'target']
rows = list(csv.DictReader(open(os.path.join(DIR, 'rekap.csv'))))


def sd_rt(name):
    """Simpangan baku (ms) response time rata-rata per menit pada fase beban penuh (menit ke-11 s.d. 30)."""
    f = os.path.join(DIR, f'{name}-permenit.csv')
    if not os.path.exists(f):
        return None
    v = [float(r['avg_ms']) for r in list(csv.DictReader(open(f)))[10:30] if r['avg_ms']]
    return float(np.std(v, ddof=1))


data = []
for r in rows:
    _, s, pol, load = r['skenario'].split('-')
    thr, err, cost = float(r['throughput']), float(r['error_pct']), float(r['biaya_usd'])
    data.append(dict(run=r['skenario'], pol=pol, load=int(load), avg=float(r['avg_ms']), err=err,
                     eff=thr * (1 - err / 100) / cost, lat=float(r['scaling_latency_detik'] or 'nan'),
                     sd=sd_rt(r['skenario'])))


def grp(load, key):
    return [[d[key] for d in data if d['load'] == load and d['pol'] == p and d[key] is not None] for p in POL]


def uji_beda(g):
    n = min(len(x) for x in g)
    normal = n >= 3 and all(stats.shapiro(x).pvalue > ALPHA for x in g)
    homogen = n >= 2 and stats.levene(*g).pvalue > ALPHA
    if normal and homogen:
        F, p = stats.f_oneway(*g)
        allv = np.concatenate(g); m = allv.mean()
        eta2 = sum(len(x) * (np.mean(x) - m) ** 2 for x in g) / ((allv - m) ** 2).sum()
        tk = stats.tukey_hsd(*g)
        pairs = {f'{POL[i]}-{POL[j]}': round(float(tk.pvalue[i, j]), 4) for i in range(3) for j in range(i + 1, 3)}
        return dict(uji='One-way ANOVA', stat=F, p=p, efek=f'eta²={eta2:.2f}', posthoc=pairs)
    H, p = stats.kruskal(*g)
    N = sum(len(x) for x in g)
    eps2 = H * (N + 1) / (N ** 2 - 1)
    return dict(uji='Kruskal-Wallis', stat=H, p=p, efek=f'epsilon²={eps2:.2f}', posthoc='-')


out = []
n_min = min(len(x) for x in grp(500, 'err'))
print(f'Jumlah ulangan per kelompok: {n_min}' + ('  (PERINGATAN: < 3, hasil hanya ilustrasi)' if n_min < 3 else ''))
for load in (500, 1000):
    print(f'\n===== Beban {load} pengguna =====')
    for hip, key, label in [('H1', 'avg', 'Average response time'), ('H1', 'sd', 'Fluktuasi response time per menit (SD, ms)'),
                            ('H3', 'err', 'Error rate (%)'), ('H2/3.7.5', 'eff', 'Cost-efficiency')]:
        g = grp(load, key)
        r = uji_beda(g)
        means = ', '.join(f'{p}={np.mean(x):.2f}' for p, x in zip(POL, g))
        print(f'[{hip}] {label}: {means}\n      {r["uji"]} stat={r["stat"]:.3f} p={r["p"]:.4f} {r["efek"]} posthoc={r["posthoc"]}')
        out.append([load, hip, label, means, r['uji'], round(r['stat'], 3), round(r['p'], 4), r['efek'], r['posthoc']])
    # H2: Step > Simple (uji-t Welch satu arah)
    st, si = grp(load, 'eff')[1], grp(load, 'eff')[0]
    t = stats.ttest_ind(st, si, equal_var=False, alternative='greater')
    print(f'[H2] Step > Simple (cost-efficiency): Welch t={t.statistic:.3f} p(satu arah)={t.pvalue:.4f}')
    out.append([load, 'H2', 'Cost-efficiency Step > Simple', '', 'Uji-t Welch satu arah', round(t.statistic, 3), round(t.pvalue, 4), '', ''])
    # H3: latency lebih tinggi -> error lebih tinggi (Spearman satu arah)
    lat = [d['lat'] for d in data if d['load'] == load]
    err = [d['err'] for d in data if d['load'] == load]
    rho = stats.spearmanr(lat, err, alternative='greater')
    print(f'[H3] Spearman scaling latency vs error rate (n={len(lat)}): rho={rho.statistic:.3f} p(satu arah)={rho.pvalue:.4f}')
    out.append([load, 'H3', 'Spearman latency vs error', f'n={len(lat)}', 'Spearman satu arah', round(rho.statistic, 3), round(rho.pvalue, 4), '', ''])

with open('hasil_uji_hipotesis.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['beban', 'hipotesis', 'variabel', 'rata-rata', 'uji', 'statistik', 'p', 'ukuran_efek', 'posthoc'])
    w.writerows(out)
print('\nTersimpan: hasil_uji_hipotesis.csv')
