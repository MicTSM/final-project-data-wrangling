# Ringkasan Kualitas Data - Hotel Booking Demand

Dataset: hotels.csv (= H1.csv + H2.csv, divalidasi di Task A), 119390 booking x 32 variabel.
Diperiksa 7 kategori isu dan 22 aturan; 34 isu dicatat di quality_issue_log.csv.
Perlakuan diterapkan di Task C; bagian ini hanya penilaian.

## Indikator kualitas data mentah
- Completeness : 99.95% (tanpa agent dan company)
- Uniqueness   : 73.2%
- Validity     : 99.84%
- Consistency  : 99.98%
- Conformity   : 99.38%

## Temuan utama
1. Missing: company (94%) dan agent (14%) kosong karena memang tidak berlaku -> tidak diisi. country kosong 488 baris
   (hampir semua Resort Hotel) -> strategi dibandingkan di C1; children kosong 4 baris -> isi median (0); meal 'Undefined' = 'SC'.
2. Duplikat: 31994 baris (26.8%) identik dan 6113 duplikat potensial. Tanpa ID booking tidak bisa dipastikan
   sebagai entri ganda -> pertahankan + flag. Jika duplikat eksak dihapus, tingkat pembatalan berubah dari 37.0% ke 27.5%.
3. Kategori: spasi tambahan dan skema berbeda di H1/H2 (ditangani di Task A), kode meal beda antar hotel, kode negara CN (tidak pasti) dan TMP.
4. Error asli: ADR 5400 dan -6,38, 180 booking tanpa tamu, 10 anak, 9-10 bayi, 8 parkir.
5. Valid tapi tidak biasa: 715 booking 0 malam, 587 ADR 0, 13 grup >= 10 dewasa,
   27 Check-Out dengan tanggal status berbeda, lead time sampai 737 hari -> pertahankan + flag.
6. Tipe data: agent/company sebagai float, children float, tanggal sebagai teks.
7. Outlier: IQR biasa tidak cocok untuk variabel yang mayoritas 0; ADR dinilai per hotel x tipe kamar (249 outlier, valid).
8. Struktur: tidak ada primary key, 2015 dan 2017 tidak lengkap 12 bulan, readme salah menulis kode ISO dan tipe tanggal.
9. Tidak ditemukan: is_canceled vs reservation_status selalu cocok (0), tidak ada tanggal tidak valid (0),
   tidak ada lead_time negatif (0), tidak ada pembatalan setelah tanggal kedatangan (0).

## Dampak ke pertanyaan analitis
- Q1 (pembatalan): laporkan hasil dengan dan tanpa duplikat.
- Q2 (musim & ADR): pakai ADR valid (tanpa error, tanpa 0 malam/ADR 0); jangan bandingkan total per tahun.
- Q3 (pendapatan segmen): pakai booking Check-Out; kecualikan grup besar dan 0 malam.
