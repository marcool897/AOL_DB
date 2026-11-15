import pandas as pd

df = pd.read_csv("/Users/marcotolol/binus/binus/AOL_DB/online_retail_data_with_names.csv")
jumlah_awal = len(df)


# 1. Hapus baris yang StockCode-nya kosong (ini "keduanya tidak ada" -> dihapus)
#    Description yang kosong TIDAK dihapus di sini, nanti diisi lewat standarisasi (langkah 9)
df = df.dropna(subset=["StockCode"])


# 1b. Ubah Customer ID jadi string dulu (semula float karena ada NaN),
#     lalu yang kosong diisi "000000", namanya jadi "Guest",
#     dan Country-nya diubah jadi "Unspecified"
#     (dipertahankan sebagai transaksi tamu, bukan dihapus)
customer_kosong = df["Customer ID"].isna()
df["Customer ID"] = df["Customer ID"].apply(
    lambda x: "000000" if pd.isna(x) else str(int(x))
)
df.loc[customer_kosong, "Customer Name"] = "Guest"
df.loc[customer_kosong, "Country"] = "Unspecified"


# 2. Hapus StockCode yang bukan produk (POST, BANK CHARGES, dll)
punya_angka = df["StockCode"].astype(str).str.contains(r"\d")
df = df[punya_angka]


# 3. Hapus duplikat persis
df = df.drop_duplicates(keep="first")


# 4. Hapus quantity negatif, kecuali invoice cancelled (diawali "C")
quantity_negatif = df["Quantity"] < 0
invoice_cancelled = df["Invoice"].astype(str).str.startswith("C")
harus_dihapus = quantity_negatif & ~invoice_cancelled
df = df[~harus_dihapus]


# 5. Hapus invoice yang tidak mengandung angka
invoice_punya_angka = df["Invoice"].astype(str).str.contains(r"\d")
df = df[invoice_punya_angka]


# 6. Hapus harga 0 atau negatif
harga_valid = df["Price"] > 0
df = df[harga_valid]


# 7. Hapus customer yang punya lebih dari satu negara
#    -> Customer ID "000000" (Guest) DIKECUALIKAN dari pengecekan ini,
#       karena semua baris Guest sekarang Country-nya seragam "Unspecified"
cek_country = df[df["Customer ID"] != "000000"]
jumlah_negara = cek_country.groupby("Customer ID")["Country"].nunique()
customer_bermasalah = jumlah_negara[jumlah_negara > 1].index
df = df[~df["Customer ID"].isin(customer_bermasalah)]


# 8. Hapus duplikat Invoice + StockCode
df = df.drop_duplicates(subset=["Invoice", "StockCode"], keep="first")


# 9. Standardisasi Description (paling sering muncul per StockCode)
#    -> Ini sekaligus MENGISI baris yang Description-nya kosong tadi,
#       selama StockCode itu punya description valid di baris lain.
#    -> Kalau SATU StockCode sama sekali tidak pernah punya description valid
#       di seluruh data, diisi "UNKNOWN" (tetap dipertahankan, tidak dihapus).
def desc_terbanyak(x):
    vc = x.dropna().value_counts()
    return vc.idxmax() if len(vc) > 0 else "UNKNOWN"

deskripsi_terbaik = df.groupby("StockCode")["Description"].agg(desc_terbanyak)
df["Description"] = df["StockCode"].map(deskripsi_terbaik)


# 10. Standardisasi Price (paling rendah)
harga_terendah = df.groupby("StockCode")["Price"].min()
df["Price"] = df["StockCode"].map(harga_terendah)


# Hasil
jumlah_akhir = len(df)
print("Data awal:", jumlah_awal)
print("Data yang terhapus:", jumlah_awal - jumlah_akhir)
print("Data setelah dibersihkan:", jumlah_akhir)
print("Jumlah baris Guest (Customer ID 000000):", (df["Customer ID"] == "000000").sum())
print("Jumlah baris Country 'Unspecified':", (df["Country"] == "Unspecified").sum())
print("Jumlah baris Description 'UNKNOWN' (StockCode tanpa description valid sama sekali):",
      (df["Description"] == "UNKNOWN").sum())

df.to_csv("data_clean_final.csv", index=False)
