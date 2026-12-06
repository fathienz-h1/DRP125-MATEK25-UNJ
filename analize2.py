from pathlib import Path
import pandas as pd

# TUJUAN DASHBOARD:
# Memantau tren kasus terkonfirmasi COVID-19, sebaran wilayah (provinsi),
# status pasien, dan tingkat pelacakan kontak pada dataset PatientInfo.
# PEMETAAN KOLOM:
# - Waktu     : confirmed_date (utama), symptom_onset_date, released_date, deceased_date
# - Angka     : contact_number (dikonversi ke numerik untuk total & rata-rata)
# - Kategori  : province, city, state, age, sex, country, infection_case
# - Identitas : patient_id

# PERSIAPAN DATA (baca data bersih & buat folder output khusus CSV)#
src = Path("data") / "patientinfo_bersih_2.csv"
if not src.exists():
  src = Path("PatientInfo.csv")

out_dir = Path("hasil_analisis")
out_dir.mkdir(parents=True, exist_ok=True)

date_cols = [
    "symptom_onset_date",
    "confirmed_date",
    "released_date",
    "deceased_date",
]
df = pd.read_csv(src, sep=",", parse_dates=date_cols)

# KOLOM TURUNAN WAKTU (Tahun, Bulan, Kuartal)#
tgl = df["confirmed_date"]
df["tahun"] = tgl.dt.year
df["bulan"] = tgl.dt.to_period("M").dt.to_timestamp()
df["kuartal"] = tgl.dt.to_period("Q").astype(str)
df["kontak"] = pd.to_numeric(df["contact_number"], errors="coerce")

# PERHITUNGAN KPI (5 KPI utama)#
n_baris = len(df)
n_pasien = df["patient_id"].nunique()
tot_kontak = df["kontak"].sum()
rata_kontak = df["kontak"].mean()
rasio_sembuh = (df["state"].astype(str).str.lower() == "released").sum() / n_baris

kpi_df = pd.DataFrame([{
    "total_catatan": n_baris,
    "jumlah_pasien_unik": n_pasien,
    "total_kontak": tot_kontak,
    "rata2_kontak_tercatat": rata_kontak,
    "rasio_sembuh": rasio_sembuh,
}])
kpi_df.to_csv(out_dir / "kpi_ringkasan.csv", index=False)

# PENGELOMPOKAN (GROUPING) PER PROVINSI (total & rata-rata, urut terbesar)#
by_prov = (
    df.groupby("province", dropna=False)
    .agg(
        total_kasus=("patient_id", "count"),
        total_kontak=("kontak", "sum"),
        rata2_kontak=("kontak", "mean"),
    )
    .sort_values("total_kasus", ascending=False)
    .reset_index()
)
by_prov.to_csv(out_dir / "ringkasan_provinsi.csv", index=False)

# ANALISIS TREN & PERINGKAT#
# Tabel per bulan + cari periode tertinggi
by_bln = (
    df.groupby("bulan", as_index=False)
    .agg(
        kasus_terkonfirmasi=("patient_id", "count"),
        total_kontak=("kontak", "sum"),
    )
    .sort_values("bulan")
)
by_bln.to_csv(out_dir / "tren_bulanan.csv", index=False)

periode_tertinggi = by_bln.loc[by_bln["kasus_terkonfirmasi"].idxmax()]
print(
    "Periode bulan kasus tertinggi:",
    periode_tertinggi["bulan"].strftime("%Y-%m-%d"),
    "| Jumlah:",
    int(periode_tertinggi["kasus_terkonfirmasi"]),
)

# Pertumbuhan per tahun (pct_change)
by_thn = (
    df.dropna(subset=["tahun"])
    .groupby("tahun", as_index=False)["patient_id"]
    .count()
    .rename(columns={"patient_id": "kasus_terkonfirmasi"})
    .sort_values("tahun")
)
by_thn["tahun"] = by_thn["tahun"].astype(int)
by_thn["pertumbuhan_pct"] = by_thn["kasus_terkonfirmasi"].pct_change()
by_thn.to_csv(out_dir / "pertumbuhan_tahunan.csv", index=False)

# Nilai tertinggi (Top 5) & porsi terbesar per provinsi
top5_prov = by_prov.head(5).copy()
porsi_prov = (
    df["province"]
    .value_counts(normalize=True, dropna=False)
    .reset_index(name="porsi")
    .rename(columns={"index": "province"})
)
peringkat_porsi_prov = by_prov.merge(porsi_prov, on="province", how="left")
peringkat_porsi_prov.to_csv(
    out_dir / "peringkat_porsi_provinsi.csv", index=False
)

print("Top 5 provinsi (nilai tertinggi):")
print(top5_prov[["province", "total_kasus"]])
print("Selesai. Semua file CSV tersimpan di folder:", out_dir)