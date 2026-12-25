# Perbandingan Kebijakan Auto Scaling AWS untuk LMS Moodle

Skrip dan data pendukung artikel "Perbandingan Konfigurasi Kebijakan Auto Scaling AWS terhadap
Kinerja, Skalabilitas, dan Efisiensi Biaya EC2 LMS Moodle".

## Lingkungan

- AWS Academy Learner Lab, region us-east-1
- Moodle 5.0.11 pada EC2 t3.medium, Auto Scaling Group 1-5 instance di belakang Application Load Balancer
- Amazon RDS MySQL 8.4 db.t3.medium dan Amazon EFS
- Apache JMeter 5.6.3 (non-GUI) pada EC2 t3.large
- Kebijakan: Simple (CPU > 70%, +1), Step (CPU >= 50%: +1; >= 70%: +2), Target Tracking (CPU 60%)

## Isi

| Berkas | Isi |
|---|---|
| `data/rekap.csv` | Satu baris per pengujian (27 baris) |
| `data/R*-permenit.csv` | Data per menit (CloudWatch dan JMeter) |
| `data/kuis_terkirim.csv` | Jumlah pengiriman jawaban kuis per pengujian |
| `skrip/moodle-uji.jmx` | Rencana uji JMeter |
| `skrip/run-test.sh`, `jalan-seri.sh` | Menjalankan pengujian |
| `skrip/reset-asg.py` | Mengembalikan ASG ke satu instance |
| `skrip/ambil-data.py`, `ringkas.py` | Mengambil dan meringkas hasil |
| `skrip/analisis.py` | Statistik deskriptif dan grafik eksplorasi |
| `skrip/uji_hipotesis.py` | Uji hipotesis |
| `skrip/analisis_tambahan.py` | Interval kepercayaan, sensitivitas, Holm, biaya, jumlah kuis |
| `skrip/gambar.py` | Gambar 4-7 pada artikel |

Skenario: S1/S4/S7 = Simple, S2/S5/S8 = Step, S3/S6/S9 = Target Tracking pada 100/500/1.000 pengguna.
Ramp-up 600 detik, durasi 1.800 detik, tiga ulangan.

## Menjalankan analisis

```bash
pip install numpy scipy pandas matplotlib
python3 skrip/uji_hipotesis.py data
python3 skrip/analisis_tambahan.py
python3 skrip/analisis.py
python3 skrip/gambar.py
```

## Mengulang pengujian

Isi alamat ALB dan kata sandi akun uji lewat properti JMeter (`-Jhost=...`, `-Jpassword=...`)
atau ganti `ALAMAT_ALB_ANDA` dan `GANTI_PASSWORD` di berkas `.jmx`. Akun uji `mhs0001`-`mhs1000`,
ID kursus, halaman, kuis, dan lokasi PDF perlu disesuaikan dengan instalasi Moodle Anda.
Skrip shell dan `ambil-data.py` mengasumsikan berkas berada di folder home pada instance penguji.

Think time pada `.jmx` diatur 10-20 detik sesuai protokol artikel. Nilai ini disesuaikan setelah pengujian,
karena salinan berkas yang tersimpan masih memakai nilai uji pendahuluan (3-10 detik).

## Keterangan data

- `biaya_usd`: biaya EC2 web server = jumlah instance InService per menit x 1/60 jam x USD 0,0416.
- `throughput_per_usd`: throughput **total** dibagi biaya. Cost-efficiency pada artikel memakai
  throughput **berhasil**: `throughput x (1 - error_pct/100) / biaya_usd`.
- `avg_ms`, `p90_ms`, `p95_ms`: response time dalam milidetik.
- R1-S2 adalah hasil pengulangan karena gangguan sesaat di luar perlakuan.
- R3-S7 awalnya tersimpan dengan nama R2-S9-target-1000 karena salah perintah.
- Pelaksanaan awal Simple Scaling dengan RDS db.t3.micro tidak disertakan.
