# final-project-data-wrangling

Final Project Mata Kuliah Teknik Sampling dan Data Wrangling, S1 Sains Data ITS (2026/2027). Repositori ini berisi pipeline persiapan data yang dapat direproduksi dari data mentah hingga validasi otomatis, analisis eksploratif, laporan akhir, dan publikasi Kaggle pada dataset Hotel Booking Demand.

![Alur kerja data wrangling Hotel Booking Demand](figures/workflow_diagram.png)

## Tujuan Proyek

Menyiapkan dataset Hotel Booking Demand menjadi data yang bersih, tervalidasi, dan dapat direproduksi untuk menjawab tiga pertanyaan analitis:

1. **Q1 - Pembatalan:** karakteristik apa yang paling berhubungan dengan pembatalan booking (lead time, jenis deposit, segmen pasar, tipe pelanggan), dan apakah polanya berbeda antara City Hotel dan Resort Hotel?
2. **Q2 - Musim dan harga:** bagaimana pola musiman jumlah booking menurut bulan kedatangan terjadwal dan ADR di setiap hotel sepanjang tahun, serta kapan puncaknya?
3. **Q3 - Pendapatan per segmen:** segmen pasar dan saluran distribusi mana yang menghasilkan estimasi pendapatan kamar terbesar (`adr x total_nights`, hanya booking Check-Out dengan ADR > 0)?

## Deskripsi Dataset

Dataset berasal dari publikasi Antonio, Almeida, dan Nunes (2019), "Hotel booking demand datasets" (*Data in Brief*, 22, 41-49), yang disediakan melalui repositori panduan mata kuliah S1 Sains Data ITS (https://github.com/neni1705/FinalProject_DataWrangling-DS-ITS). Data mencatat pemesanan dua hotel di Portugal dengan tanggal kedatangan Juli 2015 sampai Agustus 2017.

| File | Isi | Ukuran |
|---|---|---|
| `data/raw/H1.csv` | Resort Hotel (Algarve) | 40.060 baris x 31 kolom |
| `data/raw/H2.csv` | City Hotel (Lisbon) | 79.330 baris x 31 kolom |
| `data/raw/hotels.csv` | Gabungan H1 + H2 + kolom `hotel` | 119.390 baris x 32 kolom |

Satu baris mewakili satu booking. File `hotels.csv` dipakai sebagai sumber tunggal setelah terbukti identik dengan gabungan `H1.csv` dan `H2.csv` pada Task A. Seluruh file di `data/raw/` tidak pernah diubah.

## Struktur Repositori

```text
final-project-data-wrangling/
├── data/
│   ├── raw/            H1.csv, H2.csv, hotels.csv (data mentah, tidak diubah)
│   ├── interim/        hotels_parsed_dates.csv, daily_summary.csv, tables/ (tabel agregat C3)
│   └── processed/      hotels_clean_transformed.csv (dataset akhir: 119.210 x 58)
├── notebooks/
│   ├── 01_data_understanding.ipynb        Task A
│   ├── 02_quality_assessment.ipynb        Task B
│   ├── 03_cleaning_transformation.ipynb   Task C
│   ├── 04_validation_eda.ipynb            Task D dan E
│   └── 05_kaggle_publication.ipynb        Task F (self-contained, 7 bagian wajib Kaggle)
├── src/
│   ├── validation.py       aturan validasi R1-R22, duplikat, outlier, indikator kualitas, 6 cek PASS/FAIL
│   ├── cleaning.py         fungsi cleaning dan eksperimen missingness C1-C2
│   ├── transformation.py   fungsi transformasi, integrasi, dan sensitivity analysis C3-C5
│   └── pipeline.py         pipeline reproduktibilitas end-to-end dari data mentah (Task D)
├── reports/
│   ├── final_report.md     laporan akhir lengkap Task A-E
│   ├── data_dictionary.csv
│   ├── quality_issue_log.csv
│   ├── quality_comparison.csv
│   ├── logs/               cleaning_log.csv, transformation_log.csv, integration_log.csv
│   ├── results/            sensitivity.csv, validation_results.csv
│   └── summaries/          data_quality_summary.md, methodological_decisions.md
├── figures/                diagram alur dan grafik tiap task (A, B1-B9, C1.2, D1, E1-E5)
├── requirements.txt        daftar dependensi minimal
└── README.md
```

## Cara Menjalankan dan Reproduktibilitas

Seluruh skrip dan notebook menggunakan path relatif terhadap repositori, jadi tidak ada path yang perlu diubah di komputer lain (diuji pada Python 3.13 dan 3.14).

1. Pasang dependensi minimal dari akar repositori:
   ```bash
   pip install -r requirements.txt
   ```
2. Jalankan pipeline end-to-end dari `data/raw/hotels.csv` untuk mereproduksi dataset akhir, membandingkannya dengan file tersimpan, dan menjalankan 6 pemeriksaan validasi otomatis:
   ```bash
   python src/pipeline.py
   ```
3. Untuk menjalankan ulang seluruh analisis per tahap di Jupyter, buka folder `notebooks/` lalu jalankan secara berurutan dengan *Run All*:
   `01` -> `02` -> `03` -> `04` -> `05`.
   Notebook 02 membaca output notebook 01, notebook 03 membaca output 01 dan 02, notebook 04 memvalidasi dan menganalisis hasil notebook 03, sedangkan notebook 05 bersifat mandiri (self-contained) sehingga dapat dijalankan langsung di lokal maupun di Kaggle.

## Metodologi

### Task A - Data Understanding (`01_data_understanding.ipynb`)
- Memvalidasi bahwa `H1.csv + H2.csv = hotels.csv` setelah perbedaan struktur (spasi ekstra, nama kolom, `"NULL"`, tipe `Children`) ditangani.
- Menentukan unit observasi, tipe variabel, dan identifier (`agent`, `company`, `hotel`).
- Membuat kolom tanggal `arrival_date` dan `status_date` dengan format eksplisit (`%Y-%B-%d` dan `%Y-%m-%d`) lalu menyimpannya ke `data/interim/hotels_parsed_dates.csv`.
- Menyusun `reports/data_dictionary.csv` sekaligus memperbaiki kesalahan dokumentasi asli (kode negara ISO 3166-1 alpha-3, tipe `reservation_status_date` sebagai teks tanggal).

### Task B - Data Quality Assessment (`02_quality_assessment.ipynb`)
- Memeriksa 7 kategori isu dan 22 aturan validasi (`R1-R22`); 34 isu dicatat di `reports/quality_issue_log.csv` (`DQ01-DQ34`) lengkap dengan bukti, jumlah baris, dan keputusan.
- Membedakan error asli (ADR `-6,38` dan `5.400`, 180 booking tanpa tamu, 10 anak/9-10 bayi, 8 parkir) dari nilai valid tetapi tidak biasa (0 malam, ADR 0, grup besar, check-out lebih awal).
- Mencatat 31.994 duplikat eksak, 6.113 duplikat potensial, dan 249 outlier ADR (metode 3 x IQR per `hotel x reserved_room_type`).
- Meringkas 5 indikator kualitas data mentah di `reports/summaries/data_quality_summary.md`.

### Task C - Cleaning, Transformation, dan Integration (`03_cleaning_transformation.ipynb`)
Kode setiap operasi ditempatkan di `src/cleaning.py` dan `src/transformation.py` agar bisa dipakai ulang oleh notebook maupun pipeline.

- C1 Missing data: untuk `country` kosong (488 baris, 95,1% di Resort Hotel), 4 strategi dibandingkan (hapus baris, modus, modus per `hotel x market_segment`, dan kategori `UNK`) disertai eksperimen missingness terkontrol pada 4.999 data yang disembunyikan; kategori `UNK` dipilih karena akurasi imputasi modus di bawah 50% dan membiaskan tingkat pembatalan `PRT`. Untuk `children` (4 baris) diisi median (0), sedangkan `agent` dan `company` dibiarkan kosong dengan flag karena kekosongannya bermakna.
- C2 Cleaning: mengikuti alur profile -> validate -> diagnose -> clean -> validate again -> document. Duplikat eksak dan potensial dipertahankan dengan flag, kode kategori diseragamkan (`meal` `Undefined -> SC`, `country` `TMP -> TLS`, `market_segment`/`distribution_channel` `Undefined -> NaN`, `CN` diberi flag), nilai mustahil diubah ke `NaN`, 180 booking tanpa tamu dihapus, nilai tidak biasa diberi 6 flag, tipe data dikonversi, dan fitur dasar ditambahkan (`total_nights`, `total_guests`, `has_agent`, `has_company`, `room_changed`, `revenue`). Seluruh tindakan tercatat di `reports/logs/cleaning_log.csv`.
- C3 Transformation: menambah fitur tanggal (`booking_date`, hari, nomor bulan, musim), `lead_time_group`, subset `menginap` (Check-Out dengan ADR > 0 sebanyak 73.388 baris), agregasi Q1-Q3, pivot bulanan, dan ranking revenue.
- C4 Integration: menggabungkan `daily_demand` (1.586 hari) dan `daily_price` (1.578 hari) menjadi `data/interim/daily_summary.csv` lalu menempelkannya kembali ke dataset utama (`daily_checkout`, `daily_adr_median`). Setiap merge divalidasi (`one_to_one` dan `many_to_one`).
- C5 Sensitivity analysis: menguji pengaruh (1) duplikat dipertahankan vs dihapus dan (2) ADR = 0 dikecualikan vs disertakan (`reports/results/sensitivity.csv`).
- Dataset akhir: penggabungan C2, C3, dan C4 lewat `booking_id` disimpan di `data/processed/hotels_clean_transformed.csv` (119.210 baris x 58 kolom). Ringkasan seluruh keputusan dan alasannya tersedia di `reports/summaries/methodological_decisions.md`.

### Task D - Validation dan Reproducibility (`04_validation_eda.ipynb`, `src/pipeline.py`)
- Menjalankan 6 pemeriksaan otomatis PASS/FAIL (`V1-V6`) pada `src/validation.py` untuk kelengkapan 58 kolom akhir dan 7 kolom `daily_summary`, skema tipe data, nol pelanggaran 9 aturan wajib (`R1-R5`, `R15-R17`, `R22`), keunikan `booking_id` dan kunci harian, konsistensi 6 kelompok variabel turunan, serta integritas merge dan rekonsiliasi baris (`119.390 - 180 = 119.210`).
- Menyusun `src/pipeline.py` dan `requirements.txt` untuk membuktikan seluruh alur dari `data/raw/hotels.csv` menghasilkan output yang identik dengan file tersimpan dari Task C.

### Task E - Exploratory Data Analysis (`04_validation_eda.ipynb`)
- Menjawab Q1-Q3 melalui tabel ringkasan dan 5 grafik (`figures/E1` sampai `E5`), membahas dampak keputusan preprocessing berdasarkan `sensitivity.csv`, serta memetakan limitasi data dan potensi bias.

### Task F - Documentation dan Publication (`reports/final_report.md`, `05_kaggle_publication.ipynb`)
- Menyatukan seluruh alur dan bukti Task A-E di [reports/final_report.md](reports/final_report.md) serta menerbitkan notebook publik self-contained 7 bagian di Kaggle.

## Temuan Utama

### Kualitas data dan hasil validasi
- Dataset akhir berukuran 119.210 baris x 58 kolom (180 booking tanpa tamu dihapus; 26 kolom baru berupa flag, fitur turunan, dan hasil integrasi).
- Validasi otomatis (`reports/results/validation_results.csv`): **6/6 pemeriksaan PASS** (`V1` sampai `V6`).

Indikator kualitas sebelum vs sesudah preprocessing (`reports/quality_comparison.csv`, dalam %):

| Indikator | Sebelum | Sesudah | Perubahan |
|---|---:|---:|---:|
| Completeness | 99,95 | 99,99 | +0,04 |
| Uniqueness | 73,20 | 73,17 | -0,03 |
| Validity | 99,84 | 100,00 | +0,16 |
| Consistency | 99,98 | 99,98 | 0,00 |
| Conformity | 99,38 | 99,63 | +0,25 |

Uniqueness praktis tidak berubah karena 31.994 duplikat eksak sengaja dipertahankan dengan flag agar pengaruhnya terhadap kesimpulan tetap dapat diukur.

### Ringkasan Q1-Q3 dan sensitivitas
- **Q1 - Pembatalan** (`data/interim/tables/C3_cancel_rate.csv`, 119.210 booking): tingkat pembatalan total 37,08%, dengan City Hotel lebih tinggi dari Resort Hotel (41,79% vs 27,77%). Pembatalan meningkat seiring lead time (City: 12,2% pada 0-7 hari hingga 71,1% pada >365 hari; Resort: 6,5% hingga 46,6%). Booking `Non Refund` hampir selalu batal (City 99,8%, Resort 96,0%) dan erat kaitannya dengan blok kamar segmen `Groups` (68,9% vs 42,4%) serta perbedaan tajam pada `Offline TA/TO` (42,9% vs 15,2%) dan pelanggan `Contract` (48,1% vs 8,8%).
- **Q2 - Musim dan harga** (`data/interim/tables/C3_adr_monthly.csv`, `data/interim/daily_summary.csv`): setelah dinormalisasi per tahun aktif (karena 2015 hanya Juli-Desember dan 2017 hanya Januari-Agustus), volume booking City Hotel memuncak pada Mei (4.110,5 booking/bulan aktif) dengan median ADR relatif stabil (79,20-119,00 EUR; musim Winter 81,0 vs Summer 114,3 EUR) dan korelasi harian check-out terhadap ADR sebesar Spearman `r = 0,42`. Sebaliknya, harga Resort Hotel sangat musiman: median ADR melonjak dari 46,80 EUR (November; musim Winter 50,0 EUR) menjadi 180,42 EUR pada Agustus (musim Summer 148,6 EUR), sementara korelasi check-out harian terhadap ADR mendekati nol (`r = 0,03`) karena durasi menginap tamu Summer naik ke rata-rata 5,29 malam.
- **Q3 - Pendapatan per segmen** (`data/interim/tables/C3_revenue_ranking.csv`, 73.388 booking menginap): total estimasi pendapatan kamar mencapai 25,99 juta EUR (City Hotel 55,4%, Resort Hotel 44,6%). Segmen `Online TA` menyumbang 52,7% (13,71 juta EUR), diikuti `Offline TA/TO` (21,8%) dan `Direct` (15,8%), sehingga tiga besar mencakup 90,3%. Menurut saluran distribusi, `TA/TO` menguasai 80,0% (20,80 juta EUR).
- **Pengaruh preprocessing** (`reports/results/sensitivity.csv`): kesimpulan Q1 sensitif terhadap duplikat; jika duplikat dihapus, pembatalan lead time >365 hari turun dari 67,65% menjadi 40,78% dan City Hotel turun dari 41,79% menjadi 30,10%, meski arah polanya tetap sama. Kesimpulan Q2 dan peringkat Q3 stabil (ADR = 0 menggeser median ADR maksimal 2,00 EUR; `Online TA` tetap peringkat 1 di Q3).

## Anggota Kelompok dan Kontribusi

| Nama | NRP | Kontribusi |
|---|---|---|
| I Nyoman Tisna Satya Wijaya | 5052251042 | Task A-C: pemahaman data, validasi `H1 + H2 = hotels.csv`, audit kualitas (22 aturan, 34 isu), eksperimen missingness terkontrol, cleaning, transformasi, integrasi `daily_summary`, analisis sensitivitas, modul awal `src/` |
| Antonius Michael Yordanis Hartono | 5052251025 | Task D-F: validasi otomatis PASS/FAIL (`V1-V6`), pipeline reproduktibilitas (`src/pipeline.py`), `requirements.txt`, EDA Q1-Q3 dan grafik `E1-E5` (`04_validation_eda.ipynb`), laporan akhir (`reports/final_report.md`), penggabungan README, publikasi Kaggle (`05_kaggle_publication.ipynb`) |

## Pengungkapan Penggunaan AI (AI Disclosure)

Sesuai ketentuan pengungkapan alat bantu AI pada panduan proyek akhir, tim menggunakan asisten AI generatif secara terbatas pada pekerjaan teknis berikut:
- Membantu menyusun kode validasi dataset, parsing tanggal, 22 aturan validasi, dan log isu kualitas.
- Menyusun eksperimen missingness terkontrol, kode `cleaning_log`, serta implementasi langkah-langkah cleaning yang ditentukan tim.
- Membantu merancang kode integrasi (`daily_demand` + `daily_price`) dan analisis sensitivitas.
- Menulis struktur kode modul validasi otomatis dan pipeline reproduktibilitas (`src/validation.py` bagian Task D dan `src/pipeline.py`).
- Membuat dan menyesuaikan tata letak grafik `matplotlib` untuk visualisasi validasi, EDA, dan diagram alur.
- Membantu menyusun kerangka dan menyunting redaksi dokumentasi (`reports/final_report.md`, `README.md`, dan narasi `notebooks/05_kaggle_publication.ipynb`).

Seluruh keputusan metodologis, eksekusi kode, interpretasi temuan, dan verifikasi kesesuaian angka keluaran dilakukan dan diperiksa langsung oleh anggota tim.

## Publikasi Kaggle

- Tautan Kaggle Notebook: https://www.kaggle.com/code/mictsm/hotel-booking-demand-analysis
- File notebook di repositori: [notebooks/05_kaggle_publication.ipynb](notebooks/05_kaggle_publication.ipynb)
