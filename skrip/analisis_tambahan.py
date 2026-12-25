"""Analisis tambahan pada artikel: interval kepercayaan, sensitivitas terhadap ulangan,
koreksi Holm, biaya per 1.000 permintaan berhasil, dan jumlah kuis terkirim.
Jalankan dari folder utama, setelah uji_hipotesis.py:
    python3 skrip/analisis_tambahan.py
"""
import pandas as pd
from scipy import stats

d = pd.read_csv('data/rekap.csv')
d['rep'] = d.skenario.str[:2]
d['beban'] = d.skenario.str.split('-').str[-1].astype(int)
d['ok'] = d.samples * (1 - d.error_pct / 100)
POL = ['simple', 'step', 'target']

print('== Interval kepercayaan 95% error rate (t, df=2) ==')
for (b, p), x in d.groupby(['beban', 'kebijakan']):
    if b == 100:
        continue
    m, h = x.error_pct.mean(), stats.t.ppf(0.975, 2) * x.error_pct.sem()
    print(f'{b:>5} {p:<7} {m:6.2f}  [{max(m - h, 0):.1f} ; {m + h:.1f}]')

print('\n== Sensitivitas error rate terhadap ulangan ==')
for b in (500, 1000):
    s = d[d.beban == b]
    Y = s.pivot(index='rep', columns='kebijakan', values='error_pct')[POL].values
    gm = Y.mean()
    ssp = 3 * ((Y.mean(0) - gm) ** 2).sum()
    ssr = 3 * ((Y.mean(1) - gm) ** 2).sum()
    sse = ((Y - gm) ** 2).sum() - ssp - ssr
    F = (ssp / 2) / (sse / 4)
    print(f'{b}: ANOVA blok F(2,4)={F:.2f} p={stats.f.sf(F, 2, 4):.3f}; '
          f'Friedman p={stats.friedmanchisquare(*Y.T).pvalue:.3f}')
    for buang in ('R1', 'R2', 'R3'):
        x = s[s.rep != buang]
        g = [x[x.kebijakan == p].error_pct.values for p in POL]
        print(f'      tanpa {buang}: rata-rata {[round(float(v.mean()), 2) for v in g]} p={stats.f_oneway(*g).pvalue:.3f}')

print('\n== Koreksi Holm per hipotesis ==')
h = pd.read_csv('hasil_uji_hipotesis.csv')
h['hip'] = h.hipotesis.str[:2]
h.loc[h.variabel == 'Cost-efficiency', 'hip'] = 'H2'
for nama, x in h.groupby('hip'):
    x = x.sort_values('p')
    maks = 0
    for i, (_, r) in enumerate(x.iterrows()):
        maks = max(maks, min(1, (len(x) - i) * r.p))
        print(f'{nama} {r.beban:>5} {r.variabel:<45} p={r.p:.4f} Holm={maks:.4f}')

print('\n== Biaya per 1.000 permintaan berhasil (USD) ==')
TETAP = (0.068 + 0.0225) * 0.5  # RDS db.t3.medium + ALB per jam, selama 30 menit
d['ec2'] = d.biaya_usd / d.ok * 1000
d['ec2_rds_alb'] = (d.biaya_usd + TETAP) / d.ok * 1000
print(d.groupby(['beban', 'kebijakan'])[['ec2', 'ec2_rds_alb']].mean().round(4))

print('\n== Jumlah kuis berhasil dikirim ==')
q = pd.read_csv('data/kuis_terkirim.csv')
q['beban'] = q.skenario.str.split('-').str[-1].astype(int)
q['kebijakan'] = q.skenario.str.split('-').str[2]
print(q.groupby(['beban', 'kebijakan']).kuis_berhasil.mean().round(0))
print('Total 27 pengujian:', q.kuis_berhasil.sum())
