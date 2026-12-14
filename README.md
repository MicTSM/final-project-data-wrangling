# final-project-data-wrangling

Advanced Data Wrangling Final Project - ITS Data Science 2026/2027. An end-to-end reproducible data preparation pipeline covering data quality assessment, cleaning, transformation, integration, validation, and exploratory analysis.

> Status: Task A-C selesai. Task D (validasi), E (EDA), dan F (publikasi) menyusul.

## Tujuan Project (Project Objectives)

Menyiapkan dataset Hotel Booking Demand menjadi data yang bersih, terdokumentasi, dan bisa direproduksi, untuk menjawab tiga pertanyaan analitis:

1. **Q1 - Pembatalan:** karakteristik apa yang paling berhubungan dengan pembatalan booking (lead time, jenis deposit, segmen pasar, tipe pelanggan), dan apakah polanya berbeda antara City Hotel dan Resort Hotel?
2. **Q2 - Musim & harga:** bagaimana pola musiman jumlah booking dan ADR di setiap hotel sepanjang tahun, dan kapan puncaknya?
3. **Q3 - Pendapatan per segmen:** segmen pasar dan saluran distribusi mana yang memiliki estimasi pendapatan kamar terbesar (ADR x jumlah malam, hanya booking Check-Out)?

## Deskripsi Dataset (Dataset Description)

**Hotel Booking Demand** : data booking dua hotel di Portugal dengan tanggal kedatangan Juli 2015 - Agustus 2017.

| File | Isi | Ukuran |
|---|---|---|
| `data/raw/H1.csv` | Resort Hotel | 40.060 baris x 31 kolom |
| `data/raw/H2.csv` | City Hotel | 79.330 baris x 31 kolom |
| `data/raw/hotels.csv` | H1 + H2 + kolom `hotel` | 119.390 baris x 32 kolom |

Satu baris = satu booking. `hotels.csv` dipakai sebagai sumber tunggal setelah terbukti identik dengan gabungan H1 + H2 (Task A). File di `data/raw/` tidak pernah diubah.

## Struktur repository

```
final-project-data-wrangling/
├── data/
│   ├── raw/          H1.csv, H2.csv, hotels.csv (data asli)
│   ├── interim/      hotels_parsed_dates.csv, daily_summary.csv, tables/ (tabel agregat C3)
│   └── processed/    hotels_clean_transformed.csv (dataset akhir)
├── notebooks/
│   ├── 01_data_understanding.ipynb       Task A
│   ├── 02_quality_assessment.ipynb       Task B
│   ├── 03_cleaning_transformation.ipynb  Task C
│   └── 
├── src/
│   ├── validation.py       aturan validasi R1-R22, deteksi duplikat & outlier, indikator kualitas
│   ├── cleaning.py         fungsi cleaning C1-C2
│   └── transformation.py   fungsi transformasi, integrasi, sensitivity analysis C3-C5
├── reports/
│   ├── data_dictionary.csv
│   ├── quality_issue_log.csv
│   ├── quality_comparison.csv
│   ├── logs/          cleaning_log.csv, transformation_log.csv, integration_log.csv
│   ├── results/       sensitivity.csv
│   └── summaries/     data_quality_summary.md, methodological_decisions.md
└── figures/           grafik dari setiap task
```

## Cara Menjalankan / Reproducibility

1. Pasang library (versi yang dipakai):
   ```bash
   pip install pandas==3.0.3 numpy==2.4.6 matplotlib==3.11.0 jupyter
   ```
   Dikembangkan dengan Python 3.14.
2. Jalankan notebook di folder `notebooks/` **secara berurutan** dengan *Run All*: `01` -> `02` -> `03`.
   Notebook 02 membaca output notebook 01, dan notebook 03 membaca output notebook 01 dan 02.
3. Semua path relatif terhadap folder `notebooks/` (`../data`, `../reports`, `../figures`, `../src`), jadi tidak ada yang perlu diubah di komputer lain.

## Metodologi (Methodology)

### Task A - Data Understanding (`01_data_understanding.ipynb`)
- Memvalidasi bahwa H1 + H2 = `hotels.csv` setelah perbedaan struktur (spasi, nama kolom, `NULL`, tipe `Children`) ditangani.
- Menentukan unit observasi, tipe variabel, dan identifier (`agent`, `company`, `hotel`).
- Membuat `arrival_date` dan `status_date` (datetime, format eksplisit) dan disimpan ke `data/interim/hotels_parsed_dates.csv`.
- Menyusun data dictionary (memperbaiki kesalahan readme: kode negara ISO 3166-1 alpha-3, `reservation_status_date` bertipe teks tanggal).

### Task B - Data Quality Assessment (`02_quality_assessment.ipynb`)
- 7 kategori isu dan 22 aturan validasi; **34 isu** dicatat di `quality_issue_log.csv` (DQ01-DQ34), masing-masing dengan bukti, jumlah baris, dan keputusan.
- Membedakan error asli (mis. ADR -6,38 dan 5.400, booking tanpa tamu) dari nilai valid tapi tidak biasa (cont. 0 malam, ADR 0).
- Duplikat eksak 31.994 baris dan duplikat potensial 6.113; outlier ADR dinilai per hotel x tipe kamar (249).
- 5 indikator kualitas data mentah diringkas di `reports/summaries/data_quality_summary.md`.

### Task C - Cleaning & Transformation (`03_cleaning_transformation.ipynb`)
Kode setiap langkah ada di `src/cleaning.py` dan `src/transformation.py`; notebook memanggil fungsi.

- **C1 Missing data:** `country` kosong (488) - 4 strategi dibandingkan (hapus, modus, modus per kelompok, kategori `UNK`) ditambah eksperimen missingness terkontrol:  dipilih `UNK`, `children` (4) ,  median; `agent`/`company` kosong bermakna sehingga tidak diisi (diberi flag).
- **C2 Cleaning:** langkah-langkah: profile -> validate -> diagnose -> clean -> validate again -> document. Duplikat dipertahankan + flag, kode kategori diseragamkan, nilai mustahil menjadi NaN, 180 booking tanpa tamu dihapus, nilai tidak biasa diberi flag, konversi tipe data, fitur dasar (total malam, total tamu, revenue). Setiap tindakan dicatat di `reports/logs/cleaning_log.csv` dengan rujukan ke quality assesment Task B.
- **C3 Transformation:** fitur tanggal (`booking_date`, hari, nomor bulan, musim), `lead_time_group`, subset booking yang menginap dan membayar, agregasi (tingkat pembatalan, median ADR, revenue), pivot, dan ranking.
- **C4 Integration:** dua tabel turunan per hotel x tanggal kedatangan, `daily_demand` (permintaan) dan `daily_price` (harga), digabung menjadi `daily_summary` lalu ditempelkan ke setiap booking. Setiap merge divalidasi (`one_to_one` / `many_to_one`, jumlah baris, kunci unik).
- **C5 Sensitivity analysis:** membandingkan (1) duplikat dipertahankan vs dibuang dan (2) ADR = 0 tidak dihitung vs dihitung.
- **Dataset akhir:** hasil C2, C3, dan C4 digabung lewat `booking_id` dan disimpan di `data/processed/hotels_clean_transformed.csv`.

Semua keputusan beserta alternatif dan alasannya diringkas di `reports/summaries/methodological_decisions.md`.

## Temuan Utama (Key Findings)

**Kualitas data dan dataset akhir**
- Dataset akhir: 119.210 booking x 58 kolom (180 booking tanpa tamu dihapus; 26 kolom baru berupa flag dan fitur turunan).

**Indikator kualitas sebelum vs sesudah preprocessing (%)**

| Indikator | Sebelum | Sesudah |
|---|---|---|
| Completeness | 99,95 | 99,99 |
| Uniqueness | 73,20 | 73,17 |
| Validity | 99,84 | 100,00 |
| Consistency | 99,98 | 99,98 |
| Conformity | 99,38 | 99,63 |

Uniqueness tetap karena duplikat sengaja dipertahankan karena berpengaruh terhadap analisis.

**Q1 - Pembatalan** (`data/interim/tables/C3_cancel_rate.csv`)
- City Hotel lebih sering dibatalkan daripada Resort Hotel (41,8% vs 27,8%).
- Semakin jauh hari booking dibuat, semakin sering dibatalkan: di City Hotel dari 12,2% (lead time 0-7 hari) sampai 71,1% (> 365 hari); di Resort Hotel dari 6,5% sampai 46,6%.
- Booking Non Refund justru hampir selalu batal (City 99,8%, Resort 96,0%), berlawanan dengan dugaan awal; perlu dibahas sebagai keterbatasan data di Task E.

**Q2 - Musim & harga** (`data/interim/tables/C3_adr_monthly.csv`, `data/interim/daily_summary.csv`)
- Harga Resort Hotel sangat musiman: median ADR musim panas 148,6 vs musim dingin 50,0 (sekitar 3 kali). City Hotel lebih stabil (81,0 - 114,3).
- Di City Hotel harga harian ikut naik saat jumlah booking yang datang banyak (korelasi Spearman 0,42); di Resort Hotel hampir tidak ada hubungan harian (0,03), jadi harganya lebih ditentukan musim.

**Q3 - Pendapatan per segmen** (`data/interim/tables/C3_revenue_ranking.csv`)
- Online TA menyumbang 52,7% estimasi pendapatan kamar, diikuti Offline TA/TO (21,8%) dan Direct (15,8%).
- Menurut saluran distribusi, TA/TO menyumbang 80,0% pendapatan.

**Pengaruh preprocessing (C5)**
- Kesimpulan Q1 **sensitif** terhadap duplikat: tingkat pembatalan booking dengan lead time > 365 hari turun dari 67,7% menjadi 40,8% jika duplikat dibuang; City Hotel dari 41,8% menjadi 30,1%. Arah kesimpulan tetap sama.
- Kesimpulan Q2 **kuat**: median ADR hanya bergeser paling banyak 2 euro jika ADR = 0 ikut dihitung.

## Kontribusi Anggota (Member Contributions)

| Nama | NRP | Kontribusi |
|---|---|---|
| (diisi) | (diisi) | (diisi) |

## Pengungkapan Penggunaan AI (AI Disclosure)

Sesuai ketentuan pengungkapan alat bantu AI pada panduan proyek akhir, tim menggunakan asisten AI generatif secara terbatas dan terkendali pada bagian teknis berikut:
* Membantu menyusun kode validasi dataset, parsing tanggal, 22 aturan validasi, log isu kualitas
* Menyusun strategi eksperimen missingness terkontrol, membuat kode `cleaning_log` dan kode sesuai langka-langkah cleaning yang diminta.
* Mengusulkan desain integrasi (`daily_demand` + `daily_price`), dan sensitivity analysis serta menulis kode
* Penulisan dan penyusunan struktur kode modul validasi otomatis dan pipeline reproduktibilitas (`src/validation.py` bagian Task D dan `src/pipeline.py`).
* Pembuatan serta penyesuaian tata letak grafik `matplotlib` untuk visualisasi validasi, EDA, dan diagram alur.
* Penyusunan kerangka dan penyuntingan redaksi dokumentasi (`reports/final_report.md`, draf `README.md`, dan narasi `notebooks/05_kaggle_publication.ipynb`).

## Publikasi Kaggle (Kaggle Publication)

Link Kaggle Notebook: (ditambahkan setelah notebook dipublikasikan di Task F)
