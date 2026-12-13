"""
Fungsi transformasi untuk Task C (C3 transformasi, C4 integrasi, C5 sensitivity analysis,
dan penyusunan dataset akhir).

Setiap fungsi mengerjakan satu operasi dan mengembalikan hasilnya. Alasan setiap operasi
ditulis di notebook 03 dan dicatat di transformation_log / integration_log dari notebook.
Kolom kelompok dan batas kelompok dikirim dari notebook sebagai argumen.

Cara pakai di notebook (dijalankan dari folder notebooks/):
    import sys
    sys.path.append("../src")
    from transformation import tambah_fitur_tanggal, ...
"""
import pandas as pd


# C3-1. Date/time transformation
def tambah_fitur_tanggal(hotels):
    """
    Dari arrival_date: booking_date (arrival_date - lead_time), arrival_weekday, arrival_month_num, dan
    season (musim meteorologi belahan bumi utara: Des-Feb Winter, Mar-Mei Spring, Jun-Agu Summer, Sep-Nov Autumn).
    """
    hotels["booking_date"] = hotels["arrival_date"] - pd.to_timedelta(hotels["lead_time"], unit="D")

    hari = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    hotels["arrival_weekday"] = pd.Categorical(hotels["arrival_date"].dt.day_name(), categories=hari, ordered=True)

    hotels["arrival_month_num"] = hotels["arrival_date"].dt.month

    musim = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring",
             6: "Summer", 7: "Summer", 8: "Summer", 9: "Autumn", 10: "Autumn", 11: "Autumn"}
    hotels["season"] = pd.Categorical(hotels["arrival_month_num"].map(musim),
                                      categories=["Winter", "Spring", "Summer", "Autumn"], ordered=True)
    return hotels


# C3-2. Feature construction
def tambah_lead_time_group(hotels, batas, label):
    """Kelompokkan lead_time dengan batas dan label yang diberikan (hasilnya ordered category)."""
    hotels["lead_time_group"] = pd.cut(hotels["lead_time"], bins=batas, labels=label)
    return hotels


# C3-3. Filtering & subsetting
def subset_menginap(hotels, termasuk_adr_nol=False):
    """
    Booking Check-Out dengan ADR tidak kosong dan ADR > 0 (dipakai untuk harga dan revenue).
    termasuk_adr_nol=True: ADR = 0 ikut diambil (dipakai sebagai alternatif di C5).
    """
    checkout = hotels["reservation_status"] == "Check-Out"
    if termasuk_adr_nol:
        return hotels[checkout & hotels["adr"].notna()].copy()
    return hotels[checkout & hotels["adr"].notna() & (hotels["adr"] > 0)].copy()


# C3-4. Grouping & aggregation
def tingkat_pembatalan(hotels, kolom):
    """Jumlah booking dan tingkat pembatalan (%) per hotel x kolom; kolom variabel menandai asal kelompok."""
    hasil = (hotels.groupby(["hotel", kolom], observed=True)
                   .agg(n_booking=("booking_id", "count"), cancel_rate=("is_canceled", "mean"))
                   .reset_index().rename(columns={kolom: "kelompok"}))
    hasil.insert(1, "variabel", kolom)
    hasil["cancel_rate"] = (hasil["cancel_rate"] * 100).round(1)
    return hasil


def median_adr(menginap, kolom):
    """Jumlah booking dan median ADR per hotel x kolom."""
    return (menginap.groupby(["hotel", kolom], observed=True)
                    .agg(n=("booking_id", "count"), adr_median=("adr", "median"))
                    .reset_index())


def ringkas_revenue(menginap, kolom):
    """Jumlah booking menginap, total revenue, dan median ADR per kelompok kolom."""
    hasil = (menginap.groupby(kolom, observed=True)
                     .agg(n_menginap=("booking_id", "count"), revenue_total=("revenue", "sum"), adr_median=("adr", "median"))
                     .reset_index().rename(columns={kolom: "kelompok"}))
    hasil.insert(0, "variabel", kolom)
    return hasil


# C3-5. Reshaping
def pivot_adr_bulanan(adr_bulan):
    """Tabel lebar: bulan sebagai baris, hotel sebagai kolom, ditambah selisih Resort - City."""
    adr_pivot = adr_bulan.pivot(index="arrival_date_month", columns="hotel", values="adr_median")
    adr_pivot.columns = list(adr_pivot.columns)                  # buang nama level kolom "hotel"
    adr_pivot["selisih_resort_city"] = adr_pivot["Resort Hotel"] - adr_pivot["City Hotel"]
    return adr_pivot.round(2).reset_index()


# C3-6. Sorting & ranking
def ranking_revenue(daftar_tabel):
    """Urutkan setiap tabel revenue menurun, beri peringkat (1 = terbesar) dan porsi (%), lalu gabungkan."""
    hasil = []
    for tabel in daftar_tabel:
        tabel = tabel.sort_values("revenue_total", ascending=False).copy()
        tabel["peringkat"] = tabel["revenue_total"].rank(ascending=False, method="min").astype(int)
        tabel["porsi_pct"] = (tabel["revenue_total"] / tabel["revenue_total"].sum() * 100).round(1)
        hasil.append(tabel)
    hasil = pd.concat(hasil, ignore_index=True)
    hasil["revenue_total"] = hasil["revenue_total"].round(0)
    return hasil


# C4. Data integration
def buat_daily_demand(hotels):
    """Tabel turunan 1 (per hotel x arrival_date, dari semua booking): n_booking, n_batal, n_checkout."""
    daily_demand = (hotels.groupby(["hotel", "arrival_date"], observed=True)
                          .agg(n_booking=("booking_id", "count"), n_batal=("is_canceled", "sum"))
                          .reset_index())
    daily_demand["n_checkout"] = daily_demand["n_booking"] - daily_demand["n_batal"]
    return daily_demand


def buat_daily_price(menginap):
    """Tabel turunan 2 (per hotel x arrival_date, dari subset menginap): adr_median, n_berbayar."""
    return (menginap.groupby(["hotel", "arrival_date"], observed=True)
                    .agg(adr_median=("adr", "median"), n_berbayar=("booking_id", "count"))
                    .reset_index())


def gabung_daily(daily_demand, daily_price):
    """Merge 1: daily_demand + daily_price (left, one_to_one); kolom _merge menandai hari tanpa harga."""
    return daily_demand.merge(daily_price, on=["hotel", "arrival_date"], how="left",
                              validate="one_to_one", indicator=True)


def tempel_daily(hotels, daily_summary):
    """
    Merge 2: setiap booking mendapat daily_checkout dan daily_adr_median dari hari kedatangannya
    (left, many_to_one). Hasil: booking_id + 2 kolom baru.
    """
    harian = daily_summary[["hotel", "arrival_date", "n_checkout", "adr_median"]].rename(
        columns={"n_checkout": "daily_checkout", "adr_median": "daily_adr_median"})
    hasil = hotels[["booking_id", "hotel", "arrival_date"]].merge(harian, on=["hotel", "arrival_date"], how="left",
                                                                 validate="many_to_one")
    return hasil[["booking_id", "daily_checkout", "daily_adr_median"]]


def korelasi_spearman(daily_summary, kolom_x, kolom_y):
    """Korelasi Spearman (korelasi dari rank) per hotel. Hasil: {hotel: (korelasi, jumlah hari dengan nilai)}."""
    hasil = {}
    for hotel, data in daily_summary.groupby("hotel", observed=True):
        r = data[kolom_x].rank().corr(data[kolom_y].rank())
        hasil[hotel] = (r, data[kolom_y].notna().sum())
    return hasil


# C5. Sensitivity analysis
def bandingkan(analisis, ringkasan, data_a, data_b, kelompok, kolom, cara, porsi=False):
    """
    Hitung ringkasan yang sama (cara: "mean", "median", "sum") per kelompok untuk data keputusan A dan B,
    lalu taruh berdampingan dengan kolom selisih (B - A). porsi=True mengubah hasil menjadi persen dari total.
    """
    a = data_a.groupby(kelompok, observed=True)[kolom].agg(cara)
    b = data_b.groupby(kelompok, observed=True)[kolom].agg(cara)
    if porsi:
        a = a / a.sum() * 100
        b = b / b.sum() * 100
    hasil = pd.DataFrame({"keputusan_A": a, "keputusan_B": b}).reset_index()
    hasil["kelompok"] = hasil[kelompok].astype(str).agg(" | ".join, axis=1)
    hasil["selisih"] = hasil["keputusan_B"] - hasil["keputusan_A"]
    hasil.insert(0, "ringkasan", ringkasan)
    hasil.insert(0, "analisis", analisis)
    return hasil[["analisis", "ringkasan", "kelompok", "keputusan_A", "keputusan_B", "selisih"]].round(2)


# Penyusunan dataset akhir
def gabung_dataset_akhir(hotels_clean, hotels_transform, hotels_integration):
    """
    Gabungkan hasil C2, C3, dan C4 lewat booking_id (outer, one_to_one).
    Kolom cek_transform dan cek_integration menandai booking yang tidak punya pasangan (harus semuanya 'both').
    """
    hasil = hotels_clean.merge(hotels_transform, on="booking_id", how="outer", validate="one_to_one",
                               indicator="cek_transform")
    return hasil.merge(hotels_integration, on="booking_id", how="outer", validate="one_to_one",
                       indicator="cek_integration")
