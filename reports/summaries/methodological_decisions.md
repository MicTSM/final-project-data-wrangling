# Keputusan Metodologis - Hotel Booking Demand

Ringkasan keputusan penting dari Task A sampai Task C. Setiap baris merujuk ke tempat buktinya; rincian per tindakan ada di log
(`quality_issue_log.csv`, serta `logs/cleaning_log.csv`, `logs/transformation_log.csv`, `logs/integration_log.csv`) dan tidak disalin ulang di sini.

## Sumber data dan struktur

| Keputusan | Alternatif | Alasan | Rujukan |
|---|---|---|---|
| `hotels.csv` dipakai sebagai sumber tunggal | menggabungkan H1 + H2 sendiri | H1 + H2 terbukti identik dengan `hotels.csv` setelah perbedaan spasi, nama kolom, `NULL`, dan tipe `Children` ditangani | Task A; DQ10, DQ31 |
| Tanggal dibuat sekali di Task A (`arrival_date`, `status_date`), format eksplisit `%Y-%B-%d` dan `%Y-%m-%d` | `format="mixed"` | Format campuran salah membaca `2015-07-01` sebagai 7 Januari | Task A; `hotels_parsed_dates.csv` |
| `booking_id` dibuat sebelum ada baris yang dihapus | tanpa kunci | Tidak ada primary key; setiap baris tetap bisa dilacak ke data mentah | DQ32, C2-4a |

## Missing data

| Keputusan | Alternatif | Alasan | Rujukan |
|---|---|---|---|
| `country` kosong (488) diisi kategori `UNK` | hapus baris, modus, modus per kelompok | Missing tidak acak (MAR, 95% di Resort Hotel); imputasi modus akurasinya < 50% pada eksperimen terkontrol dan membiaskan pembatalan PRT | C1.1-C1.3; DQ03; `figures/C1.2_strategi_missing.png` |
| `children` kosong (4) diisi median (0) | mean, hapus | Hanya 4 baris; median tahan nilai ekstrem dan tetap bilangan bulat | C1.4; DQ04 |
| `agent` / `company` kosong dibiarkan + flag `has_agent` / `has_company` | diisi | Kosong bermakna "tanpa agen / bukan booking perusahaan" (struktural) | C1.4, C2-4i; DQ01, DQ02 |

## Cleaning

| Keputusan | Alternatif | Alasan | Rujukan |
|---|---|---|---|
| Duplikat eksak (31.994) **dipertahankan + flag** | `drop_duplicates()` | Tanpa ID asli, baris identik bisa booking berbeda (pola Groups, Non Refund); efeknya diuji di C5 | C2-4b; DQ07, DQ08; C5 |
| Kode kategori diseragamkan: meal `Undefined` -> `SC`, `TMP` -> `TLS`, `CN` diberi flag, segmen/saluran `Undefined` -> NaN | dibiarkan | Kode berbeda untuk arti yang sama; `CN` ambigu sehingga tidak diubah | C2-4c; DQ05, DQ06, DQ11 |
| Nilai mustahil (ADR -6,38 dan 5.400, 10 anak, 9-10 bayi, 8 parkir) -> NaN | hapus baris, ganti nilai lain | Hampir pasti salah input dan nilai aslinya tidak diketahui; baris lain tetap berguna | C2-4e; DQ13, DQ15 |
| 180 booking tanpa tamu dihapus | dipertahankan | Booking tanpa orang tidak bermakna; efek ke tingkat pembatalan hampir nol (37,04% -> 37,08%) | C2-4e; DQ14 |
| Nilai valid tapi tidak biasa (0 malam, ADR 0, grup besar, outlier ADR, dll.) dipertahankan + flag | dihapus | Mungkin benar; flag memungkinkan analisis memilih | C2-4g; DQ16-DQ20, DQ29 |

## Transformasi dan integrasi

| Keputusan | Alternatif | Alasan | Rujukan |
|---|---|---|---|
| ADR diringkas dengan **median** | mean | ADR miring ke kanan dan outlier dipertahankan | C3-4 |
| Harga dan revenue hanya dari subset `menginap` (Check-Out, ADR > 0) | semua booking / termasuk ADR 0 | Booking batal dan ADR 0 bukan harga yang benar-benar dibayar; efek ADR 0 diuji di C5 (median bergeser maks. 2) | C3-3; C5 |
| Encoding dan scaling tidak dipakai | one-hot, min-max | Tidak ada model prediktif; analisis deskriptif butuh label dan satuan asli | C3 |
| Tabel turunan `daily_demand` + `daily_price` (per hotel x tanggal) diintegrasikan | tabel per agent / per country | Keduanya berhubungan langsung (grain sama) dan menjawab Q2: apakah harga naik saat hotel ramai | C4; `integration_log.csv` |
| Hasil tiap tahap disimpan di variabel (`hotels_clean`, `hotels_transform`, `hotels_integration`), lalu digabung lewat `booking_id` | menyimpan file CSV per tahap | Hanya dipakai di notebook 03, jadi tidak perlu disimpan; dataset akhir tetap divalidasi saat digabung | Penyusunan Dataset Akhir (notebook 03) |
| Kode cleaning dan transformasi ditulis sebagai fungsi di `src/cleaning.py` dan `src/transformation.py`; notebook memanggilnya | kode langsung di sel notebook | Bisa dipakai ulang; daftar kolom tetap ditulis di notebook dan dikirim sebagai argumen | `src/` |

## Sensitivity analysis (C5)

| Keputusan diuji | Efek | Kesimpulan |
|---|---|---|
| Duplikat dipertahankan vs dibuang | Pembatalan lead time > 365 hari 67,7% -> 40,8%; City Hotel 41,8% -> 30,1% | Q1 **sensitif**: arah sama, besarnya efek bergantung pada duplikat; dilaporkan di Task E |
| ADR = 0 tidak dihitung vs dihitung | Median ADR bergeser paling banyak 2 euro, pola musim tetap | Q2 **kuat** |

Rincian angka: `reports/results/sensitivity.csv`.
