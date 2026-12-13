"""
Fungsi cleaning untuk Task C (C1 missing data dan C2 cleaning & standardisasi).

Setiap fungsi mengerjakan satu langkah dan mengembalikan data hasilnya. Alasan setiap langkah
ditulis di notebook 03 (markdown) dan dicatat di cleaning_log dari notebook, bukan di sini.
Daftar kolom yang dipakai beberapa langkah dikirim dari notebook sebagai argumen.

Cara pakai di notebook (dijalankan dari folder notebooks/):
    import sys
    sys.path.append("../src")
    from cleaning import isi_country_unk, ...
"""
import numpy as np
import pandas as pd

from validation import duplikat_eksak, duplikat_potensial, outlier_adr


# C1. Missing data
def sembunyikan_country(hotels, jumlah, seed=42):
    """
    Eksperimen missingness terkontrol: ambil salinan baris yang country-nya terisi, lalu sembunyikan
    `jumlah` nilai dengan pola yang meniru missing asli (porsi per hotel). Data asli tidak diubah.
    Hasil: (salinan, indeks yang disembunyikan, nilai asli yang disembunyikan).
    """
    np.random.seed(seed)
    salinan = hotels[hotels["country"].notna()].copy()
    porsi = hotels[hotels["country"].isna()]["hotel"].value_counts(normalize=True)
    idx_resort = np.random.choice(salinan[salinan["hotel"] == "Resort Hotel"].index,
                                  int(jumlah * porsi["Resort Hotel"]), replace=False)
    idx_city = np.random.choice(salinan[salinan["hotel"] == "City Hotel"].index,
                                int(jumlah * porsi["City Hotel"]), replace=False)
    idx_sembunyi = list(idx_resort) + list(idx_city)

    nilai_asli = salinan.loc[idx_sembunyi, "country"].copy()
    salinan.loc[idx_sembunyi, "country"] = np.nan
    return salinan, idx_sembunyi, nilai_asli


def tebak_modus(salinan, idx_sembunyi):
    """S2: tebak semua nilai yang disembunyikan dengan modus country."""
    modus = salinan["country"].mode()[0]
    return pd.Series(modus, index=idx_sembunyi)


def tebak_modus_kelompok(salinan, idx_sembunyi, kolom_kelompok):
    """S3: tebak dengan modus country per kelompok; kelompok tanpa modus memakai modus keseluruhan."""
    modus = salinan["country"].mode()[0]
    modus_grup = salinan.groupby(kolom_kelompok)["country"].agg(lambda x: x.mode()[0])
    tebakan = [modus_grup.get(tuple(salinan.loc[i, kolom_kelompok]), modus) for i in idx_sembunyi]
    return pd.Series(tebakan, index=idx_sembunyi)


def strategi_country(hotels, kolom_kelompok):
    """
    Terapkan 4 strategi pada country yang benar-benar kosong, masing-masing pada salinan sendiri.
    Hasil: dict {"S1": hapus baris, "S2": modus, "S3": modus per kelompok, "S4": kategori UNK}.
    """
    modus = hotels["country"].mode()[0]

    s1 = hotels[hotels["country"].notna()].copy()

    s2 = hotels.copy()
    s2["country"] = s2["country"].fillna(modus)

    s3 = hotels.copy()
    modus_grup = hotels.groupby(kolom_kelompok)["country"].agg(lambda x: x.mode()[0] if x.notna().any() else modus)
    for i in s3[s3["country"].isna()].index:
        s3.loc[i, "country"] = modus_grup[tuple(s3.loc[i, kolom_kelompok])]

    s4 = hotels.copy()
    s4["country"] = s4["country"].fillna("UNK")
    return {"S1": s1, "S2": s2, "S3": s3, "S4": s4}


def ringkas_strategi(data):
    """Ringkasan untuk membandingkan strategi: jumlah baris, % PRT, dan tingkat pembatalan (%)."""
    return {
        "jumlah_baris": len(data),
        "%_PRT": round((data["country"] == "PRT").mean() * 100, 2),
        "%_batal_semua": round(data["is_canceled"].mean() * 100, 2),
        "%_batal_PRT": round(data[data["country"] == "PRT"]["is_canceled"].mean() * 100, 2),
        "%_batal_Resort": round(data[data["hotel"] == "Resort Hotel"]["is_canceled"].mean() * 100, 2),
    }


def isi_country_unk(hotels):
    """Metode terpilih C1: country kosong diisi kategori 'UNK'. Hasil: (data, jumlah yang diisi)."""
    jumlah = hotels["country"].isna().sum()
    hotels["country"] = hotels["country"].fillna("UNK")
    return hotels, jumlah


def isi_median(hotels, kolom):
    """Isi nilai kosong satu kolom dengan median. Hasil: (data, jumlah yang diisi, median)."""
    jumlah = hotels[kolom].isna().sum()
    median = hotels[kolom].median()
    hotels[kolom] = hotels[kolom].fillna(median)
    return hotels, jumlah, median


# C2-4a. Struktur
def tambah_booking_id(hotels):
    """Buat booking_id (nomor baris) di kolom pertama, sebelum ada baris yang dihapus."""
    hotels.insert(0, "booking_id", range(1, len(hotels) + 1))
    return hotels


# C2-4b. Deduplicate
def tandai_duplikat(hotels, kolom_asli, kolom_utama):
    """Flag duplikat eksak (+ ukuran kelompoknya) dan duplikat potensial; tidak ada baris yang dihapus."""
    hotels["is_duplicate"] = duplikat_eksak(hotels, kolom_asli)
    hotels["dup_group_size"] = hotels.groupby(kolom_asli, dropna=False)["booking_id"].transform("count")
    hotels["is_possible_duplicate"] = duplikat_potensial(hotels, kolom_asli, kolom_utama)
    return hotels


# C2-4c. Standardize kategori
def cek_kapitalisasi(hotels, daftar_kolom):
    """True untuk kolom yang punya kategori yang hanya beda huruf besar/kecil."""
    return {kolom: hotels[kolom].nunique() != hotels[kolom].str.lower().nunique() for kolom in daftar_kolom}


def standarkan_kategori(hotels):
    """
    meal 'Undefined' -> 'SC', country 'TMP' -> 'TLS', country 'CN' diberi flag (tidak diubah),
    market_segment / distribution_channel 'Undefined' -> NaN.
    Hasil: (data, dict jumlah baris yang diubah per langkah).
    """
    jumlah = {}
    jumlah["meal"] = (hotels["meal"] == "Undefined").sum()
    hotels["meal"] = hotels["meal"].replace("Undefined", "SC")

    jumlah["country_tmp"] = (hotels["country"] == "TMP").sum()
    hotels["country"] = hotels["country"].replace("TMP", "TLS")

    hotels["flag_country_CN"] = hotels["country"] == "CN"

    jumlah["segmen_saluran"] = ((hotels["market_segment"] == "Undefined").sum()
                                + (hotels["distribution_channel"] == "Undefined").sum())
    hotels["market_segment"] = hotels["market_segment"].replace("Undefined", np.nan)
    hotels["distribution_channel"] = hotels["distribution_channel"].replace("Undefined", np.nan)
    return hotels, jumlah


# C2-4d. Konversi tanggal
def pakai_status_date(hotels):
    """reservation_status_date (teks) diganti status_date (datetime) yang dibuat di Task A."""
    hotels["reservation_status_date"] = hotels["status_date"]
    return hotels


# C2-4e. Correct & Remove nilai tidak valid
def koreksi_nilai_tidak_valid(hotels):
    """
    Nilai mustahil dijadikan NaN: ADR < 0 atau > 1000 (+ flag_adr_invalid), children >= 10, babies >= 9, parkir >= 8.
    Hasil: (data, dict jumlah baris yang dikoreksi per langkah).
    """
    jumlah = {}
    hotels["flag_adr_invalid"] = (hotels["adr"] < 0) | (hotels["adr"] > 1000)
    jumlah["adr"] = hotels["flag_adr_invalid"].sum()
    hotels.loc[hotels["flag_adr_invalid"], "adr"] = np.nan

    jumlah["anak_bayi"] = ((hotels["children"] >= 10) | (hotels["babies"] >= 9)).sum()
    hotels.loc[hotels["children"] >= 10, "children"] = np.nan
    hotels.loc[hotels["babies"] >= 9, "babies"] = np.nan

    jumlah["parkir"] = (hotels["required_car_parking_spaces"] >= 8).sum()
    hotels.loc[hotels["required_car_parking_spaces"] >= 8, "required_car_parking_spaces"] = np.nan
    return hotels, jumlah


def hapus_booking_tanpa_tamu(hotels):
    """Hapus booking dengan total tamu (dewasa + anak + bayi) = 0. Hasil: (data, jumlah yang dihapus)."""
    total_tamu = hotels["adults"] + hotels["children"].fillna(0) + hotels["babies"].fillna(0)
    jumlah = (total_tamu == 0).sum()
    return hotels[total_tamu > 0].copy(), jumlah


# C2-4g. Keep + Flag
def tambah_flag_tidak_biasa(hotels):
    """total_nights + 6 flag untuk nilai valid tapi tidak biasa. Nilainya sendiri tidak diubah."""
    hotels["total_nights"] = hotels["stays_in_weekend_nights"] + hotels["stays_in_week_nights"]
    tanggal_pulang = hotels["arrival_date"] + pd.to_timedelta(hotels["total_nights"], unit="D")

    hotels["flag_no_adult"] = hotels["adults"] == 0
    hotels["flag_large_group"] = hotels["adults"] >= 10
    hotels["flag_zero_nights"] = hotels["total_nights"] == 0
    hotels["flag_adr_zero"] = ((hotels["adr"] == 0) & (hotels["market_segment"] != "Complementary")
                               & (hotels["total_nights"] > 0))
    hotels["flag_status_date"] = ((hotels["reservation_status"] == "Check-Out")
                                  & (hotels["reservation_status_date"] != tanggal_pulang))
    hotels["flag_adr_outlier"] = outlier_adr(hotels)
    return hotels


# C2-4h. Konversi tipe data
def konversi_tipe(hotels, kolom_bool, kolom_hitungan, kolom_id, kolom_kategori, urutan_bulan):
    """
    kolom_bool -> bool, kolom_hitungan -> Int64 (bisa menyimpan NaN), kolom_id -> teks,
    kolom_kategori -> category, arrival_date_month -> ordered category sesuai urutan_bulan.
    """
    for kolom in kolom_bool:
        hotels[kolom] = hotels[kolom].astype(bool)
    for kolom in kolom_hitungan:
        hotels[kolom] = hotels[kolom].astype("Int64")
    for kolom in kolom_id:
        hotels[kolom] = hotels[kolom].astype("Int64").astype("string")
    for kolom in kolom_kategori:
        hotels[kolom] = hotels[kolom].astype("category")
    hotels["arrival_date_month"] = pd.Categorical(hotels["arrival_date_month"], categories=urutan_bulan, ordered=True)
    return hotels


# C2-4i. Fitur turunan
def tambah_fitur_dasar(hotels):
    """total_guests, has_agent, has_company, room_changed, dan revenue (adr x total_nights, hanya Check-Out)."""
    hotels["total_guests"] = hotels["adults"] + hotels["children"].fillna(0) + hotels["babies"].fillna(0)
    hotels["has_agent"] = hotels["agent"].notna()
    hotels["has_company"] = hotels["company"].notna()
    hotels["room_changed"] = hotels["reserved_room_type"].astype(str) != hotels["assigned_room_type"].astype(str)
    hotels["revenue"] = np.where(hotels["reservation_status"] == "Check-Out", hotels["adr"] * hotels["total_nights"], 0)
    return hotels


# C2 Tahap 5-6. Validate again & document
def status_aturan(aturan_sebelum, aturan_sesudah):
    """Gabungkan jumlah pelanggaran sebelum vs sesudah cleaning dan beri status per aturan."""
    hasil = aturan_sebelum.rename(columns={"jumlah": "sebelum"})
    hasil["sesudah"] = aturan_sesudah["jumlah"]
    hasil["status"] = np.where(hasil["sebelum"] == 0, "tidak ada sejak awal",
                      np.where(hasil["sesudah"] == 0, "teratasi",
                      np.where(hasil["sesudah"] < hasil["sebelum"], "berkurang", "tetap")))
    return hasil


def isu_tanpa_tindakan(tabel_cleaning_log, issue_log):
    """Isu dari Task B yang issue_id-nya tidak dirujuk di cleaning_log."""
    dirujuk = ", ".join(tabel_cleaning_log["issue_id"]).replace(" ", "").split(",")
    return issue_log[~issue_log["issue_id"].isin(dirujuk)][["issue_id", "issue", "final_decision"]]
