"""
Pipeline reproduktibilitas end-to-end dari data mentah hingga validasi akhir (Task D).

Memanggil ulang fungsi yang sudah ada di src/cleaning.py, src/transformation.py, dan
src/validation.py menggunakan jalur relatif terhadap akar repositori.

Jalankan dari akar repositori:
    python src/pipeline.py
"""
from pathlib import Path
import pandas as pd

from cleaning import (
    hapus_booking_tanpa_tamu,
    isi_country_unk,
    isi_median,
    konversi_tipe,
    koreksi_nilai_tidak_valid,
    pakai_status_date,
    standarkan_kategori,
    tambah_booking_id,
    tambah_fitur_dasar,
    tambah_flag_tidak_biasa,
    tandai_duplikat,
)
from transformation import (
    buat_daily_demand,
    buat_daily_price,
    gabung_daily,
    gabung_dataset_akhir,
    subset_menginap,
    tambah_fitur_tanggal,
    tambah_lead_time_group,
    tempel_daily,
)
from validation import (
    URUTAN_BULAN,
    hitung_indikator,
    jalankan_validasi,
    muat_dataset_bersih,
)

AKAR_REPO = Path(__file__).resolve().parent.parent

KOLOM_UTAMA_DUPLIKAT = [
    "hotel", "arrival_date_year", "arrival_date_month", "arrival_date_day_of_month", "lead_time",
    "stays_in_weekend_nights", "stays_in_week_nights", "adults", "children", "babies", "meal", "country",
    "market_segment", "reserved_room_type", "deposit_type", "agent", "customer_type",
]
KOLOM_BOOL = ["is_canceled", "is_repeated_guest"]
KOLOM_HITUNGAN = ["children", "babies", "required_car_parking_spaces"]
KOLOM_ID = ["agent", "company"]
KOLOM_KATEGORI = [
    "hotel", "meal", "country", "market_segment", "distribution_channel", "reserved_room_type",
    "assigned_room_type", "deposit_type", "customer_type", "reservation_status",
]
LABEL_LEAD = ["0-7", "8-30", "31-90", "91-180", "181-365", ">365"]


def jalankan_pipeline(simpan_data=False, simpan_validasi=True):
    """
    Jalankan alur lengkap: muat hotels.csv -> parse tanggal -> cleaning C1-C2 ->
    transformasi C3 -> integrasi C4 -> validasi otomatis Task D.

    Secara default file CSV hasil Task A-C tidak ditimpa (simpan_data=False),
    hanya hasil validasi yang ditulis ke reports/results/validation_results.csv.
    """
    jalur_raw = AKAR_REPO / "data" / "raw" / "hotels.csv"
    hotels_mentah = pd.read_csv(jalur_raw)
    kolom_asli = list(hotels_mentah.columns)
    jumlah_baris_mentah = len(hotels_mentah)

    # Task A: parsing tanggal eksplisit
    hotels = hotels_mentah.copy()
    hotels["arrival_date"] = pd.to_datetime(
        hotels["arrival_date_year"].astype(str) + "-" + hotels["arrival_date_month"] + "-"
        + hotels["arrival_date_day_of_month"].astype(str),
        format="%Y-%B-%d",
    )
    hotels["status_date"] = pd.to_datetime(hotels["reservation_status_date"], format="%Y-%m-%d")
    indikator_sebelum = hitung_indikator(hotels, kolom_asli)

    # Task C1-C2: missing data, cleaning, standardisasi, konversi tipe, fitur dasar
    hotels, _ = isi_country_unk(hotels)
    hotels, _, _ = isi_median(hotels, "children")
    hotels = tambah_booking_id(hotels)
    hotels = tandai_duplikat(hotels, kolom_asli, KOLOM_UTAMA_DUPLIKAT)
    hotels, _ = standarkan_kategori(hotels)
    hotels = pakai_status_date(hotels)
    hotels, _ = koreksi_nilai_tidak_valid(hotels)
    hotels, _ = hapus_booking_tanpa_tamu(hotels)
    hotels = tambah_flag_tidak_biasa(hotels)
    hotels = konversi_tipe(hotels, KOLOM_BOOL, KOLOM_HITUNGAN, KOLOM_ID, KOLOM_KATEGORI, URUTAN_BULAN)
    hotels = tambah_fitur_dasar(hotels)

    indikator_sesudah = hitung_indikator(hotels, kolom_asli)
    hotels_clean = hotels.drop(columns="status_date")

    # Task C3: transformasi fitur dan subset menginap
    hotels_analisis = tambah_fitur_tanggal(hotels_clean.copy())
    batas_lead = [-1, 7, 30, 90, 180, 365, hotels_analisis["lead_time"].max()]
    hotels_analisis = tambah_lead_time_group(hotels_analisis, batas_lead, LABEL_LEAD)
    kolom_c3 = ["booking_date", "arrival_weekday", "arrival_month_num", "season", "lead_time_group"]
    hotels_transform = hotels_analisis[["booking_id"] + kolom_c3]

    # Task C4: tabel turunan harian dan integrasi
    menginap = subset_menginap(hotels_analisis)
    daily_demand = buat_daily_demand(hotels_analisis)
    daily_price = buat_daily_price(menginap)
    daily_summary = gabung_daily(daily_demand, daily_price).drop(columns="_merge")
    hotels_integration = tempel_daily(hotels_analisis, daily_summary)

    # Susun dataset akhir (58 kolom)
    hotels_akhir = gabung_dataset_akhir(hotels_clean, hotels_transform, hotels_integration)
    hotels_akhir = hotels_akhir.drop(columns=["cek_transform", "cek_integration"])

    # Task D: validasi otomatis PASS/FAIL
    hasil_validasi = jalankan_validasi(hotels_akhir, daily_summary, kolom_asli, jumlah_baris_mentah)
    perbandingan_kualitas = pd.DataFrame({
        "indikator": indikator_sebelum.index,
        "sebelum": indikator_sebelum.values,
        "sesudah": indikator_sesudah.values,
        "perubahan": (indikator_sesudah - indikator_sebelum).round(2).values,
    })

    if simpan_data:
        daily_summary.to_csv(AKAR_REPO / "data" / "interim" / "daily_summary.csv", index=False)
        hotels_akhir.to_csv(AKAR_REPO / "data" / "processed" / "hotels_clean_transformed.csv", index=False)

    if simpan_validasi:
        jalur_hasil = AKAR_REPO / "reports" / "results"
        jalur_hasil.mkdir(parents=True, exist_ok=True)
        hasil_validasi.to_csv(jalur_hasil / "validation_results.csv", index=False)

    return hotels_akhir, daily_summary, hasil_validasi, perbandingan_kualitas


def cek_kesesuaian_file_tersimpan(hotels_pipeline, daily_pipeline):
    """Bandingkan hasil pipeline di memori dengan file CSV tersimpan dari Task C."""
    jalur_bersih = AKAR_REPO / "data" / "processed" / "hotels_clean_transformed.csv"
    jalur_daily = AKAR_REPO / "data" / "interim" / "daily_summary.csv"
    tersimpan = muat_dataset_bersih(jalur_bersih)
    daily_tersimpan = pd.read_csv(jalur_daily, parse_dates=["arrival_date"])

    sama_bentuk = hotels_pipeline.shape == tersimpan.shape and list(hotels_pipeline.columns) == list(tersimpan.columns)
    try:
        pd.testing.assert_frame_equal(
            hotels_pipeline.reset_index(drop=True),
            tersimpan.reset_index(drop=True),
            check_dtype=False,
            check_categorical=False,
            rtol=1e-9,
            atol=1e-9,
        )
        sama_nilai = True
    except AssertionError:
        sama_nilai = False

    try:
        pd.testing.assert_frame_equal(
            daily_pipeline.reset_index(drop=True),
            daily_tersimpan.reset_index(drop=True),
            check_dtype=False,
            check_categorical=False,
            rtol=1e-9,
            atol=1e-9,
        )
        sama_daily = True
    except AssertionError:
        sama_daily = False

    return {"sama_bentuk": sama_bentuk, "sama_nilai_dataset": sama_nilai, "sama_daily_summary": sama_daily}


if __name__ == "__main__":
    df_akhir, df_daily, validasi, kualitas = jalankan_pipeline(simpan_data=False, simpan_validasi=True)
    cocok = cek_kesesuaian_file_tersimpan(df_akhir, df_daily)

    print("Ukuran dataset akhir :", df_akhir.shape)
    print("Ukuran daily_summary :", df_daily.shape)
    print("Cocok file tersimpan :", cocok)
    print()
    print(validasi[["check_id", "kategori", "status", "detail"]].to_string(index=False))
    print()
    print(kualitas.to_string(index=False))
