# Estimator Sisa Umur Pakai Barang

Aplikasi desktop berbasis Python untuk memperkirakan **sisa umur pakai** (dalam bulan) tiga kategori barang: **HP**, **Laptop**, dan **Panci Listrik**. Perkiraan dihitung dengan model berbasis aturan (*rule-based*) yang mempertimbangkan usia pakai, intensitas penggunaan, kebiasaan pengisian/perawatan, kondisi fisik, spesifikasi model, serta kesehatan baterai (*State of Health*).

Aplikasi berjalan sepenuhnya offline, hanya memakai pustaka standar Python, dan menampilkan hasil lengkap: ringkasan sisa umur, komponen pembatas, status kelayakan, saran perawatan, jadwal perawatan berkala, rekomendasi part beserta kisaran harga referensi, dan potensi pemanfaatan ulang barang.

> **Catatan:** seluruh bobot, pengali, umur dasar, dan ambang status merupakan asumsi berbasis aturan kelompok dan belum dikalibrasi dengan data kerusakan nyata. Hasil bersifat perkiraan, bukan jaminan umur.

---

## Daftar Isi

1. [Fitur Utama](#fitur-utama)
2. [Struktur Proyek](#struktur-proyek)
3. [Persyaratan Sistem](#persyaratan-sistem)
4. [Cara Menjalankan](#cara-menjalankan)
5. [Panduan Penggunaan](#panduan-penggunaan)
6. [Model Perhitungan](#model-perhitungan)
7. [Tingkat Keyakinan dan Status](#tingkat-keyakinan-dan-status)
8. [Berkas Data Konfigurasi](#berkas-data-konfigurasi)
9. [Peta Kode Sumber](#peta-kode-sumber)
10. [Batasan Program](#batasan-program)

---

## Fitur Utama

| Fitur | Keterangan |
|---|---|
| Estimasi 3 kategori | HP, Panci Listrik, dan Laptop dengan komponen perhitungan masing-masing. |
| Form dinamis | Kolom input menyesuaikan kategori; kolom wajib ditandai lencana **WAJIB** dan bingkai merah/hijau otomatis. |
| Panel hasil lengkap | Ringkasan sisa umur, badge status berwarna, diagram batang komponen, tabel rincian komponen, jadwal perawatan, catatan khusus, saran perawatan, dan disclaimer. |
| Rekomendasi part & harga | Maksimal 4 part berlabel **Prioritas** atau **Preventif**, dengan penyesuaian nama dan kisaran harga per merek (termasuk varian khusus HP EliteBook). |
| Potensi pemanfaatan ulang | Opsi *second-life*, kanibal part, dan daur ulang barang yang sudah tidak terpakai. |
| Contoh cepat | Tombol 1-klik untuk mengisi data contoh HP, Panci, atau Laptop lalu langsung menghitung estimasi. |
| Deteksi Laptop Ini | Membaca merek/model, RAM, sisa storage, dan SoH baterai dari sistem lokal (Windows, macOS, Linux) lalu mengisikannya ke form. |
| Kelola model | Tab **Tambah Model** untuk menambah, memperbarui, memuat spesifikasi model lama, dan menghapus model dari basis data. |
| Simulasi ganti baterai | Membandingkan sisa umur tanpa dan dengan penggantian baterai baru (SoH 100%) untuk HP dan Laptop. |
| Mode demo CLI | Menjalankan estimasi ketiga kategori tanpa membuka GUI melalui argumen `--demo`. |
| Offline & tanpa dependensi | Hanya menggunakan pustaka standar Python; data tersimpan di berkas JSON lokal dan penulisan bersifat atomik. |

### Komponen yang Dihitung

| Kategori | Komponen | Tambahan |
|---|---|---|
| **HP** | Baterai (degradasi siklus + penuaan kalender), Software (masa dukungan update OS), Performa (kelas, kondisi fisik, gejala, sisa storage) | Jadwal cek storage & baterai/charger, saran ganti baterai |
| **Panci Listrik** | Pemanas (elemen listrik), Lapisan anti-lengket, Kelistrikan (kabel/thermostat) | Jadwal pembersihan kerak, cek pelapis & thermostat, perkiraan biaya listrik bulanan (kWh & rupiah) |
| **Laptop** | Baterai (siklus + kalender), Pendinginan (kipas & thermal paste), Storage (SSD/HDD & sisa ruang), Software (update OS), Performa (kelas, fisik, RAM, beban pemakaian) | Jadwal servis kipas/thermal paste & storage, simulasi ganti baterai |

---

## Struktur Proyek

```text
projekuas_dengan_penjelasan/
├── mesin.py                  # Mesin perhitungan, validasi, deteksi perangkat, pengelola berkas data
├── gui.py                    # Antarmuka grafis Tkinter, mode demo CLI, titik masuk aplikasi
├── README.md                 # Dokumentasi proyek
└── data/
    ├── data_model.json       # Basis data model per kategori beserta spesifikasi acuan
    └── faktor.json           # Parameter aturan: pengali, umur dasar, ambang, saran, part, potensi
```

- **`mesin.py`** — seluruh logika non-UI: validasi input, rumus tiga kategori, pembacaan laporan baterai, deteksi perangkat lokal, dan `PengelolaFile` untuk baca/tulis JSON.
- **`gui.py`** — antarmuka Tkinter (tema hijau tua), panel hasil, grafik komponen, tab Tambah Model, serta fungsi `main()`.
- **`data/data_model.json`** — daftar kategori → merek → model beserta spesifikasi acuan (kelas, tahun rilis, masa update, siklus baterai, daya, RAM, tipe storage).
- **`data/faktor.json`** — parameter aturan yang dapat disesuaikan tanpa mengubah kode.
- **`README.md`** — dokumentasi proyek: fitur, cara menjalankan, panduan penggunaan, model perhitungan, dan struktur data.

---

## Persyaratan Sistem

- **Python 3** dengan modul standar `tkinter`/`ttk` aktif.
- Tidak memerlukan paket pihak ketiga (tanpa `pip install`).
- Sistem operasi: Windows, macOS, atau Linux.
- Fitur **Deteksi Laptop Ini** memanfaatkan API sistem operasi:
  - Windows: Registry BIOS, `powercfg /batteryreport`, dan `GlobalMemoryStatusEx`.
  - macOS: `ioreg` dan `sysctl`.
  - Linux: `/proc/meminfo` dan `/sys/class/power_supply`.
  - Sisa ruang penyimpanan: `shutil.disk_usage` (berlaku di semua sistem operasi).

---

## Cara Menjalankan

Jalankan dari folder proyek:

```bash
# Aplikasi grafis (GUI)
python gui.py

# Mode demo CLI (tanpa membuka jendela)
python gui.py --demo
```

Contoh keluaran mode demo:

```text
[HP] Samsung A55: 26.5 bln | Status: Aman | Pembatas: software | Keyakinan: Sedang
[PANCI_LISTRIK] Advance C-310: 17.5 bln | Status: Waspada | Pembatas: pemanas | Keyakinan: Tinggi
[LAPTOP] Asus Vivobook: 24.6 bln | Status: Aman | Pembatas: performa | Keyakinan: Sedang
```

Jika `python` mengarah ke versi lain, gunakan `python3 gui.py` (macOS/Linux) atau `py gui.py` (Windows).

---

## Panduan Penggunaan

### 1. Tab Estimasi

1. **Pilih perangkat** — tentukan kategori (HP / Panci Listrik / Laptop), merek, dan model. Daftar merek dan model dimuat dari `data/data_model.json`.
2. **Model belum terdaftar?** — isi kolom *kelas acuan* dan *tahun rilis* secara manual (atau biarkan kosong untuk memakai default). Hasil ditandai dengan keyakinan **Rendah**.
3. **Isi form** — kolom bertanda **WAJIB** harus diisi; kolom opsional yang dikosongkan memakai nilai default dari `faktor.json` atau menurunkan keyakinan menjadi **Sedang**.
4. **Hitung** — tekan **Hitung Estimasi** (atau `F5` / `Ctrl+Enter`). Tombol **Reset** mengembalikan form ke keadaan awal.
5. **Baca hasil** di panel kanan:
   - sisa umur efektif dan status (badge berwarna);
   - diagram batang dan tabel komponen penentu;
   - jadwal perawatan berkala dan catatan khusus;
   - saran perawatan;
   - rekomendasi part beserta kisaran harga;
   - potensi pemanfaatan ulang.

**Tombol bantu:**

- **Contoh cepat (HP / Panci / Laptop)** — mengisi data contoh lalu langsung menghitung.
- **Deteksi Laptop Ini** — aktif hanya untuk kategori Laptop; membaca data perangkat lokal dan mengisi field yang berhasil terdeteksi.

### 2. Tab Tambah Model

1. Pilih kategori, lalu isi **Merek** dan **Nama Model**.
2. Isi kolom spesifikasi sesuai kategori (kolom opsional boleh dikosongkan).
3. Klik **Muat Spec Model Lama** untuk mengisi form dari model yang sudah terdaftar.
4. Klik **Simpan Model ke Daftar** untuk menambah model baru atau menimpa model yang sudah ada (dengan konfirmasi).
5. Klik **Hapus Model Ini** untuk menghapus model setelah konfirmasi.

Perubahan disimpan ke `data/data_model.json` secara atomik (tulis ke berkas sementara lalu diganti), sehingga berkas tidak korup bila proses gagal di tengah. Jika `data_model.json` sedang rusak, operasi simpan/hapus akan ditolak agar data asli tidak tertimpa.

---

## Model Perhitungan

Setiap kategori adalah kelas turunan dari kelas dasar `Barang` (`HP`, `PanciListrik`, `Laptop`) yang mengimplementasikan `hitung_komponen()`. Metode `hitung_sisa_umur()` pada kelas induk menjalankan alur yang sama:

```text
hitung_komponen() → pilih pembatas utama & sisa efektif → status → keyakinan
→ saran perawatan → rekomendasi part → potensi pemanfaatan ulang
```

Komponen dengan sisa bulan terkecil menjadi **pembatas utama** dan menentukan angka sisa umur. Bila ada komponen bernilai 0 bulan, status langsung **Segera Cek/Ganti**.

### Ringkasan Rumus

- **Baterai (HP & Laptop):**
  - degradasi siklus per hari = (jumlah ngecas × persen ngecas / 100) × (30 / siklus ke 70%) × pengali stresor × faktor DoD × bypass siklus;
  - ditambah degradasi kalender (%/tahun ÷ (12 × 30,44)) × pengali kalender;
  - stresor HP (suhu, charger, kebiasaan cas, fast charging, cas semalaman, screen time) digabung secara sub-linear dengan redaman 0,55;
  - pada Laptop, mode selalu tercolok dan *charge limiter* ikut menyesuaikan stres siklus/kalender baterai;
  - bila SoH nyata diisi dan usia baterai ≥ 90 hari, laju teori dipadukan dengan laju empiris (HP 50:50, Laptop 70:30) dengan batas bawah 0,65× laju teori;
  - sisa bulan = (SoH − batas SoH layak) ÷ laju per hari (batas layak HP 70%, Laptop 50%).
- **Software:** sisa bulan sampai akhir dukungan (`tahun_rilis` + masa update); untuk Laptop bernilai 0 bila OS dinyatakan tidak lagi update.
- **Performa (HP & Laptop):** `(umur performa kelas × faktor fisik × faktor gejala − usia tahun) × faktor storage/RAM/beban`.
- **Pendinginan Laptop:** `(umur termal kelas × faktor kipas × faktor overheat − usia tahun) × faktor interval pembersihan termal`.
- **Storage Laptop:** `(umur storage − usia tahun) × faktor sisa ruang` (SSD 8 tahun, HDD 5 tahun).
- **Panci Listrik:**
  - pemanas = `(umur standar / rasio intensitas × faktor kering × faktor terendam − usia) × faktor mode masak × listrik × perawatan`;
  - lapisan = `(umur lapisan × faktor lapisan × cara cuci − usia) × mode masak × perawatan`;
  - kelistrikan = `(umur subsistem × faktor kabel panas × terendam × cara cuci − usia kelistrikan) × faktor listrik`.

Seluruh rumus memakai satuan bulan dan dipotong minimal 0. Detail lengkap setiap fungsi dan rumus tersedia langsung sebagai docstring di dalam `mesin.py` (dibagi menjadi 11 bagian berpenanda `BAGIAN n`) dan `gui.py` (8 bagian).

---

## Tingkat Keyakinan dan Status

### Tingkat Keyakinan

| Level | Arti |
|---|---|
| **Rendah** | Model belum terdaftar di `data_model.json` (memakai kelas/tahun rilis acuan manual atau default). |
| **Sedang** | Model terdaftar, tetapi ada input opsional yang kosong atau SoH baterai belum diisi. |
| **Tinggi** | Model terdaftar dan seluruh data utama terisi lengkap. |

Label keyakinan menunjukkan **kelengkapan data masukan**, bukan peluang statistik keberhasilan atau kerusakan.

### Status (default)

| Status | Kondisi (default) |
|---|---|
| **Aman** | Sisa umur > 24 bulan |
| **Waspada** | Sisa umur 6 sampai 24 bulan |
| **Segera Cek/Ganti** | Sisa umur < 6 bulan, atau ada komponen bernilai 0 bulan |

Ambang khusus per kategori dapat diatur di `data/faktor.json` melalui `status_per_kategori` (misalnya Panci Listrik: Aman > 18 bulan).

---

## Berkas Data Konfigurasi

### `data/data_model.json`

Basis data model tiga tingkat: kategori → merek → model → spesifikasi.

```json
{
  "hp": {
    "Samsung": {
      "A55": {
        "kelas": "mid",
        "kapasitas_mah": 5000,
        "tahun_rilis": 2024,
        "bulan_rilis": 3,
        "masa_update_tahun": 5,
        "siklus_ke_70": 1350
      }
    }
  },
  "panci_listrik": {
    "Advance": {
      "C-310": {
        "kelas": "low-watt",
        "daya_watt": 400,
        "umur_tahun_standar": 3,
        "interval_rawat_bulan": 1
      }
    }
  },
  "laptop": {
    "Asus": {
      "Vivobook": {
        "kelas": "mid",
        "tahun_rilis": 2022,
        "bulan_rilis": 6,
        "ram_gb_standar": 8,
        "tipe_storage_standar": "SSD",
        "siklus_ke_70": 1250,
        "masa_update_os_tahun": 8
      }
    }
  }
}
```

Kunci metadata yang diawali `_` (mis. `_catatan`) diabaikan saat daftar kategori dibaca. Contoh di atas disederhanakan dari isi berkas (beberapa kolom opsional tidak ditampilkan).

### `data/faktor.json`

Parameter aturan yang dapat disesuaikan:

| Kelompok kunci | Fungsi |
|---|---|
| `status`, `status_per_kategori` | Ambang batas status Aman/Waspada. |
| `batas_tidak_membatasi_bulan` | Nilai komponen nonaktif (default 9999 bulan). |
| `hp`, `panci_listrik`, `laptop` | Pengali stresor, umur dasar, `batas_soh_layak`, degradasi kalender, storage, RAM, perawatan, beban pemakaian, faktor fisik. |
| `default_per_kelas` | Spesifikasi default untuk model yang belum terdaftar. |
| `saran` | Daftar teks saran per kategori per komponen. |
| `rekomendasi_part` | Daftar part per kategori per kelompok komponen. |
| `part_resmi_merek` | Nama dan kisaran harga part resmi per merek (termasuk varian EliteBook). |
| `potensi_pemanfaatan` | Opsi pemanfaatan ulang per kategori. |

Bila `faktor.json` rusak atau kosong, aplikasi menampilkan pesan kesalahan konfigurasi lalu menutup jendela. Bila `data_model.json` rusak, aplikasi tetap berjalan memakai data cadangan minimal dan menampilkan peringatan.

---

## Peta Kode Sumber

### `mesin.py` (11 bagian)

| Bagian | Isi |
|---|---|
| 1 | Impor & konstanta global |
| 2 | Validasi & konversi input (angka, persen, boolean) |
| 3 | Perhitungan tanggal, usia, jadwal & format rupiah |
| 4 | Pembacaan faktor & penggabungan stresor |
| 5 | Validasi & pencarian spesifikasi model |
| 6 | `HasilEstimasi` & kelas dasar `Barang` (alur umum) |
| 7 | `HP(Barang)` — baterai, software, performa |
| 8 | `PanciListrik(Barang)` — pemanas, lapisan, kelistrikan |
| 9 | `Laptop(Barang)` — baterai, pendinginan, storage, software, performa |
| 10 | Evaluasi banyak barang & deteksi perangkat lokal |
| 11 | Data cadangan & `PengelolaFile` |

### `gui.py` (8 bagian)

| Bagian | Isi |
|---|---|
| 1 | Impor, konstanta tema & petunjuk input |
| 2 | Fungsi bantu form & pembuat form per kategori |
| 3 | Area gulir (*scroll*) & garis pemisah |
| 4 | `GUIKomponenMixin` — tab Estimasi, panel hasil, tab Tambah Model |
| 5 | `GUIHasilMixin` — hitung & tampilkan hasil, grafik komponen |
| 6 | `GUIAksiMixin` — contoh cepat, deteksi laptop, kelola model |
| 7 | `AplikasiGUI` — kelas utama, tema, kerangka jendela, pintasan |
| 8 | Demo CLI & `main()` |

---

## Batasan Program

1. Seluruh bobot, pengali, umur dasar, dan ambang status merupakan asumsi berbasis aturan kelompok dan belum dikalibrasi dengan data kerusakan nyata, sehingga hasil bukan jaminan umur.
2. Label keyakinan menunjukkan kelengkapan data masukan, bukan peluang statistik.
3. Akurasi fitur **Deteksi Laptop Ini** bergantung pada sistem operasi, izin akses, dan ketersediaan fitur (misalnya laporan baterai Windows atau pembacaan battery health di Linux). Pada PC desktop, SoH baterai biasanya tidak tersedia.
4. Kisaran harga part bersifat referensi pasar di `faktor.json` dan dapat disesuaikan menurut kebutuhan.
5. Program tidak terhubung ke layanan atau situs mana pun; seluruh data dan perhitungan berjalan lokal di komputer pengguna.
