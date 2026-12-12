"""
Fungsi pemeriksaan kualitas data yang dipakai bersama oleh Task B dan Task C,
supaya aturan dan rumusnya selalu sama di kedua task.

Data yang diperiksa harus sudah punya kolom `arrival_date` dan `status_date` (datetime),
yang dibuat di Task A dan disimpan di data/interim/hotels_interim.csv.

Cara pakai di notebook (dijalankan dari folder notebooks/):
    import sys
    sys.path.append("../src")
    from validation import cek_aturan, tabel_aturan, ...
"""
import pandas as pd


# Duplikat dan outlier
def duplikat_eksak(df, kolom_asli):
    """True untuk baris yang sama persis (di semua kolom asli) dengan baris sebelumnya."""
    return df[kolom_asli].duplicated()


def duplikat_potensial(df, kolom_asli, kolom_utama):
    """True untuk baris yang sama pada kolom_utama tetapi bukan duplikat eksak."""
    return df[kolom_utama].duplicated() & ~duplikat_eksak(df, kolom_asli)


def outlier_adr(df, k=3):
    """
    Outlier ADR per kelompok hotel x tipe kamar (batas = Q1/Q3 -/+ k x IQR).
    ADR <= 0 dan > 1000 tidak ikut dihitung (sudah ditangani aturan lain).
    """
    adr = df["adr"].where((df["adr"] > 0) & (df["adr"] <= 1000))
    grup = [df["hotel"].astype(str), df["reserved_room_type"].astype(str)]
    q1 = adr.groupby(grup).transform(lambda x: x.quantile(0.25))
    q3 = adr.groupby(grup).transform(lambda x: x.quantile(0.75))
    iqr = q3 - q1
    return (adr > q3 + k * iqr) | (adr < q1 - k * iqr)


# Aturan validasi
DAFTAR_ATURAN = {
    # kode: (jenis, keterangan)
    "R1": ("Range", "adr negatif"),
    "R2": ("Range", "adr > 1000"),
    "R3": ("Range", "total tamu = 0"),
    "R4": ("Range", "anak >= 10 atau bayi >= 9"),
    "R5": ("Range", "parkir >= 8"),
    "R6": ("Tidak biasa", "tidak ada dewasa tapi ada anak/bayi"),
    "R7": ("Tidak biasa", "dewasa >= 10"),
    "R8": ("Tidak biasa", "total malam = 0"),
    "R9": ("Tidak biasa", "adr = 0 (bukan Complementary)"),
    "R10": ("Cross-field", "is_canceled tidak cocok status"),
    "R11": ("Cross-field", "Check-Out tapi tgl status != tgl pulang"),
    "R12": ("Temporal", "dibatalkan setelah tanggal kedatangan"),
    "R13": ("Range", "lead_time negatif"),
    "R14": ("Tidak biasa", "tamu berulang tanpa riwayat"),
    "R15": ("Domain", "meal di luar {SC, BB, HB, FB}"),
    "R16": ("Domain", "market_segment di luar daftar resmi"),
    "R17": ("Domain", "distribution_channel di luar daftar resmi"),
    "R18": ("Domain", "country bukan kode ISO 3 huruf"),
    "R19": ("Null", "country kosong"),
    "R20": ("Null", "children kosong"),
    "R21": ("Uniqueness", "baris duplikat eksak"),
    "R22": ("Temporal", "tanggal tidak valid"),
}


def cek_aturan(df, kolom_asli):
    """
    Jalankan semua aturan pada data (mentah atau bersih).
    Hasil: dict {kode aturan: Series True/False}, True = baris melanggar.
    """
    # teks memakai tipe object + fillna("") supaya tidak ada nilai NA yang membuat & dan | error di pandas versi lama
    is_canceled = df["is_canceled"].astype(int)
    status = df["reservation_status"].astype(str)
    meal = df["meal"].astype(str)
    country = df["country"].astype(object)
    kode_negara = country.fillna("").astype(str)
    segmen = df["market_segment"].astype(object)
    saluran = df["distribution_channel"].astype(object)

    adults = df["adults"]
    children = df["children"].astype(float)
    babies = df["babies"].astype(float)
    tamu = adults + children.fillna(0) + babies.fillna(0)
    malam = df["stays_in_weekend_nights"] + df["stays_in_week_nights"]
    datang = df["arrival_date"]           # dibuat di Task A
    tgl_status = df["status_date"]        # dibuat di Task A
    pulang = datang + pd.to_timedelta(malam, unit="D")

    aturan = {
        "R1": df["adr"] < 0,
        "R2": df["adr"] > 1000,
        "R3": tamu == 0,
        "R4": (children >= 10) | (babies >= 9),
        "R5": df["required_car_parking_spaces"].astype(float) >= 8,
        "R6": (adults == 0) & (tamu > 0),
        "R7": adults >= 10,
        "R8": malam == 0,
        "R9": (df["adr"] == 0) & (segmen != "Complementary") & (malam > 0),
        "R10": ((is_canceled == 1) & (status == "Check-Out")) | ((is_canceled == 0) & (status != "Check-Out")),
        "R11": (status == "Check-Out") & (tgl_status != pulang),
        "R12": (status == "Canceled") & (tgl_status > datang),
        "R13": df["lead_time"] < 0,
        "R14": (df["is_repeated_guest"].astype(int) == 1)
               & (df["previous_cancellations"] + df["previous_bookings_not_canceled"] == 0),
        "R15": ~meal.isin(["SC", "BB", "HB", "FB"]),
        "R16": segmen.notna() & ~segmen.isin(["Online TA", "Offline TA/TO", "Groups", "Direct", "Corporate",
                                              "Complementary", "Aviation"]),
        "R17": saluran.notna() & ~saluran.isin(["TA/TO", "Direct", "Corporate", "GDS"]),
        "R18": country.notna() & ((kode_negara.str.len() != 3) | (kode_negara == "TMP")),
        "R19": country.isna(),
        "R20": df["children"].isna(),
        "R21": duplikat_eksak(df, kolom_asli),
        "R22": datang.isna() | tgl_status.isna(),
    }
    # NaN dianggap tidak melanggar
    return {kode: pd.Series(hasil).fillna(False).astype(bool) for kode, hasil in aturan.items()}


def tabel_aturan(df, kolom_asli):
    """Ringkasan jumlah pelanggaran per aturan."""
    hasil = cek_aturan(df, kolom_asli)
    baris = []
    for kode, (jenis, keterangan) in DAFTAR_ATURAN.items():
        baris.append([kode, jenis, keterangan, int(hasil[kode].sum())])
    return pd.DataFrame(baris, columns=["kode", "jenis", "aturan", "jumlah"]).set_index("kode")


# Indikator kualitas data
def hitung_indikator(df, kolom_asli):
    """
    Lima indikator kualitas (%).
    - Completeness : 1 - (sel kosong + 'Undefined' + country 'UNK') / total sel.
                     agent dan company TIDAK dihitung karena kosongnya bermakna (tanpa agen / bukan booking perusahaan).
    - Uniqueness   : 1 - baris duplikat eksak / jumlah baris
    - Validity     : % baris tanpa error asli (R1-R5)
    - Consistency  : % baris tanpa inkonsistensi antar kolom (R10, R11)
    - Conformity   : % nilai meal/segmen/saluran/negara yang sesuai daftar resmi
    """
    aturan = cek_aturan(df, kolom_asli)
    d = df[[k for k in kolom_asli if k not in ["agent", "company"]]].copy()
    for col in ["meal", "country", "market_segment", "distribution_channel"]:
        d[col] = d[col].astype(object)

    hilang = d.isna().sum().sum() + (d == "Undefined").sum().sum() + (d["country"] == "UNK").sum()
    completeness = 1 - hilang / d.size

    uniqueness = 1 - aturan["R21"].mean()

    error = aturan["R1"] | aturan["R2"] | aturan["R3"] | aturan["R4"] | aturan["R5"]
    validity = 1 - error.mean()

    tidak_konsisten = aturan["R10"] | aturan["R11"]
    consistency = 1 - tidak_konsisten.mean()

    country = d["country"].fillna("").astype(str)
    sesuai = (d["meal"].isin(["SC", "BB", "HB", "FB"]).sum()
              + d["market_segment"].isin(["Online TA", "Offline TA/TO", "Groups", "Direct", "Corporate",
                                          "Complementary", "Aviation"]).sum()
              + d["distribution_channel"].isin(["TA/TO", "Direct", "Corporate", "GDS"]).sum()
              + ((country.str.len() == 3) & ~country.isin(["TMP", "UNK"])).sum())
    conformity = sesuai / (4 * len(d))

    nilai = [completeness, uniqueness, validity, consistency, conformity]
    nama = ["Completeness", "Uniqueness", "Validity", "Consistency", "Conformity"]
    return pd.Series([round(float(v) * 100, 2) for v in nilai], index=nama)
