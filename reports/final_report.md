# Laporan Akhir Proyek Data Wrangling: Hotel Booking Demand

Mata kuliah: Teknik Sampling dan Data Wrangling, S1 Sains Data, Institut Teknologi Sepuluh Nopember (ITS)
Repositori GitHub: https://github.com/MicTSM/final-project-data-wrangling
Publikasi Kaggle Notebook: https://www.kaggle.com/code/mictsm/hotel-booking-demand-analysis

Anggota kelompok dan pembagian kontribusi:

| Nama | NRP | Pembagian Kontribusi |
|---|---|---|
| I Nyoman Tisna Satya Wijaya | 5052251042 | Task A-C: pemahaman data, validasi `H1 + H2 = hotels.csv`, audit kualitas (22 aturan, 34 isu), eksperimen missingness terkontrol, cleaning, transformasi, integrasi `daily_summary`, analisis sensitivitas, dan modul awal `src/` |
| Antonius Michael Yordanis Hartono | 5052251025 | Task D-F: validasi otomatis PASS/FAIL (`V1-V6`), pipeline reproduktibilitas (`src/pipeline.py`), `requirements.txt`, EDA Q1-Q3 dan grafik `E1-E5` (`04_validation_eda.ipynb`), laporan akhir (`reports/final_report.md`), penggabungan README, dan publikasi Kaggle (`05_kaggle_publication.ipynb`) |

## 1. Ringkasan Eksekutif

Proyek ini membangun alur persiapan data yang dapat direproduksi pada dataset Hotel Booking Demand (119.390 baris dan 32 kolom mentah) untuk menjawab tiga pertanyaan bisnis tentang pembatalan pemesanan (Q1), pola musiman volume dan tarif harian rata-rata atau ADR (Q2), serta kontribusi estimasi pendapatan kamar per segmen pasar dan saluran distribusi (Q3).

Audit kualitas awal mencatat 34 isu pada 7 kategori serta 22 aturan validasi (`R1-R22`). Setelah penanganan missing data berbasis eksperimen terkontrol, standardisasi kategori, koreksi nilai mustahil, penghapusan 180 pemesanan tanpa tamu, penambahan fitur turunan, dan integrasi tabel agregat harian `daily_summary` (1.586 baris), dataset akhir tersusun dalam ukuran 119.210 baris dan 58 kolom. Validasi otomatis pada Task D lulus penuh (6 dari 6 pemeriksaan berstatus `PASS`), dengan indikator Validity naik dari 99,84% menjadi 100,00%, Completeness naik dari 99,95% menjadi 99,99%, dan Conformity naik dari 99,38% menjadi 99,63%.

Tiga temuan utama dari analisis eksploratif adalah sebagai berikut.
1. Tingkat pembatalan keseluruhan mencapai 37,08% (City Hotel 41,79%, Resort Hotel 27,77%) dan paling erat kaitannya dengan jenis deposit `Non Refund` (99,8% di City Hotel, 96,0% di Resort Hotel), lead time panjang, serta segmen `Groups`. Uji sensitivitas menunjukkan besaran tingkat pembatalan turun cukup tajam apabila 31.994 duplikat eksak dihapus, meski arah polanya tetap sama.
2. Musiman volume booking dan harga tidak bergerak seragam di kedua hotel. Volume booking City Hotel memuncak pada Mei (4.110,5 booking per bulan aktif) dengan median ADR relatif stabil di kisaran 79,20 sampai 119,00 EUR dan korelasi harian check-out terhadap ADR sebesar r = 0,42. Sebaliknya, median ADR Resort Hotel melonjak dari 46,80 EUR pada November menjadi 180,42 EUR pada Agustus, sementara korelasi harian check-out terhadap ADR mendekati nol (r = 0,03) karena tamu musim panas menginap lebih lama (rata-rata 5,29 malam pada Summer vs 3,00 malam pada Winter).
3. Dari 73.388 booking yang benar-benar menginap dan membayar (Check-Out dengan ADR > 0), estimasi total pendapatan kamar mencapai 25,99 juta EUR (City Hotel 55,4%, Resort Hotel 44,6%). Segmen `Online TA` menyumbang 52,7% (13,71 juta EUR), tiga segmen teratas (`Online TA`, `Offline TA/TO`, `Direct`) mencakup 90,3%, dan saluran `TA/TO` menguasai 80,0% (20,80 juta EUR).

## 2. Latar Belakang, Sumber Dataset, dan Pertanyaan Analitis (Task A)

Dataset berasal dari studi Antonio, Almeida, dan Nunes (2019), "Hotel booking demand datasets" (*Data in Brief*, 22, 41-49), yang disediakan melalui repositori panduan mata kuliah S1 Sains Data ITS. Sumber mentah memuat tiga file: `H1.csv` (40.060 baris dan 31 kolom untuk Resort Hotel di Algarve), `H2.csv` (79.330 baris dan 31 kolom untuk City Hotel di Lisbon), serta `hotels.csv` (119.390 baris dan 32 kolom).

Pemeriksaan pada `notebooks/01_data_understanding.ipynb` membuktikan bahwa `H1.csv` dan `H2.csv` identik sepenuhnya dengan `hotels.csv` setelah perbedaan penamaan kolom (CamelCase vs snake_case), spasi tambahan pada kolom teks, penanda string `"NULL"`, dan tipe kolom `Children` diselaraskan. Karena itu, `hotels.csv` ditetapkan sebagai sumber tunggal agar tidak terjadi duplikasi pekerjaan.

Setiap baris merepresentasikan satu catatan reservasi hotel dengan tanggal kedatangan terjadwal (`arrival_date`) antara 1 Juli 2015 sampai 31 Agustus 2017. Dua tahun tidak mencakup 12 bulan penuh: 2015 hanya memuat Juli sampai Desember, sedangkan 2017 hanya memuat Januari sampai Agustus. Parsing tanggal dilakukan secara eksplisit pada Task A menggunakan format `%Y-%B-%d` untuk `arrival_date` dan `%Y-%m-%d` untuk `status_date` (tersimpan di `data/interim/hotels_parsed_dates.csv`), karena parsing otomatis `format="mixed"` berisiko membalik hari dan bulan. Dokumentasi variabel hasil perbaikan kesalahan `readme.md` asli dicatat di `reports/data_dictionary.csv`.

Tiga pertanyaan analitis yang memandu seluruh pipeline persiapan data adalah:
1. **Q1 (Pembatalan):** Karakteristik apa yang paling berhubungan dengan pembatalan booking (lead time, jenis deposit, segmen pasar, tipe pelanggan), dan apakah polanya berbeda antara City Hotel dan Resort Hotel?
2. **Q2 (Musim dan harga):** Bagaimana pola musiman jumlah booking menurut bulan kedatangan terjadwal dan ADR di setiap hotel sepanjang tahun, serta kapan puncaknya?
3. **Q3 (Pendapatan per segmen):** Segmen pasar dan saluran distribusi mana yang menghasilkan estimasi pendapatan kamar terbesar (`adr x total_nights`, hanya booking yang Check-Out)?

![Alur kerja data wrangling dari Task A sampai Task F](../figures/workflow_diagram.png)

## 3. Penilaian Kualitas Data (Task B)

Audit kualitas pada `notebooks/02_quality_assessment.ipynb` menggunakan modul `src/validation.py` untuk memeriksa 7 kategori isu dan 22 aturan validasi (`R1-R22`), lalu mencatat 34 isu terstruktur di `reports/quality_issue_log.csv` beserta ringkasannya di `reports/summaries/data_quality_summary.md`.

| Kategori Isu | Jumlah Isu | Temuan Utama di Data Mentah |
|---|---|---|
| Missing dan missing tersamar | 6 | `company` (112.593) dan `agent` (16.340) kosong struktural; `country` kosong 488 baris (464 di Resort Hotel); `children` kosong 4 baris; `meal` bernilai `Undefined` 1.169 baris; `market_segment` dan `distribution_channel` bernilai `Undefined` pada 5 baris (7 sel) |
| Duplikat | 3 | 31.994 baris identik eksak (26,80%), 6.113 duplikat potensial pada kolom utama, dan redundansi `H1 + H2 == hotels.csv` |
| Kategori tidak konsisten | 3 | Spasi ekstra pada `H1`/`H2`, kode negara tidak standar `CN` (1.279) dan `TMP` (3), serta perbedaan kamar dipesan vs diberikan (14.917, valid) |
| Nilai tidak valid dan tidak biasa | 8 | Error asli: ADR `-6,38` dan `5.400` (2 baris), 180 booking tanpa tamu, 10 anak / 9-10 bayi (3 baris), 8 parkir (2 baris). Valid tetapi tidak biasa: 715 booking 0 malam (day-use), 587 ADR 0 non-Complementary, 223 tanpa dewasa, 13 grup besar (>= 10 dewasa) |
| Konsistensi antar kolom | 5 | 27 Check-Out dengan tanggal status berbeda dari tanggal pulang (26 tersisa setelah penghapusan tanpa tamu), 590 tamu berulang tanpa riwayat dalam jendela data; 0 pelanggaran pada konsistensi `is_canceled` vs `reservation_status`, `lead_time < 0`, pembatalan setelah kedatangan, dan tanggal tidak valid |
| Tipe data | 4 | `agent` dan `company` tersimpan sebagai float, `children` sebagai float, tanggal sebagai teks/terpisah 3 kolom, bulan sebagai teks tak berurut |
| Outlier dan struktur | 5 | 249 outlier ADR (metode 3 x IQR per `hotel x reserved_room_type`, valid), tidak ada primary key transaksi, cakupan 2015 dan 2017 tidak penuh, dokumentasi asli tidak akurat |

Pembedaan paling penting pada Task B adalah memisahkan error asli yang mustahil dari nilai valid tetapi tidak biasa. Nilai yang masih masuk akal secara operasional (seperti day-use 0 malam, promo ADR 0, outlier harga musim puncak, dan duplikat eksak tanpa ID transaksi) dipertahankan dengan flag.

## 4. Metodologi Cleaning, Transformasi, Integrasi, dan Sensitivitas (Task C)

Seluruh langkah Task C diimplementasikan secara modular di `src/cleaning.py` dan `src/transformation.py`, dijalankan pada `notebooks/03_cleaning_transformation.ipynb`, serta dicatat rinci di `reports/logs/cleaning_log.csv`, `reports/logs/transformation_log.csv`, `reports/logs/integration_log.csv`, dan `reports/summaries/methodological_decisions.md`.

### 4.1 Penanganan Missing Data dan Eksperimen Terkontrol (C1)

Nilai kosong pada `country` (488 baris) bersifat Missing at Random (MAR) karena 95,1% terkonsentrasi di Resort Hotel (464 baris) dengan tingkat pembatalan jauh lebih rendah dibandingkan baris yang terisi. Untuk memilih perlakuan terbaik, dilakukan eksperimen terkontrol pada salinan data terisi dengan menyembunyikan 4.999 nilai `country` (4.754 Resort Hotel, 245 City Hotel) meniru proporsi missing asli, lalu membandingkan 4 strategi pada 488 baris missing sesungguhnya.

| Strategi | Jumlah Baris | Porsi `PRT` (%) | Batal Semua (%) | Batal `PRT` (%) | Batal Resort (%) | Akurasi Eksperimen (%) |
|---|---:|---:|---:|---:|---:|---:|
| Data asli (semua baris) | 119.390 | 40,70 | 37,04 | 56,64 | 27,76 | - |
| S1: Hapus baris | 118.902 | 40,87 | 37,14 | 56,64 | 27,98 | - |
| S2: Imputasi modus (`PRT`) | 119.390 | 41,11 | 37,04 | 56,21 | 27,76 | 45,2 |
| S3: Modus per `hotel x market_segment` | 119.390 | 41,07 | 37,04 | 56,22 | 27,76 | 45,0 |
| S4: Kategori `UNK` (dipilih) | 119.390 | 40,70 | 37,04 | 56,64 | 27,76 | tidak menebak |

Baik S2 maupun S3 salah menebak lebih dari separuh kasus dan membesarkan porsi `PRT` dari 45,2% (nilai asli yang disembunyikan) menjadi 100,0% (S2) dan 79,6% (S3), sehingga menurunkan tingkat pembatalan tamu `PRT`. Sementara itu, S1 membuang 488 booking valid dan menaikkan angka batal Resort Hotel. Kategori `UNK` (S4) dipilih karena mempertahankan seluruh baris tanpa menciptakan bias distribusi negara.

![Perbandingan empat strategi penanganan missing value country](../figures/C1.2_strategi_missing.png)

Untuk kolom kosong lain, `children` (4 baris) diisi median (0) agar tetap bilangan bulat dan tahan nilai ekstrem, sedangkan `agent` (16.340) dan `company` (112.593) dibiarkan kosong disertai flag biner `has_agent` dan `has_company` karena kekosongannya bermakna tidak memakai agen atau bukan pemesanan korporasi.

### 4.2 Cleaning, Standardisasi, dan Konversi Tipe (C2)

Langkah pembersihan mengikuti urutan terstruktur (`cleaning_log.csv`):
1. Menambahkan `booking_id` (1 sampai 119.390) sebelum penghapusan baris agar setiap observasi tetap terlacak ke data mentah.
2. Menandai 31.994 duplikat eksak (`is_duplicate`, `dup_group_size`) dan 6.113 duplikat potensial (`is_possible_duplicate`) tanpa menghapus baris, karena tanpa ID pemesanan asli baris identik dapat merupakan blok kamar grup yang sah.
3. Menyeragamkan kode kategori: `meal` `Undefined -> SC` (1.169 baris), `country` `TMP -> TLS` (3 baris), `market_segment` dan `distribution_channel` `Undefined -> NaN` (7 sel), serta memberi `flag_country_CN` pada 1.279 baris berkode `CN` tanpa menebak China atau Kanada.
4. Mengubah nilai mustahil menjadi `NaN` (ADR `-6,38` dan `5.400`, `children >= 10` atau `babies >= 9` pada 3 baris, `required_car_parking_spaces >= 8` pada 2 baris) dan menghapus 180 booking dengan total tamu = 0 (menyisakan 119.210 baris).
5. Mempertahankan nilai valid tetapi tidak biasa beserta 6 flag (`flag_no_adult`, `flag_large_group`, `flag_zero_nights`, `flag_adr_zero`, `flag_status_date`, `flag_adr_outlier`).
6. Mengonversi tipe data (`datetime`, `bool`, `Int64`, `string` untuk ID `agent`/`company`, `category`, dan `arrival_date_month` sebagai kategori terurut Januari-Desember) serta membuat fitur dasar `total_nights`, `total_guests`, `has_agent`, `has_company`, `room_changed`, dan `revenue`.

### 4.3 Transformasi, Integrasi, dan Analisis Sensitivitas (C3-C5)

Pada C3 diterapkan enam operasi transformasi: pembuatan variabel tanggal (`booking_date`, `arrival_weekday`, `arrival_month_num`, `season` belahan bumi utara), pengelompokan `lead_time_group` (6 rentang: `0-7`, `8-30`, `31-90`, `91-180`, `181-365`, `>365`), penyaringan subset `menginap` (Check-Out dengan ADR > 0 dan tidak kosong, sebanyak 73.388 baris), agregasi untuk Q1-Q3 (menggunakan median untuk ADR karena distribusi miring ke kanan), pembentukan tabel pivot bulanan, dan pemeringkatan pendapatan. Encoding dan scaling tidak diterapkan karena proyek berfokus pada analisis deskriptif yang membutuhkan label dan satuan asli.

Pada C4 disusun dua tabel harian ber-grain `(hotel, arrival_date)`: `daily_demand` dari seluruh 119.210 booking (1.586 hari) dan `daily_price` dari subset `menginap` (1.578 hari). Keduanya digabung dengan left merge `one_to_one` menjadi `data/interim/daily_summary.csv` (1.586 baris dan 7 kolom; 8 hari tanpa booking berbayar dibiarkan `NaN`), lalu ditempelkan kembali ke dataset utama melalui left merge `many_to_one` menghasilkan `daily_checkout` dan `daily_adr_median`. Penggabungan akhir (`hotels_clean`, `hotels_transform`, `hotels_integration`) melalui `booking_id` menghasilkan `data/processed/hotels_clean_transformed.csv` berukuran 119.210 baris dan 58 kolom.

Pada C5 dilakukan analisis sensitivitas (`reports/results/sensitivity.csv`) terhadap dua keputusan utama: mempertahankan vs menghapus 31.994 duplikat eksak, serta mengecualikan vs menyertakan booking ber-ADR 0 pada perhitungan median ADR.

## 5. Validasi Otomatis dan Reproduktibilitas (Task D)

Validasi otomatis dijalankan melalui fungsi `jalankan_validasi` di `src/validation.py` dan didokumentasikan pada `notebooks/04_validation_eda.ipynb` serta `reports/results/validation_results.csv`. Seluruh enam pemeriksaan menghasilkan status `PASS`.

| Kode | Kategori | Pemeriksaan | Status | Ringkasan Hasil |
|---|---|---|---|---|
| V1 | Kelengkapan kolom | Semua 58 kolom dataset akhir dan 7 kolom `daily_summary` tersedia | PASS | Utama: 58 kolom (hilang 0); `daily_summary`: 7 kolom (hilang 0) |
| V2 | Tipe data | Kolom tanggal, boolean, integer, ID string, dan kategori terurut sesuai skema | PASS | Semua grup tipe sesuai |
| V3 | Batasan domain | Nol pelanggaran error asli (`R1-R5`), kategori domain (`R15-R17`), dan tanggal (`R22`) | PASS | 0 pelanggaran pada 9 aturan wajib |
| V4 | Keunikan identifier | `booking_id` unik tanpa null; kunci `(hotel, arrival_date)` di `daily_summary` unik | PASS | `booking_id` unik 119.210/119.210; duplikat kunci harian = 0 |
| V5 | Variabel turunan | `total_nights`, `total_guests`, `booking_date`, bulan, flags, dan `revenue` konsisten | PASS | 6 kelompok variabel turunan konsisten |
| V6 | Integritas integrasi | Rekonsiliasi baris (`119.390 - 180 = 119.210`) dan kecocokan merge `daily_summary` | PASS | Baris = 119.210, total `n_booking` = 119.210, merge cocok = True |

Perbandingan lima indikator kualitas sebelum dan sesudah preprocessing (`reports/quality_comparison.csv`) yang diverifikasi ulang pada Task D ditampilkan pada tabel dan grafik berikut.

| Indikator | Sebelum (%) | Sesudah (%) | Perubahan (pp) | Catatan |
|---|---:|---:|---:|---|
| Completeness | 99,95 | 99,99 | +0,04 | Nilai `Undefined` pada `meal` diseragamkan dan `children` kosong diisi median; `agent` dan `company` dikecualikan dari penyebut karena kosong struktural |
| Uniqueness | 73,20 | 73,17 | -0,03 | 31.994 duplikat eksak sengaja dipertahankan + flag; sedikit turun karena 180 baris tanpa tamu dihapus |
| Validity | 99,84 | 100,00 | +0,16 | Seluruh pelanggaran error asli (`R1-R5`) menjadi nol |
| Consistency | 99,98 | 99,98 | 0,00 | 26 kasus check-out lebih awal dipertahankan + flag |
| Conformity | 99,38 | 99,63 | +0,25 | Standardisasi `meal` (`Undefined -> SC`) dan `country` (`TMP -> TLS`); sisa non-konformi berasal dari kode `CN` dan `UNK` |

![Perbandingan indikator kualitas data sebelum dan sesudah preprocessing](../figures/D1_quality_comparison.png)

Untuk memastikan reproduktibilitas end-to-end, `src/pipeline.py` menjalankan seluruh rantai dari `data/raw/hotels.csv` menggunakan jalur relatif terhadap akar repositori dengan dependensi minimal pada `requirements.txt` (`pandas`, `numpy`, `matplotlib`, `jupyter`, `ipykernel`). Pengujian ulang membuktikan bahwa keluaran `src/pipeline.py` memiliki bentuk dan nilai yang identik dengan `data/processed/hotels_clean_transformed.csv` maupun `data/interim/daily_summary.csv` (`sama_bentuk=True`, `sama_nilai_dataset=True`, `sama_daily_summary=True`).

## 6. Analisis Eksploratif dan Temuan Utama (Task E)

Analisis eksploratif dijalankan pada `notebooks/04_validation_eda.ipynb`. Q1 dianalisis menggunakan seluruh 119.210 booking, sedangkan Q2 (ADR) dan Q3 (estimasi revenue) menggunakan 73.388 booking pada subset `menginap` (45.119 di City Hotel, 28.269 di Resort Hotel; 0 booking `large_group` dan 0 booking `zero_nights`).

### 6.1 Q1: Karakteristik Pembatalan Booking

Dari 119.210 booking, sebanyak 37,08% dibatalkan, dengan tingkat pembatalan City Hotel (41,79% dari 79.163 booking) jauh di atas Resort Hotel (27,77% dari 40.047 booking).

| Karakteristik | Kelompok | City Hotel (%) | Resort Hotel (%) | Selisih City - Resort (pp) |
|---|---|---:|---:|---:|
| Lead time (hari) | 0-7 | 12,2 | 6,5 | +5,7 |
| Lead time (hari) | 8-30 | 30,9 | 21,9 | +9,0 |
| Lead time (hari) | 31-90 | 39,9 | 32,5 | +7,4 |
| Lead time (hari) | 91-180 | 48,0 | 37,4 | +10,6 |
| Lead time (hari) | 181-365 | 62,7 | 41,3 | +21,4 |
| Lead time (hari) | >365 | 71,1 | 46,6 | +24,5 |
| Jenis deposit | No Deposit | 30,5 | 24,7 | +5,8 |
| Jenis deposit | Non Refund | 99,8 | 96,0 | +3,8 |
| Jenis deposit | Refundable | 70,0 | 15,5 | +54,5 |
| Segmen pasar | Groups | 68,9 | 42,4 | +26,5 |
| Segmen pasar | Offline TA/TO | 42,9 | 15,2 | +27,7 |
| Segmen pasar | Online TA | 37,5 | 35,2 | +2,3 |
| Segmen pasar | Corporate | 21,5 | 15,2 | +6,3 |
| Segmen pasar | Direct | 17,4 | 13,5 | +3,9 |
| Tipe pelanggan | Contract | 48,1 | 8,8 | +39,3 |
| Tipe pelanggan | Transient | 45,7 | 31,2 | +14,5 |
| Tipe pelanggan | Transient-Party | 28,1 | 19,5 | +8,6 |
| Tipe pelanggan | Group | 10,0 | 10,2 | -0,2 |

Empat pola utama terlihat jelas. Pertama, pembatalan naik bertahap seiring panjangnya lead time di kedua hotel, dengan jurang antar hotel makin melebar pada lead time di atas 180 hari. Kedua, `Non Refund` mencatat tingkat pembatalan hampir mutlak (99,8% di City Hotel dari 12.868 booking dan 96,0% di Resort Hotel dari 1.719 booking), jauh di atas `No Deposit` (30,5% dan 24,7%); temuan ini berkaitan erat dengan dominasi blok kamar grup yang dibatalkan. Ketiga, segmen `Groups` paling sering dibatalkan di kedua hotel, sedangkan kesenjangan terbesar terjadi pada `Offline TA/TO` (42,9% vs 15,2%). Keempat, tipe pelanggan `Contract` menunjukkan pola berlawanan antara City Hotel (48,1%) dan Resort Hotel (8,8%).

![Tingkat pembatalan booking menurut 4 karakteristik di City Hotel dan Resort Hotel](../figures/E1_pembatalan_karakteristik.png)

### 6.2 Q2: Pola Musiman Jumlah Booking dan Median ADR

Karena 2015 hanya memuat Juli-Desember dan 2017 hanya memuat Januari-Agustus (Juli dan Agustus muncul 3 kali, bulan lain 2 kali), volume booking bulanan dinormalisasi per jumlah tahun aktif agar perbandingan antar bulan adil.

Volume booking City Hotel memuncak pada Mei (4.110,5 booking/bulan), Juni (3.942,5), dan Oktober (3.797,0), lalu terendah pada Januari (1.865,0). Resort Hotel memiliki volume lebih datar dengan puncak pada April (1.804,5) dan Mei (1.779,5).

Sebaliknya, pergerakan harga (median ADR pada subset `menginap`) memperlihatkan karakter berbeda. Median ADR City Hotel bergerak moderat dari 79,20 EUR (November) hingga puncak 119,00 EUR (Mei) serta 112-115 EUR pada Juni-Agustus. Resort Hotel mengalami lonjakan musiman tajam dari 46,80 EUR (November) dan 47,00 EUR (Januari) menjadi 147,00 EUR (Juli) dan 180,42 EUR (Agustus), melampaui City Hotel sebesar 66,42 EUR pada Agustus.

![Pola musiman rata-rata booking bulanan dan median ADR per hotel](../figures/E2_musiman_booking_adr.png)

Integrasi `daily_summary` menjelaskan mengapa puncak harga Resort Hotel pada musim panas tidak disertai lonjakan jumlah kedatangan harian. Korelasi Spearman antara jumlah booking check-out harian (`n_checkout`) dan `adr_median` harian di City Hotel bernilai r = 0,42 (785 hari), sedangkan di Resort Hotel hanya r = 0,03 (793 hari). Penyebabnya adalah durasi menginap: rata-rata lama inap Resort Hotel naik menjadi 5,29 malam pada Summer dibanding 3,00 malam pada Winter (rata-rata keseluruhan Resort Hotel 4,20 malam vs City Hotel 2,95 malam). Karena tamu bertahan lebih lama, kapasitas kamar Resort Hotel tetap terisi penuh pada musim panas meski jumlah transaksi kedatangan harian lebih sedikit, sehingga tarif kamar melonjak tinggi.

![Hubungan permintaan check-out harian dan median ADR harian](../figures/E3_demand_vs_adr_harian.png)

### 6.3 Q3: Estimasi Pendapatan Kamar per Segmen dan Saluran

Pada 73.388 booking `menginap`, estimasi total pendapatan kamar mencapai 25.986.976 EUR (25,99 juta EUR), terdiri dari City Hotel sebesar 14.385.342 EUR (55,4%) dan Resort Hotel sebesar 11.601.634 EUR (44,6%).

| Dimensi | Kelompok | Jumlah Menginap | Estimasi Revenue (EUR) | Median ADR (EUR) | Porsi (%) |
|---|---|---:|---:|---:|---:|
| Segmen pasar | Online TA | 35.370 | 13.707.139 | 107,95 | 52,7 |
| Segmen pasar | Offline TA/TO | 15.614 | 5.659.292 | 81,00 | 21,8 |
| Segmen pasar | Direct | 10.458 | 4.097.842 | 105,00 | 15,8 |
| Segmen pasar | Groups | 7.484 | 1.869.130 | 73,33 | 7,2 |
| Segmen pasar | Corporate | 4.224 | 577.892 | 65,00 | 2,2 |
| Segmen pasar | Aviation | 180 | 70.868 | 95,00 | 0,3 |
| Segmen pasar | Complementary | 58 | 4.813 | 20,00 | 0,0 |
| Saluran distribusi | TA/TO | 56.824 | 20.802.010 | 95,00 | 80,0 |
| Saluran distribusi | Direct | 11.376 | 4.323.529 | 99,24 | 16,6 |
| Saluran distribusi | Corporate | 5.035 | 827.865 | 65,00 | 3,2 |
| Saluran distribusi | GDS | 152 | 33.008 | 113,50 | 0,1 |

Tiga segmen pasar teratas (`Online TA`, `Offline TA/TO`, dan `Direct`) menyumbang 90,3% total estimasi pendapatan kamar. Meski `Groups` memiliki volume booking awal tinggi, kontribusi pendapatannya hanya 7,2% karena tingkat pembatalan tinggi dan median ADR yang lebih rendah (73,33 EUR). Dilihat dari komposisi hotel, City Hotel lebih bergantung pada `Online TA` (8,76 juta EUR), sedangkan Resort Hotel mendapat porsi relatif lebih besar dari `Offline TA/TO` (3,11 juta EUR) dan `Direct` (2,44 juta EUR). Dari sisi saluran distribusi, `TA/TO` mendominasi 80,0% (20,80 juta EUR), diikuti `Direct` sebesar 16,6% (4,32 juta EUR).

![Estimasi pendapatan kamar per segmen pasar dan saluran distribusi](../figures/E4_revenue_segmen_saluran.png)

### 6.4 Dampak Keputusan Preprocessing terhadap Temuan

Hasil uji sensitivitas (`reports/results/sensitivity.csv`) memperlihatkan tingkat ketahanan kesimpulan terhadap keputusan pembersihan data:
1. Keputusan mempertahankan duplikat eksak (31.994 baris) sangat memengaruhi besaran Q1. Jika duplikat eksak dihapus, tingkat pembatalan City Hotel turun dari 41,79% menjadi 30,10% (-11,69 pp), Resort Hotel turun dari 27,77% menjadi 23,48% (-4,28 pp), dan kelompok lead time `>365` hari turun dari 67,65% menjadi 40,78% (-26,87 pp). Arah hubungan tetap konsisten (City Hotel tetap lebih sering batal dan lead time panjang tetap paling rawan batal), namun pelaporan angka Q1 perlu menyertakan catatan duplikat.
2. Temuan Q2 dan peringkat Q3 stabil. Penghapusan duplikat hanya menggeser median ADR sebesar +3,70 EUR di City Hotel (100,30 -> 104,00 EUR) dan +1,00 EUR di Resort Hotel (74,00 -> 75,00 EUR). Peringkat kontribusi pendapatan Q3 tidak berubah: `Online TA` tetap peringkat 1 (porsi naik dari 52,75% menjadi 56,46%), sementara porsi `Groups` turun dari 7,19% menjadi 4,02%.
3. Pengecualian booking ber-ADR 0 pada Q2 hanya menggeser median ADR maksimal 2,00 EUR (Resort Hotel keseluruhan 74,00 -> 72,00 EUR; musim Winter Resort 50,00 -> 48,02 EUR), sehingga pola musiman tidak berubah.

![Dampak keputusan penanganan duplikat terhadap kesimpulan Q1 dan Q3](../figures/E5_dampak_preprocessing_duplikat.png)

## 7. Limitasi Data, Potensi Bias, dan Kesimpulan

Empat keterbatasan perlu diperhatikan saat menafsirkan hasil analisis:
1. Ketiadaan primary key transaksi asli membuat 31.994 duplikat eksak tidak dapat dipastikan apakah entri ganda sistem atau pemesanan banyak kamar identik. Mempertahankannya menjaga potensi transaksi grup nyata, tetapi berisiko melebihkan angka pembatalan di segmen `Groups` dan lead time panjang.
2. Cakupan waktu tidak utuh 12 bulan untuk 2015 (mulai Juli) dan 2017 (berakhir Agustus), sehingga perbandingan total tahunan tidak valid dan rata-rata bulanan hanya bertumpu pada 2 sampai 3 tahun pengamatan.
3. Variabel `revenue` hanya mengestimasi pendapatan tarif kamar (`adr x total_nights`) untuk booking Check-Out dengan ADR > 0. Nilai ini belum mencakup pendapatan makanan, parkir, layanan tambahan, ataupun biaya penalti pembatalan `Non Refund`, serta mengecualikan 513 booking ber-ADR 0 non-Complementary dan 2 baris ADR tidak valid.
4. Sebanyak 488 baris `country` dilabeli `UNK` dan 1.279 baris berkode `CN` dipertahankan tanpa imputasi tebakan, sehingga analisis geografis menyisakan porsi negara tak teridentifikasi. Selain itu, 26 booking Check-Out yang tanggal statusnya 1-14 hari lebih awal dari rencana pulang dipertahankan dengan flag tanpa koreksi durasi inap karena catatan operasional asli tidak tersedia.

Alur data wrangling dari audit kualitas hingga analisis eksploratif berjalan konsisten, lulus 6 dari 6 pemeriksaan validasi otomatis (`PASS`), dan dapat direproduksi dari data mentah melalui `src/pipeline.py`. Untuk manajemen pendapatan, kedua properti memerlukan pendekatan berbeda: pengendalian risiko pembatalan di City Hotel perlu difokuskan pada lead time panjang, segmen `Groups`, dan `Offline TA/TO`, sedangkan penetapan harga di Resort Hotel sangat ditentukan oleh puncak musim panas dan lama menginap tamu, dengan `Online TA` serta saluran `TA/TO` sebagai penopang utama pendapatan kamar di kedua hotel.
