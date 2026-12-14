"""
Fungsi pemeriksaan kualitas data yang dipakai bersama oleh Task B dan Task C,
supaya aturan dan rumusnya selalu sama di kedua task.

Data yang diperiksa harus sudah punya kolom `arrival_date` dan `status_date` (datetime),
yang dibuat di Task A dan disimpan di data/interim/hotels_parsed_dates.csv.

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


# Validasi otomatis (Task D)
KOLOM_WAJIB_BERSIH = [
    "booking_id", "hotel", "is_canceled", "lead_time", "arrival_date_year", "arrival_date_month",
    "arrival_date_week_number", "arrival_date_day_of_month", "stays_in_weekend_nights", "stays_in_week_nights",
    "adults", "children", "babies", "meal", "country", "market_segment", "distribution_channel",
    "is_repeated_guest", "previous_cancellations", "previous_bookings_not_canceled", "reserved_room_type",
    "assigned_room_type", "booking_changes", "deposit_type", "agent", "company", "days_in_waiting_list",
    "customer_type", "adr", "required_car_parking_spaces", "total_of_special_requests", "reservation_status",
    "reservation_status_date", "arrival_date", "is_duplicate", "dup_group_size", "is_possible_duplicate",
    "flag_country_CN", "flag_adr_invalid", "total_nights", "flag_no_adult", "flag_large_group",
    "flag_zero_nights", "flag_adr_zero", "flag_status_date", "flag_adr_outlier", "total_guests",
    "has_agent", "has_company", "room_changed", "revenue", "booking_date", "arrival_weekday",
    "arrival_month_num", "season", "lead_time_group", "daily_checkout", "daily_adr_median",
]
KOLOM_WAJIB_DAILY = ["hotel", "arrival_date", "n_booking", "n_batal", "n_checkout", "adr_median", "n_berbayar"]

URUTAN_BULAN = ["January", "February", "March", "April", "May", "June",
                "July", "August", "September", "October", "November", "December"]
URUTAN_HARI = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
URUTAN_MUSIM = ["Winter", "Spring", "Summer", "Autumn"]
URUTAN_LEAD = ["0-7", "8-30", "31-90", "91-180", "181-365", ">365"]


def muat_dataset_bersih(path):
    """Baca hotels_clean_transformed.csv dan pulihkan tipe data (tanggal, Int64, string, category)."""
    df = pd.read_csv(
        path,
        parse_dates=["arrival_date", "reservation_status_date", "booking_date"],
        dtype={"agent": "string", "company": "string"},
        low_memory=False,
    )
    for col in ["is_canceled", "is_repeated_guest", "is_duplicate", "is_possible_duplicate",
                "flag_country_CN", "flag_adr_invalid", "flag_no_adult", "flag_large_group",
                "flag_zero_nights", "flag_adr_zero", "flag_status_date", "flag_adr_outlier",
                "has_agent", "has_company", "room_changed"]:
        df[col] = df[col].astype(bool)
    for col in ["children", "babies", "required_car_parking_spaces", "total_guests"]:
        df[col] = df[col].astype("Int64")
    for col in ["hotel", "meal", "country", "market_segment", "distribution_channel",
                "reserved_room_type", "assigned_room_type", "deposit_type", "customer_type", "reservation_status"]:
        df[col] = df[col].astype("category")
    df["arrival_date_month"] = pd.Categorical(df["arrival_date_month"], categories=URUTAN_BULAN, ordered=True)
    df["arrival_weekday"] = pd.Categorical(df["arrival_weekday"], categories=URUTAN_HARI, ordered=True)
    df["season"] = pd.Categorical(df["season"], categories=URUTAN_MUSIM, ordered=True)
    df["lead_time_group"] = pd.Categorical(df["lead_time_group"], categories=URUTAN_LEAD, ordered=True)
    return df


def jalankan_validasi(df, daily_summary, kolom_asli, jumlah_baris_mentah=119390):
    """Jalankan 6 pemeriksaan otomatis Task D pada dataset akhir dan daily_summary; hasil PASS/FAIL."""
    hasil = []

    def catat(check_id, kategori, pemeriksaan, lolos, detail):
        hasil.append([check_id, kategori, pemeriksaan, "PASS" if lolos else "FAIL", detail])

    # V1. Kelengkapan kolom wajib
    hilang_utama = [c for c in KOLOM_WAJIB_BERSIH if c not in df.columns]
    hilang_daily = [c for c in KOLOM_WAJIB_DAILY if c not in daily_summary.columns]
    catat(
        "V1", "Kelengkapan kolom", "Semua 58 kolom dataset akhir dan 7 kolom daily_summary tersedia",
        len(hilang_utama) == 0 and len(hilang_daily) == 0,
        f"Utama: {df.shape[1]} kolom (hilang {len(hilang_utama)}); daily_summary: {daily_summary.shape[1]} kolom (hilang {len(hilang_daily)})",
    )

    # V2. Kesesuaian tipe data
    cek_tipe = {
        "datetime": all(c in df.columns and pd.api.types.is_datetime64_any_dtype(df[c]) for c in ["arrival_date", "reservation_status_date", "booking_date"]),
        "bool": all(c in df.columns and pd.api.types.is_bool_dtype(df[c]) for c in ["is_canceled", "is_repeated_guest", "is_duplicate", "has_agent", "has_company", "room_changed"]),
        "integer": all(c in df.columns and pd.api.types.is_integer_dtype(df[c]) for c in ["booking_id", "adults", "children", "babies", "required_car_parking_spaces", "total_nights", "total_guests"]),
        "id_string": all(c in df.columns and pd.api.types.is_string_dtype(df[c]) for c in ["agent", "company"]),
        "ordered_cat": all(c in df.columns and isinstance(df[c].dtype, pd.CategoricalDtype) and df[c].dtype.ordered
                           for c in ["arrival_date_month", "arrival_weekday", "season", "lead_time_group"]),
    }
    tipe_gagal = [k for k, ok in cek_tipe.items() if not ok]
    catat(
        "V2", "Tipe data", "Kolom tanggal, boolean, integer, ID string, dan kategori terurut sesuai skema",
        len(tipe_gagal) == 0,
        "Semua grup tipe sesuai" if not tipe_gagal else f"Tipe tidak sesuai: {', '.join(tipe_gagal)}",
    )

    # V3. Batasan domain dan nol error asli (R1-R5, R15-R17, R22)
    df_cek = df.assign(status_date=df["reservation_status_date"])
    aturan = cek_aturan(df_cek, kolom_asli)
    kode_wajib_nol = ["R1", "R2", "R3", "R4", "R5", "R15", "R16", "R17", "R22"]
    pelanggaran = {k: int(aturan[k].sum()) for k in kode_wajib_nol if aturan[k].sum() > 0}
    catat(
        "V3", "Batasan domain", "Nol pelanggaran error asli (R1-R5), kategori domain (R15-R17), dan tanggal (R22)",
        len(pelanggaran) == 0,
        "0 pelanggaran di 9 aturan wajib" if not pelanggaran else f"Pelanggaran ditemukan: {pelanggaran}",
    )

    # V4. Keunikan identifier
    id_ok = df["booking_id"].notna().all() and df["booking_id"].is_unique
    daily_kunci_ok = not daily_summary.duplicated(subset=["hotel", "arrival_date"]).any()
    catat(
        "V4", "Keunikan identifier", "booking_id unik tanpa null; kunci (hotel, arrival_date) di daily_summary unik",
        bool(id_ok and daily_kunci_ok),
        f"booking_id unik={df['booking_id'].nunique()}/{len(df)}; duplikat kunci daily_summary={int(daily_summary.duplicated(subset=['hotel', 'arrival_date']).sum())}",
    )

    # V5. Konsistensi variabel turunan
    cek_malam = (df["total_nights"] == df["stays_in_weekend_nights"] + df["stays_in_week_nights"]).all()
    cek_tamu = (df["total_guests"] == df["adults"] + df["children"].fillna(0) + df["babies"].fillna(0)).all()
    cek_booking_date = (df["booking_date"] == df["arrival_date"] - pd.to_timedelta(df["lead_time"], unit="D")).all()
    cek_bulan = (df["arrival_month_num"] == df["arrival_date"].dt.month).all()
    cek_flags = ((df["has_agent"] == df["agent"].notna()).all()
                 and (df["has_company"] == df["company"].notna()).all()
                 and (df["room_changed"] == (df["reserved_room_type"].astype(str) != df["assigned_room_type"].astype(str))).all())
    rev_harapan = pd.Series(0.0, index=df.index)
    checkout = df["reservation_status"] == "Check-Out"
    rev_harapan.loc[checkout] = df.loc[checkout, "adr"] * df.loc[checkout, "total_nights"]
    selisih_rev = (df["revenue"] - rev_harapan).abs()
    cek_rev = ((df["revenue"].isna() == rev_harapan.isna()) & (selisih_rev.fillna(0) < 1e-6)).all()
    turunan = {"total_nights": cek_malam, "total_guests": cek_tamu, "booking_date": cek_booking_date,
               "arrival_month_num": cek_bulan, "flags": cek_flags, "revenue": cek_rev}
    turunan_gagal = [k for k, ok in turunan.items() if not ok]
    catat(
        "V5", "Variabel turunan", "total_nights, total_guests, booking_date, bulan, flags, dan revenue konsisten",
        len(turunan_gagal) == 0,
        "6 kelompok variabel turunan konsisten" if not turunan_gagal else f"Tidak konsisten: {', '.join(turunan_gagal)}",
    )

    # V6. Integritas integrasi dan rekonsiliasi jumlah baris
    baris_ok = len(df) == jumlah_baris_mentah - 180
    daily_hitung_ok = (daily_summary["n_booking"] == daily_summary["n_batal"] + daily_summary["n_checkout"]).all()
    total_daily_ok = int(daily_summary["n_booking"].sum()) == len(df)
    daily_ref = daily_summary[["hotel", "arrival_date", "n_checkout", "adr_median"]].copy()
    daily_ref["arrival_date"] = pd.to_datetime(daily_ref["arrival_date"])
    gabung = df[["booking_id", "hotel", "arrival_date", "daily_checkout", "daily_adr_median"]].merge(
        daily_ref, on=["hotel", "arrival_date"], how="left", validate="many_to_one"
    )
    cek_checkout_merge = (gabung["daily_checkout"] == gabung["n_checkout"]).all()
    cek_adr_merge = ((gabung["daily_adr_median"].isna() == gabung["adr_median"].isna())
                     & ((gabung["daily_adr_median"] - gabung["adr_median"]).abs().fillna(0) < 1e-6)).all()
    catat(
        "V6", "Integritas integrasi", "Jumlah baris (119.390 - 180 = 119.210) dan hasil merge daily_summary cocok",
        bool(baris_ok and daily_hitung_ok and total_daily_ok and cek_checkout_merge and cek_adr_merge),
        f"Baris={len(df)}, total daily_summary={int(daily_summary['n_booking'].sum())}, merge cocok={bool(cek_checkout_merge and cek_adr_merge)}",
    )

    return pd.DataFrame(hasil, columns=["check_id", "kategori", "pemeriksaan", "status", "detail"])
