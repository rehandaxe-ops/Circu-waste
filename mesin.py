"""Mesin perhitungan Estimator Sisa Umur Pakai Barang.

Modul ini adalah "otak" aplikasi: seluruh validasi input, rumus perhitungan,
pembacaan faktor/model, deteksi perangkat lokal, dan pengelolaan berkas data
ada di sini. gui.py hanya mengumpulkan input pengguna, memanggil kelas di
modul ini, lalu menampilkan hasilnya.

Struktur proyek
---------------
- mesin.py (modul ini) : logika estimasi, deteksi perangkat, baca/tulis data.
- gui.py               : antarmuka Tkinter dan titik masuk aplikasi
  (jalankan "python gui.py" untuk GUI atau "python gui.py --demo" untuk demo CLI).
- data/data_model.json : daftar kategori -> merek -> model beserta spesifikasi
  acuan (kelas, tahun rilis, masa update, siklus baterai ke 70% SoH, daya,
  RAM, tipe storage, dan lain-lain).
- data/faktor.json     : parameter aturan (pengali stresor, umur dasar, ambang
  status, saran perawatan, rekomendasi part & harga, potensi pemanfaatan ulang).

Peta bagian berkas ini (cari penanda "BAGIAN n")
------------------------------------------------
Bagian 1  Impor & konstanta global (HARI_PER_BULAN, batas input, dll.).
Bagian 2  Validasi & konversi input teks form (angka, persen, boolean).
Bagian 3  Perhitungan tanggal, usia, jadwal perawatan, format rupiah.
Bagian 4  Pembacaan pengali dari faktor.json & penggabungan stresor.
Bagian 5  Validasi, pencarian spesifikasi model, faktor kerusakan fisik.
Bagian 6  HasilEstimasi (wadah hasil) & Barang (kelas induk + alur umum).
Bagian 7  HP(Barang)           : baterai, software, performa.
Bagian 8  PanciListrik(Barang) : pemanas, lapisan, kelistrikan, info listrik.
Bagian 9  Laptop(Barang)       : baterai, pendinginan, storage, software,
                                 performa, simulasi ganti baterai.
Bagian 10 Evaluasi banyak barang & deteksi perangkat/laptop lokal.
Bagian 11 Data cadangan & PengelolaFile (baca/tulis JSON secara aman).

Istilah penting (dipakai di seluruh kode dan catatan hasil)
-----------------------------------------------------------
- Sisa umur (bulan) : perkiraan berapa bulan lagi barang layak dipakai.
  Nilainya ditentukan oleh komponen yang paling cepat habis (pembatas utama).
- Komponen : bagian barang yang dihitung umurnya (mis. baterai, software,
  performa untuk HP). Setiap komponen menghasilkan angka sisa bulan.
- Pembatas utama : komponen aktif dengan sisa bulan terkecil. Komponen inilah
  yang menentukan angka sisa umur dan status barang.
- Komponen nonaktif : komponen yang tidak membatasi (nilainya 9999 bulan,
  BATAS_TIDAK_MEMBATASI_DEFAULT), misalnya elemen pemanas saat frekuensi
  memasak 0 kali/hari.
- SoH (State of Health) : persentase kapasitas baterai tersisa dibanding saat
  baru (100%). Makin kecil, makin cepat baterai perlu diganti. Batas layak
  diatur per kategori di faktor.json (batas_soh_layak: HP 70%, Laptop 50%).
- DoD (Depth of Discharge) : seberapa dalam baterai dikosongkan sebelum
  diisi ulang. Makin besar persen ngecas (mendekati 100%), makin besar
  pengali DoD (makin cepat aus). Nilainya diinterpolasi linear pada 60% dan
  85% memakai tabel dod_pengali di faktor.json.
- Siklus pengisian : satu kali pengisian baterai. siklus_ke_70 adalah
  perkiraan jumlah siklus sampai kapasitas turun ke 70%.
- Stresor : kebiasaan/kondisi yang mempercepat kerusakan (faktor > 1, mis.
  suhu panas, fast charging) atau memperlambat (faktor < 1, mis. charger
  original, cas tidak penuh). Beberapa stresor digabung dengan
  gabung_stresor() secara sub-linear (redaman 0.55) agar penalti tidak
  berlipat berlebihan saat banyak kondisi buruk terjadi bersamaan.
- Status : "Aman" bila sisa > ambang aman (default 24 bulan; khusus panci
  18 bulan), "Waspada" bila sisa >= ambang waspada (default 6 bulan), selain
  itu "Segera Cek/Ganti". Bila ada komponen bernilai 0 bulan, status
  langsung "Segera Cek/Ganti".
- Keyakinan : "Rendah" bila model belum terdaftar di data_model.json,
  "Sedang" bila ada input opsional kosong atau SoH belum diisi, "Tinggi"
  bila model terdaftar dan data lengkap. Label ini menunjukkan kelengkapan
  data masukan, bukan peluang statistik keberhasilan/kerusakan.

Alur satu estimasi (dari input sampai hasil)
--------------------------------------------
0. GUI mengumpulkan isian form sebagai dictionary teks, misalnya
   {"bulan_mulai": "6", "tahun_mulai": "2025", "jumlah_ngecas": "1", ...}.
1. Kelas kategori (HP / PanciListrik / Laptop) dibuat dengan parameter
   (merek, model, data_input, data_model, faktor). Konstruktornya:
   - memvalidasi & mengubah teks menjadi angka/tanggal (bagian 2-3);
   - menghitung usia pakai dari bulan/tahun mulai (atau sejak ganti part);
   - mencari spesifikasi model di data_model.json; bila tidak ada, memakai
     default kelas dari faktor.json dan menandai model_ada = False;
   - menyimpan semua atribut yang dibutuhkan rumus.
2. hitung_sisa_umur() memanggil hitung_komponen() milik kategori. Hasilnya
   dictionary {nama_komponen: sisa_bulan}, mis. {"baterai": 18.2,
   "software": 26.5, "performa": 40.1}.
3. _tentukan_sisa_efektif() memilih komponen aktif dengan sisa terkecil
   sebagai pembatas utama. Bila komponen itu 0 bulan dan bukan baterai,
   sisa efektif memakai komponen positif terlama agar tetap realistis,
   tetapi status tetap "Segera Cek/Ganti".
4. Status ditentukan dengan tentukan_status(), keyakinan dengan
   tentukan_keyakinan().
5. Saran diambil dari faktor.json berdasarkan komponen pembatas & komponen
   yang sudah 0 bulan, lalu disaring oleh _saran_tidak_relevan() kategori.
6. Rekomendasi part (maks. 4) & potensi pemanfaatan ulang diambil dari
   faktor.json; nama/harga part "resmi_merek" disesuaikan merek (dan varian
   EliteBook untuk laptop). Semuanya dikemas dalam objek HasilEstimasi yang
   dikembalikan ke GUI lalu ditampilkan.

Contoh nyata (output "python gui.py --demo"):
- HP Samsung A55      -> 26.5 bulan | Aman    | pembatas software | Sedang.
  Artinya masa dukungan software lebih pendek daripada sisa umur baterai &
  performanya; karena SoH tidak diisi, keyakinan Sedang.
- Panci Advance C-310 -> 17.5 bulan | Waspada | pembatas pemanas  | Tinggi.
  Sisa pemanas di bawah ambang Aman panci (18 bulan) sehingga berstatus
  Waspada; semua input utama terisi sehingga keyakinan Tinggi.
- Laptop Asus Vivobook -> 24.6 bulan | Aman  | pembatas performa | Sedang.

Struktur data JSON
------------------
data/data_model.json berbentuk tiga tingkat:
  { "hp": { "<Merek>": { "<Model>": { "kelas": "...", "tahun_rilis": 2024,
      "masa_update_tahun": 2, "siklus_ke_70": 600, ... } } },
    "panci_listrik": { "<Merek>": { "<Model>": { "kelas": "...",
      "daya_watt": 400, "umur_tahun_standar": 3,
      "interval_rawat_bulan": 1, ... } } },
    "laptop": { "<Merek>": { "<Model>": { "kelas": "...",
      "tahun_rilis": 2023, "ram_gb_standar": 8,
      "tipe_storage_standar": "SSD", "siklus_ke_70": 500,
      "masa_update_os_tahun": 8, ... } } } }
Nilai spesifikasi dibaca lewat cari_spesifikasi() dan divalidasi oleh
validasi_spesifikasi() / validasi_spesifikasi_baru(). Kunci metadata yang
diawali "_" diabaikan saat daftar kategori dibaca.

data/faktor.json memuat parameter aturan. Kunci utamanya:
- "status" & "status_per_kategori" : ambang Aman/Waspada per kategori.
- "hp", "panci_listrik", "laptop" : tabel pengali stresor, umur dasar,
  batas_soh_layak, degradasi kalender, storage, RAM, perawatan, beban
  pemakaian, faktor fisik, dan lain-lain.
- "default_per_kelas" : spesifikasi default bila model belum terdaftar.
- "saran" : daftar teks saran per kategori per komponen.
- "rekomendasi_part" : daftar part per kategori per kelompok komponen.
- "part_resmi_merek" : nama & kisaran harga part resmi per merek (mis.
  baterai original sesuai merek HP, baterai khusus HP EliteBook).
- "potensi_pemanfaatan" : opsi pemanfaatan ulang per kategori.
- "batas_tidak_membatasi_bulan" : nilai komponen nonaktif (default 9999).

Model perhitungan per kategori
------------------------------
Satuan semua sisa umur adalah bulan; hasil tiap rumus tidak pernah negatif
(dipotong dengan max(0, ...)).

- HP (komponen: baterai, software, performa):
  * Baterai: laju degradasi siklus per hari = (jumlah_ngecas * persen_ngecas /
    100) * (30 / siklus_ke_70) * pengali_stresor * faktor_DoD *
    faktor_bypass_siklus. Ditambah degradasi kalender (%/tahun dibagi
    (12 * 30.44) lalu dikali pengali kalender). Pengali stresor HP
    menggabungkan suhu, charger, kebiasaan cas sambil dipakai, fast charging,
    cas semalaman, dan screen time secara sub-linear dengan redaman 0.55;
    pengali kalender hanya suhu & cas semalaman. DoD diinterpolasi linear
    (<=60%, <=85%, >85%). Bila SoH nyata diisi dan usia baterai >= 90 hari,
    laju teori dipadukan 50:50 dengan laju empiris (laptop 70:30 teori:empiris)
    dengan batas bawah 0.65x laju teori. Sisa bulan = (SoH - batas_soh_layak)
    / laju per hari, dengan batas_soh_layak HP 70%. Bila SoH kosong, SoH
    diestimasi dari usia baterai x laju teori.
  * Software: sisa bulan sampai akhir dukungan (tahun_rilis + masa_update_tahun,
    bulan mengikuti bulan_rilis bila ada).
  * Performa: max(0, (umur_performa_kelas * faktor_fisik * faktor_gejala -
    usia_tahun) * faktor_storage) * 12.
  * Tambahan: jadwal cek storage & baterai/charger, saran mengganti baterai
    bila selisih sisa umur tanpa vs dengan baterai baru cukup besar.
- Panci Listrik (komponen: pemanas, lapisan, kelistrikan):
  * Rasio intensitas = frekuensi_masak_hari / frekuensi_standar_hari (dibatasi
    0.7..2.0). Sisa pemanas = max(0, (umur_tahun_standar / rasio * f_kering *
    f_dasar_terendam - usia_tahun) * f_mode_masak * f_listrik * f_perawatan)
    * 12.
  * Sisa lapisan = max(0, (umur_lapisan_tahun * f_lapisan * f_cara_cuci -
    usia_tahun) * f_mode_masak * f_perawatan) * 12.
  * Sisa kelistrikan = max(0, (umur_kelistrikan_tahun * f_kabel_panas *
    f_dasar_terendam * f_cara_cuci - usia_kelistrikan_tahun) * f_listrik) * 12;
    usia kelistrikan dihitung sejak tanggal penggantian bila pernah ganti part.
    Bila frekuensi masak 0, pemanas & kelistrikan dianggap nonaktif (9999).
  * Tambahan: jadwal perawatan (kerak, pelapis, kabel/thermostat) dan
    perkiraan pemakaian listrik bulanan (kWh dan rupiah).
- Laptop (komponen: baterai, pendinginan, storage, software, performa):
  * Baterai: rumus siklus yang sama dengan HP ditambah pengali kalender;
    selalu tercolok mengurangi siklus (bypass_siklus_tercolok), charge limiter
    menurunkan stres kalender, dan kondisi tercolok tanpa limiter memperbesar
    stres kalender. Batas SoH layak laptop 50%.
  * Pendinginan: max(0, (umur_termal_kelas * f_kipas * f_overheat -
    usia_tahun) * f_interval_pembersihan_termal) * 12.
  * Storage: max(0, (umur_storage - usia_tahun) * faktor_sisa_storage) * 12
    (SSD 8 tahun, HDD 5 tahun; dikurangi bila ruang hampir penuh).
  * Software: 0 bila OS tidak lagi update; selain itu sisa bulan sampai akhir
    dukungan (tahun_rilis + masa_update_os_tahun).
  * Performa: max(0, (umur_performa_kelas * faktor_fisik * faktor_gejala -
    usia_tahun) * faktor_ram * faktor_beban_performa) * 12.
  * Tambahan: simulasi ganti baterai (sisa tanpa vs dengan baterai baru 100%)
    dan jadwal perawatan (kipas, thermal paste, storage).

Fitur pendukung
---------------
- parse_battery_report_xml() dan deteksi_perangkat_lokal(): membaca merek,
  model, RAM, sisa storage, dan SoH baterai dari sistem lokal (Windows/macOS/
  Linux) tanpa pustaka eksternal.
- PengelolaFile: membaca/memvalidasi JSON dengan nilai cadangan bila rusak,
  menambah/memperbarui/menghapus model, serta menulis berkas secara atomik
  (tulis ke .tmp lalu os.replace) agar data tidak korup bila gagal di tengah.
- evaluasi_banyak_barang(): contoh pemanggilan polimorfik hitung_sisa_umur().

Catatan: seluruh bobot dan ambang di faktor.json adalah asumsi berbasis aturan
kelompok dan belum dikalibrasi dengan data kerusakan nyata.
"""

# =============================================================================
# BAGIAN 1 — IMPOR & KONSTANTA GLOBAL
# Isi bagian ini:
# - Impor pustaka standar Python saja (copy, ctypes, json, math, os, platform,
#   re, shutil, subprocess, tempfile, xml.etree.ElementTree, datetime, typing).
#   Tidak ada pustaka pihak ketiga sehingga program berjalan di instalasi
#   Python biasa.
# - HARI_PER_BULAN = 30.44 : rata-rata panjang bulan untuk konversi hari <-> bulan.
# - BULAN_PER_TAHUN = 12.0 : konversi tahun <-> bulan.
# - BATAS_TIDAK_MEMBATASI_DEFAULT = 9999 : nilai "komponen tidak membatasi"
#   (mis. elemen pemanas saat frekuensi memasak 0 kali/hari).
# - BATAS_BAWAH_LAJU_EMPIRIS = 0.65 : laju turun baterai hasil hitungan SoH
#   minimal 0.65x laju teori, mencegah prediksi umur tak terbatas saat SoH ~100%.
# - BATAS_NGECAS_PER_HARI = 20 : batas wajar jumlah ngecas per hari.
# - BATAS_ATAS_DEFAULT : batas atas wajar untuk berbagai input angka (usia,
#   frekuensi masak, RAM, daya, siklus, dll.); dipakai validasi form dan
#   validasi spesifikasi model baru.
# - POLA_RIBUAN : pola regex untuk membaca angka ribuan gaya Indonesia
#   ("12.000" atau "12.000,5") menjadi 12000 / 12000.5.
# =============================================================================

from __future__ import annotations

import copy
import ctypes
import json
import math
import os
import platform
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from datetime import date
from typing import Any

HARI_PER_BULAN = 30.44
BATAS_BAWAH_LAJU_EMPIRIS = 0.65  # Laju empiris minimal 0.65x teori agar SoH ~100% tidak memprediksi umur tak terbatas.
BULAN_PER_TAHUN = 12.0
BATAS_TIDAK_MEMBATASI_DEFAULT = 9999.0
BATAS_NGECAS_PER_HARI = 20.0

BATAS_ATAS_DEFAULT = {
    "usia_tahun": 100.0, "frekuensi_masak_hari": 20.0, "bulan_rawat": 600.0, "bulan_termal": 1200.0,
    "daya_watt": 5000.0, "kapasitas_liter": 20.0, "ram_gb": 512.0, "siklus_ke_70": 10_000.0,
    "kapasitas_mah": 30_000.0, "kapasitas_wh": 250.0, "umur_tahun_standar": 30.0,
    "interval_rawat_bulan": 60.0, "bulan_aus": 600.0,
}

POLA_RIBUAN = re.compile(r"^\d{1,3}(\.\d{3})+(,\d+)?$")


# =============================================================================
# BAGIAN 2 — VALIDASI & KONVERSI INPUT
# Semua isian form GUI masih berupa teks. Fungsi di bagian ini mengubah teks
# menjadi angka/persen/boolean yang tervalidasi dan memberi pesan kesalahan
# yang jelas ("... tidak boleh kosong", "... harus berupa angka", dst.).
# Isi:
# - parse_angka(nilai, nama_field, ...) : teks/angka -> float. Menerima koma
#   atau titik desimal, opsi ribuan (titik = pemisah ribuan), izinkan_kosong
#   (kembalikan None), izinkan_negatif, dan batas maksimum. Menolak NaN/Inf
#   serta memberi ValueError berisi nama field bila tidak valid.
# - parse_persen(...) : parse_angka dengan rentang 0..100.
# - parse_bool(...) : bool, angka, atau teks ("ya"/"true"/"1"/"yes"/"aktif"
#   dan kebalikannya) -> True/False; teks tak dikenal memakai default.
# - normalisasi_ya_tidak(...) : menyeragamkan bool/teks menjadi "ya"/"tidak".
# =============================================================================


def parse_angka(
    nilai: Any, nama_field: str = "Input", izinkan_negatif: bool = False,
    izinkan_kosong: bool = False, ribuan: bool = False, maks: float | None = None,
) -> float | None:
    """Mengubah teks (koma atau titik desimal) atau angka menjadi float tervalidasi.

    Parameter:
    - nilai : teks atau angka dari form/JSON. Teks "1,5" dan "1.5" dibaca 1.5.
    - nama_field : nama kolom untuk pesan kesalahan, mis. "Jumlah ngecas per hari".
    - izinkan_negatif : bila False (default), angka negatif ditolak.
    - izinkan_kosong : bila True, teks kosong/None mengembalikan None; bila
      False, memunculkan ValueError "... tidak boleh kosong".
    - ribuan : bila True, teks seperti "12.000" atau "12.000,5" dibaca 12000 /
      12000.5 (titik = pemisah ribuan gaya Indonesia), cocok untuk daya watt,
      mAh, dan siklus.
    - maks : batas atas opsional; angka di atasnya ditolak ("di luar batas wajar").

    Nilai NaN/Inf dan teks yang bukan angka juga ditolak dengan ValueError.
    """
    if nilai is None or (isinstance(nilai, str) and nilai.strip() == ""):
        if izinkan_kosong:
            return None
        raise ValueError(f"{nama_field} tidak boleh kosong.")
    try:
        if isinstance(nilai, str):
            teks = nilai.strip()
            if ribuan and POLA_RIBUAN.match(teks):
                teks = teks.replace(".", "")
            angka = float(teks.replace(",", "."))
        else:
            angka = float(nilai)
    except (TypeError, ValueError) as err:
        raise ValueError(f"{nama_field} harus berupa angka yang valid.") from err
    if math.isnan(angka) or math.isinf(angka):
        raise ValueError(f"{nama_field} bukan angka yang valid.")
    if not izinkan_negatif and angka < 0:
        raise ValueError(f"{nama_field} tidak boleh bernilai negatif.")
    if maks is not None and angka > maks:
        raise ValueError(f"{nama_field} di luar batas wajar (maksimal {maks:g}).")
    return angka


def parse_persen(nilai: Any, nama_field: str, izinkan_kosong: bool = False) -> float | None:
    """Memvalidasi angka persentase pada rentang 0 sampai 100.

    Mengembalikan float 0..100, atau None bila izinkan_kosong=True dan input
    kosong. Dipakai untuk SoH, persen ngecas, sisa storage, dan pemakaian RAM.
    """
    return parse_angka(nilai, nama_field, izinkan_negatif=False, izinkan_kosong=izinkan_kosong, maks=100.0)


def parse_bool(nilai: Any, default: bool = False) -> bool:
    """Mengonversi boolean, angka, atau teks menjadi True/False secara aman.

    Teks yang dianggap True: "ya", "true", "1", "yes", "y", "aktif".
    Teks yang dianggap False: "tidak", "false", "0", "no", "n", "", "nonaktif".
    Teks lain atau None memakai nilai default. Dipakai untuk centang form
    (pernah jatuh, charger tercolok, dll.) yang bisa datang sebagai bool/teks.
    """
    if isinstance(nilai, bool):
        return nilai
    if nilai is None:
        return default
    if isinstance(nilai, (int, float)):
        return bool(nilai)
    teks = str(nilai).strip().casefold()
    if teks in ("ya", "true", "1", "yes", "y", "aktif"):
        return True
    if teks in ("tidak", "false", "0", "no", "n", "", "nonaktif"):
        return False
    return default


def normalisasi_ya_tidak(nilai: Any, default: str = "tidak") -> str:
    """Menyeragamkan boolean atau teks menjadi string "ya"/"tidak".

    True -> "ya", False -> "tidak", None -> default, selain itu teks aslinya
    dirapikan (strip + huruf kecil) agar perbandingan seperti == "ya" konsisten.
    """
    if isinstance(nilai, bool):
        return "ya" if nilai else "tidak"
    return default if nilai is None else str(nilai).strip().casefold()


# =============================================================================
# BAGIAN 3 — PERHITUNGAN TANGGAL, USIA, JADWAL & FORMAT ANGKA
# Rumus bantu yang dipakai banyak model. Isi:
# - hari_ke_bulan(hari) / tahun_ke_bulan(tahun) : konversi satuan waktu
#   (1 bulan = 30.44 hari, 1 tahun = 12 bulan).
# - hitung_usia_tanggal(bulan, tahun, ...) : validasi bulan (1-12) & tahun
#   (1980..tahun acuan+10), tanggal mulai tidak boleh di masa depan; hasil
#   (tanggal 1 bulan itu, jumlah hari sampai tanggal acuan).
# - hitung_usia_komponen_hari(...) : usia komponen dalam hari. Jika pengguna
#   mencentang "pernah ganti ...", usia dihitung sejak tanggal penggantian dan
#   tidak boleh lebih awal dari tanggal mulai dipakai.
# - format_rupiah(nominal) : angka -> "Rp1.234.567" (pemisah titik, minimal 0).
# - usia_siklus_bulan(usia, batas) : posisi bulan berjalan dalam satu siklus
#   perawatan berkala (mis. usia 14 bln, batas 12 -> 2 bln sejak servis).
# - buat_item_jadwal(nama, berjalan, batas, ...) : satu baris jadwal komponen
#   aus berisi nama, sisa bulan, dan status ("Masih Aman", "Mendekati Jadwal"
#   bila sisa <= 1 bulan, atau pesan khusus bila sudah lewat jadwal).
# =============================================================================


def hari_ke_bulan(hari: float) -> float:
    """Mengonversi satuan hari menjadi bulan (1 bulan = 30.44 hari)."""
    return hari / HARI_PER_BULAN


def tahun_ke_bulan(tahun: float) -> float:
    """Mengonversi satuan tahun menjadi bulan (1 tahun = 12 bulan)."""
    return tahun * BULAN_PER_TAHUN


def hitung_usia_tanggal(bulan: Any, tahun: Any, nama_field: str = "Tanggal mulai", tanggal_acuan: date | None = None) -> tuple[date, int]:
    """Menghitung usia (hari) dari bulan/tahun mulai sampai tanggal acuan.

    Aturannya:
    - bulan harus bulat 1..12; tahun harus bulat 1980..(tahun acuan + 10);
    - tanggal mulai dianggap tanggal 1 pada bulan/tahun tersebut;
    - tanggal mulai di masa depan ditolak dengan ValueError;
    - hasilnya tuple (tanggal_mulai, jumlah_hari_sampai_acuan).
    """
    acuan = tanggal_acuan or date.today()
    bulan_val = parse_angka(bulan, f"Bulan {nama_field}")
    tahun_val = parse_angka(tahun, f"Tahun {nama_field}")
    assert bulan_val is not None and tahun_val is not None
    if not bulan_val.is_integer() or not tahun_val.is_integer():
        raise ValueError(f"Bulan dan tahun {nama_field} harus bilangan bulat.")
    bulan_int, tahun_int = int(bulan_val), int(tahun_val)
    if not (1 <= bulan_int <= 12):
        raise ValueError(f"Bulan {nama_field} harus di antara 1 sampai 12.")
    if not (1980 <= tahun_int <= acuan.year + 10):
        raise ValueError(f"Tahun {nama_field} di luar rentang wajar (1980 - {acuan.year + 10}).")
    tanggal_mulai = date(tahun_int, bulan_int, 1)
    if tanggal_mulai > acuan:
        raise ValueError(f"Tanggal {nama_field} tidak boleh di masa depan.")
    return tanggal_mulai, (acuan - tanggal_mulai).days


def hitung_usia_komponen_hari(
    data_input: dict[str, Any], tanggal_mulai: date, usia_hari: int, tanggal_acuan: date,
    kunci_toggle: str = "pernah_ganti_baterai", kunci_bulan: str = "bulan_ganti_baterai",
    kunci_tahun: str = "tahun_ganti_baterai", label_tanggal: str = "ganti baterai",
) -> int:
    """Menghitung usia komponen (hari) sejak mulai dipakai atau sejak ganti part.

    Bila kunci toggle (default "pernah_ganti_baterai") bernilai False, usia
    komponen = usia_hari (usia barang). Bila True, bulan/tahun penggantian
    divalidasi lewat hitung_usia_tanggal() dan tanggalnya tidak boleh lebih awal
    dari tanggal mulai dipakai. Dipakai untuk baterai HP/Laptop dan kelistrikan
    Panci Listrik (dengan kunci "pernah_ganti_part").
    """
    if not parse_bool(data_input.get(kunci_toggle, False)):
        return usia_hari
    tanggal_ganti, usia_ganti = hitung_usia_tanggal(data_input.get(kunci_bulan), data_input.get(kunci_tahun), label_tanggal, tanggal_acuan)
    if tanggal_ganti < tanggal_mulai:
        raise ValueError(f"Tanggal {label_tanggal} tidak boleh lebih awal dari tanggal mulai dipakai.")
    return usia_ganti


def format_rupiah(nominal: float) -> str:
    """Memformat angka rupiah bulat dengan pemisah ribuan titik (mis. Rp1.500.000)."""
    return f"Rp{round(max(0.0, nominal)):,}".replace(",", ".")


def usia_siklus_bulan(usia_bulan: float, batas_bulan: float) -> float:
    """Mengembalikan bulan berjalan dalam suatu siklus perawatan berkala.

    Contoh: usia 14 bulan dengan batas 12 bulan -> 2 bulan (artinya 2 bulan
    sejak servis terakhir). Bila usia tepat kelipatan batas, hasilnya batas
    itu sendiri (dianggap baru saja selesai satu siklus). Usia atau batas <= 0
    menghasilkan 0.
    """
    if usia_bulan <= 0 or batas_bulan <= 0:
        return 0.0
    mod = usia_bulan % batas_bulan
    return batas_bulan if abs(mod) < 1e-6 else mod


def buat_item_jadwal(nama: str, berjalan: float, batas: float, pesan_habis: str = "Segera Rawat", ambang_waspada: float = 1.0) -> dict[str, str]:
    """Menyusun satu baris jadwal perawatan komponen aus.

    sisa = max(0, batas - berjalan). Status:
    - pesan_habis (default "Segera Rawat") bila sisa <= 0;
    - "Mendekati Jadwal" bila 0 < sisa <= ambang_waspada (default 1 bulan);
    - "Masih Aman" bila sisa > ambang_waspada.
    Hasil berupa dict {"nama", "sisa" (teks "x.x bln"), "status"} untuk GUI.
    """
    sisa = max(0.0, batas - berjalan)
    status = pesan_habis if sisa <= 0 else ("Mendekati Jadwal" if sisa <= ambang_waspada else "Masih Aman")
    return {"nama": nama, "sisa": f"{sisa:.1f} bln", "status": status}


# =============================================================================
# BAGIAN 4 — PEMBACAAN FAKTOR & PENGGABUNGAN STRESOR
# Jembatan antara faktor.json dan rumus perhitungan. Isi:
# - ambil_nilai_tabel(tabel, kunci, nama_field, default_kunci) : mengambil
#   pengali berdasarkan pilihan pengguna (suhu, charger, mode masak, dll.);
#   error jelas bila pilihan tidak ada di tabel.
# - ambil_ambang_status(faktor, kategori) : ambang Aman/Waspada. Memakai
#   "status_per_kategori" bila ada (mis. panci: Aman > 18 bulan), fallback ke
#   "status" umum (Aman > 24 bulan, Waspada >= 6 bulan).
# - kunci_storage(sisa_persen) : memetakan sisa ruang ke tiga rentang
#   (>30%, 15-30%, <15%).
# - ambil_faktor_storage(...) : mengambil pengali dari rentang tersebut.
# - gabung_stresor(daftar_faktor, redaman=0.55) : menggabungkan banyak stresor
#   (faktor > 1 mempercepat aus, < 1 memperlambat). Stresor terberat dihitung
#   penuh, kelebihan stresor lain ditambahkan dengan redaman 0.55 agar penalti
#   tidak berlipat berlebihan; faktor peringan (<1) dikalikan penuh.
#   Contoh: [1.2, 1.1, 0.9] -> (1.2 + 0.55*0.1) * 0.9 = 1.1295.
# =============================================================================


def ambil_nilai_tabel(tabel: dict[str, Any], kunci: str, nama_field: str, default_kunci: str | None = None) -> float:
    """Mengambil pengali (float) dari tabel faktor berdasarkan pilihan pengguna.

    Contoh: suhu "hangat" -> tabel["hangat"] (1.15). Bila kunci tidak ada,
    dipakai default_kunci bila diberikan; bila tetap tidak ada, ValueError
    dengan pesan pilihan tidak valid.
    """
    if kunci in tabel:
        return float(tabel[kunci])
    if default_kunci is not None and default_kunci in tabel:
        return float(tabel[default_kunci])
    raise ValueError(f"Pilihan {nama_field} '{kunci}' tidak valid.")


def ambil_ambang_status(faktor: dict[str, Any], kategori: str) -> dict[str, float]:
    """Mengambil ambang status (aman_di_atas_bulan, waspada_di_atas_bulan).

    Urutan pencarian: blok "status_per_kategori"[kategori] bila lengkap,
    selain itu blok "status" umum; bila faktor kosong dipakai default
    {"aman_di_atas_bulan": 24, "waspada_di_atas_bulan": 6}.
    """
    khusus = (faktor or {}).get("status_per_kategori", {}).get(kategori)
    if isinstance(khusus, dict) and "aman_di_atas_bulan" in khusus and "waspada_di_atas_bulan" in khusus:
        return khusus
    return (faktor or {}).get("status", {"aman_di_atas_bulan": 24, "waspada_di_atas_bulan": 6})


def kunci_storage(sisa_persen: float) -> str:
    """Memetakan sisa ruang storage (%) ke kunci rentang di faktor.json.

    Aturannya: > 30% -> "di_atas_30"; 15%..30% (termasuk 15 dan 30) ->
    "antara_15_30"; < 15% -> "di_bawah_15".
    """
    return "di_atas_30" if sisa_persen > 30 else ("antara_15_30" if sisa_persen >= 15 else "di_bawah_15")


def ambil_faktor_storage(sisa_persen: float, tabel_storage: dict[str, float]) -> float:
    """Mengambil pengali storage sesuai rentang sisa ruang (>30%, 15-30%, <15%).

    Makin sedikit ruang tersisa, makin kecil pengali umur performa (makin cepat
    terasa lambat karena storage hampir penuh).
    """
    return tabel_storage[kunci_storage(sisa_persen)]


def gabung_stresor(daftar_faktor: list[float], redaman: float = 0.55) -> float:
    """Menggabungkan beberapa faktor stresor secara sub-linear agar penalti ganda tidak meledak.

    Stresor terberat (faktor > 1 terbesar) dihitung penuh; kelebihan stresor
    lain hanya ditambahkan sebesar redaman (0.55). Faktor peringan (< 1) tetap
    dikalikan penuh. Jika semua faktor <= 1, semuanya dikalikan biasa.

    Contoh: [1.2, 1.1, 0.9] -> stresor terberat 1.2, kelebihan lain 0.1,
    gabungan = (1.2 + 0.55 * 0.1) * 0.9 = 1.1295. Tanpa redaman hasilnya
    akan 1.2 * 1.1 * 0.9 = 1.188.
    """
    if not daftar_faktor:
        return 1.0
    maks = max(daftar_faktor)
    if maks > 1.0:
        # Stresor terberat dihitung penuh, selebihnya ditambahkan secara teredam.
        penalti_tambahan = sum(max(0.0, f - 1.0) for f in daftar_faktor) - (maks - 1.0)
        gabungan = maks + redaman * penalti_tambahan
        # Setiap faktor peringan (< 1) ikut dikalikan, bukan hanya yang terkecil.
        for f in daftar_faktor:
            if f < 1.0:
                gabungan *= f
        return gabungan
    hasil = 1.0
    for f in daftar_faktor:
        hasil *= f
    return hasil


# =============================================================================
# BAGIAN 5 — VALIDASI & PENCARIAN SPESIFIKASI MODEL
# Menyiapkan dan memeriksa data acuan model. Isi:
# - validasi_spesifikasi(...) : memastikan kolom angka penting ada, berupa
#   angka valid, dan > 0 (mencegah pembagian nol saat menghitung).
# - hitung_akhir_dukungan(tahun_rilis, masa_tahun, bulan_rilis) : tanggal akhir
#   dukungan (tahun rilis + masa update; bulan 1 bila bulan rilis kosong).
# - parse_jumlah_ngecas(nilai) : validasi 0..20 kali per hari.
# - validasi_spesifikasi_baru(kategori, spec_input) : memeriksa & menormalkan
#   isian tab "Tambah Model" (kolom wajib/opsional, bilangan bulat, rentang
#   nilai, opsi kelas/storage, angka ribuan) sebelum disimpan. Kolom opsional
#   yang kosong dilewati.
# - cari_kunci_casefold(mapping, target) : mencari kunci tanpa peka huruf
#   besar-kecil; None bila tidak ketemu.
# - cari_spesifikasi(data_model, kategori, merek, model) : mengembalikan
#   (merek kanonik, model kanonik, spesifikasi atau None).
# - hitung_faktor_fisik(pasangan_kondisi, tabel_fisik) : mengalikan pengali
#   kerusakan fisik yang aktif (mis. pernah jatuh, kena air, overheat).
# =============================================================================


def validasi_spesifikasi(spesifikasi: dict[str, Any], kunci_positif: tuple[str, ...], nama_perangkat: str) -> None:
    """Memastikan kolom angka penting pada spesifikasi ada, valid, dan > 0.

    Dipakai saat konstruktor kategori membaca spesifikasi model. Kunci yang
    diperiksa diberikan lewat kunci_positif (mis. "siklus_ke_70", "tahun_rilis",
    "masa_update_tahun"). Nilai kosong, bukan angka, tak hingga, atau <= 0
    memunculkan ValueError yang menyebut nama perangkat dan kolomnya.
    """
    for kunci in kunci_positif:
        try:
            nilai = float(spesifikasi[kunci])
        except KeyError as err:
            raise ValueError(f"Spesifikasi {nama_perangkat} tidak memiliki kolom '{kunci}'. Periksa data_model.json.") from err
        except (TypeError, ValueError) as err:
            raise ValueError(f"Kolom '{kunci}' pada spesifikasi {nama_perangkat} bukan angka valid.") from err
        if not math.isfinite(nilai) or nilai <= 0:
            raise ValueError(f"Kolom '{kunci}' pada spesifikasi {nama_perangkat} harus lebih dari 0.")


def hitung_akhir_dukungan(tahun_rilis: Any, masa_tahun: Any, bulan_rilis: Any = None) -> date:
    """Menghitung tanggal berakhirnya dukungan software/OS.

    Rumus: tahun_rilis + masa_tahun pada tanggal 1 bulan_rilis. Bila bulan_rilis
    kosong atau tidak valid (di luar 1..12), dipakai bulan 1. Contoh:
    rilis 2024, masa update 2 tahun, bulan rilis 9 -> 1 September 2026.
    """
    bulan = 1 if bulan_rilis is None else int(bulan_rilis)
    return date(int(tahun_rilis) + int(masa_tahun), bulan if 1 <= bulan <= 12 else 1, 1)


def parse_jumlah_ngecas(nilai: Any) -> float:
    """Memvalidasi jumlah ngecas per hari (0 sampai 20 kali) agar tetap wajar.

    Mengembalikan float; nilai negatif atau > 20 ditolak dengan ValueError.
    """
    angka = parse_angka(nilai, "Jumlah ngecas per hari", maks=BATAS_NGECAS_PER_HARI)
    assert angka is not None
    return angka


def validasi_spesifikasi_baru(kategori: str, spec_input: dict[str, Any]) -> dict[str, Any]:
    """Memvalidasi & menormalkan input spesifikasi model baru sebelum disimpan.

    Kolom per kategori:
    - hp : wajib kelas (entry/mid/flagship), tahun_rilis, masa_update_tahun,
      siklus_ke_70; opsional kapasitas_mah, bulan_rilis.
    - panci_listrik : wajib kelas (low-watt/standar/jumbo), daya_watt,
      umur_tahun_standar, interval_rawat_bulan; opsional kapasitas_liter,
      lapisan_pabrik (teks bebas).
    - laptop : wajib kelas (basic/mid/premium), tahun_rilis, ram_gb_standar,
      tipe_storage_standar (SSD/HDD), siklus_ke_70, masa_update_os_tahun;
      opsional kapasitas_wh, bulan_rilis.

    Aturan: kolom wajib tidak boleh kosong; beberapa kolom harus bilangan bulat
    dan > 0; tahun rilis 1980..2100; bulan rilis 1..12; masa update maks. 50
    tahun; teks angka seperti "12.000" dibaca ribuan bila kolomnya mendukung
    (kapasitas_mah, siklus_ke_70, daya_watt). Hasilnya dictionary bersih berisi
    kolom valid saja (kolom opsional kosong dilewati) siap ditulis ke
    data_model.json.
    """
    if kategori not in ("hp", "panci_listrik", "laptop"):
        raise ValueError(f"Kategori '{kategori}' tidak valid.")

    skema_validasi = {
        "hp": {
            "wajib": ("kelas", "tahun_rilis", "masa_update_tahun", "siklus_ke_70"),
            "opsional": ("kapasitas_mah", "bulan_rilis"),
            "bulat": {"tahun_rilis", "bulan_rilis", "kapasitas_mah", "siklus_ke_70", "masa_update_tahun"},
            "ribuan": {"kapasitas_mah", "siklus_ke_70"},
            "combo": {"kelas": ("entry", "mid", "flagship")},
        },
        "panci_listrik": {
            "wajib": ("kelas", "daya_watt", "umur_tahun_standar", "interval_rawat_bulan"),
            "opsional": ("kapasitas_liter",),
            "bulat": {"daya_watt", "interval_rawat_bulan"},
            "ribuan": {"daya_watt"},
            "combo": {"kelas": ("low-watt", "standar", "jumbo")},
        },
        "laptop": {
            "wajib": ("kelas", "tahun_rilis", "ram_gb_standar", "tipe_storage_standar", "siklus_ke_70", "masa_update_os_tahun"),
            "opsional": ("kapasitas_wh", "bulan_rilis"),
            "bulat": {"tahun_rilis", "bulan_rilis", "kapasitas_wh", "ram_gb_standar", "siklus_ke_70", "masa_update_os_tahun"},
            "ribuan": {"siklus_ke_70"},
            "combo": {"kelas": ("basic", "mid", "premium"), "tipe_storage_standar": ("SSD", "HDD")},
        },
    }[kategori]

    hasil: dict[str, Any] = {}
    for kunci in skema_validasi["wajib"] + skema_validasi["opsional"]:
        nilai_raw = spec_input.get(kunci)
        if kunci in skema_validasi["combo"]:
            opsi = skema_validasi["combo"][kunci]
            teks = str(nilai_raw or "").strip()
            if teks not in opsi:
                raise ValueError(f"Pilihan '{kunci}' harus salah satu dari {', '.join(opsi)}.")
            hasil[kunci] = teks
            continue

        angka = parse_angka(
            nilai_raw, kunci, izinkan_kosong=(kunci in skema_validasi["opsional"]),
            ribuan=(kunci in skema_validasi["ribuan"]),
            maks=BATAS_ATAS_DEFAULT.get("ram_gb" if kunci == "ram_gb_standar" else kunci),
        )
        if angka is None:
            continue
        if angka <= 0:
            raise ValueError(f"{kunci} harus lebih dari 0.")
        if kunci in skema_validasi["bulat"] and not angka.is_integer():
            raise ValueError(f"{kunci} harus berupa bilangan bulat.")
        if kunci == "bulan_rilis" and not (1 <= angka <= 12):
            raise ValueError("Bulan rilis harus di antara 1 sampai 12.")
        if kunci == "tahun_rilis" and not (1980 <= angka <= 2100):
            raise ValueError("Tahun rilis harus di antara 1980 sampai 2100.")
        if kunci in ("masa_update_tahun", "masa_update_os_tahun") and angka > 50:
            raise ValueError(f"{kunci} maksimal 50 tahun.")
        hasil[kunci] = int(angka) if angka.is_integer() else angka

    lapisan_teks = str(spec_input.get("lapisan_pabrik") or "").strip()
    if kategori == "panci_listrik" and lapisan_teks:
        hasil["lapisan_pabrik"] = lapisan_teks
    return hasil


def cari_kunci_casefold(mapping: dict[str, Any], target: Any) -> str | None:
    """Mencari kunci dictionary tanpa peka huruf besar-kecil/spasi.

    Mengembalikan kunci asli (sesuai penulisan di data) atau None bila tidak
    ada. Contoh: "samsung" menemukan kunci "Samsung".
    """
    if not isinstance(mapping, dict):
        return None
    kunci_target = str(target or "").strip().casefold()
    if not kunci_target:
        return None
    return next((str(k) for k in mapping if str(k).strip().casefold() == kunci_target), None)


def cari_spesifikasi(data_model: dict[str, Any], kategori: str, merek: Any, model: Any) -> tuple[str, str, dict[str, Any] | None]:
    """Mencari model di data_model tanpa peka huruf besar-kecil.

    Mengembalikan tuple (merek_kanonik, model_kanonik, spesifikasi):
    - bila merek & model ditemukan: nama asli keduanya + dict spesifikasi;
    - bila merek ditemukan tapi model tidak: nama merek asli, model sesuai
      input, None;
    - bila merek tidak ditemukan: merek & model sesuai input, None.
    """
    kat_map = data_model.get(kategori, {})
    merek_bersih, model_bersih = str(merek or "").strip(), str(model or "").strip()
    merek_asli = cari_kunci_casefold(kat_map, merek_bersih)
    if merek_asli is None:
        return merek_bersih, model_bersih, None
    model_asli = cari_kunci_casefold(kat_map[merek_asli], model_bersih)
    return (merek_asli, model_bersih, None) if model_asli is None else (merek_asli, model_asli, kat_map[merek_asli][model_asli])


def hitung_faktor_fisik(pasangan_kondisi: list[tuple[bool, str]], tabel_fisik: dict[str, float]) -> float:
    """Mengalikan pengali untuk setiap kondisi fisik yang aktif.

    pasangan_kondisi berisi (aktif: bool, kunci: str); hanya pasangan dengan
    aktif=True yang dikalikan, mis. [(True, "jatuh"), (False, "air")] -> tabel["jatuh"].
    """
    pengali = 1.0
    for aktif, kunci in pasangan_kondisi:
        if aktif:
            pengali *= tabel_fisik[kunci]
    return pengali


# =============================================================================
# BAGIAN 6 — STRUKTUR HASIL & KELAS DASAR BARANG
# Dua kelas inti yang dipakai semua kategori:
# - HasilEstimasi : wadah data hasil (identitas barang, sisa_bulan, status,
#   pembatas_utama, keyakinan, saran, komponen, catatan_khusus, peringatan)
#   plus atribut tambahan yang diisi kategori/GUI: komponen_aus (jadwal
#   perawatan), rekomendasi_part, potensi_rusak, info_listrik, dan hasil
#   simulasi ganti baterai.
# - Barang : kelas induk (abstrak) seluruh kategori. Menyimpan kategori, merek,
#   model, usia_bulan, faktor, model_ada, ada_data_kosong, catatan_khusus,
#   peringatan. Alur utama hitung_sisa_umur():
#     1) hitung_komponen()  -> di-override kelas anak; mengembalikan
#        {nama_komponen: sisa_bulan}.
#     2) _tentukan_sisa_efektif() -> pilih komponen aktif dengan sisa terkecil
#        (pembatas utama). Bila 0 bulan dan masih ada komponen positif lain,
#        sisa efektif memakai komponen positif terlama sebagai pengganti
#        dengan status tetap "Segera Cek/Ganti".
#     3) tentukan_status() -> bandingkan sisa dengan ambang faktor.json.
#     4) tentukan_keyakinan() -> Rendah (model tak terdaftar), Sedang (ada
#        input opsional kosong atau SoH kosong), Tinggi (lengkap).
#     5) _saran_relevan() -> saran untuk pembatas & komponen habis, disaring
#        oleh _saran_tidak_relevan() milik kelas anak.
#     6) _ambil_rekomendasi_part() -> maks. 4 part, kelompok relevan lebih
#        dulu, nama/harga disesuaikan part_resmi_merek per merek, dua kelompok
#        teratas berstatus "Prioritas", sisanya "Preventif".
#     7) _ambil_potensi_rusak() -> opsi pemanfaatan ulang dari faktor.json.
#   Metode bantu kelas ini memuat rumus baterai bersama (_hitung_dod_baterai,
#   _kalibrasi_laju_baterai, _hitung_komponen_baterai), sisa umur software,
#   simulasi ganti baterai, dan siklus pembersihan storage.
# =============================================================================


class HasilEstimasi:
    """Wadah data hasil estimasi yang dikembalikan hitung_sisa_umur().

    Atribut wajib (diisi lewat __init__): kategori, merek, model, sisa_bulan,
    status, pembatas_utama, keyakinan, saran, komponen, catatan_khusus,
    peringatan. Atribut tambahan (diisi kategori/GUI): komponen_aus,
    rekomendasi_part, potensi_rusak, info_listrik, sisa_tanpa_ganti_baterai,
    sisa_dengan_ganti_baterai, saran_ganti_baterai, dan data_input (isian form
    asli, ditempel GUI setelah hitung).
    """

    def __init__(
        self, kategori: str, merek: str, model: str, sisa_bulan: float, status: str,
        pembatas_utama: str, keyakinan: str, saran: list[str], komponen: dict[str, float],
        catatan_khusus: list[str] | None = None, peringatan: list[str] | None = None,
    ) -> None:
        """Menyimpan data hasil estimasi yang nanti ditampilkan oleh GUI.

        Parameter wajib berasal dari proses hitung: identitas barang (kategori,
        merek, model), sisa_bulan, status, pembatas_utama, keyakinan, daftar
        saran, dan dictionary komponen {nama: sisa_bulan}. catatan_khusus dan
        peringatan opsional (default list kosong).

        Atribut tambahan mula-mula kosong/None lalu diisi kelas kategori:
        komponen_aus (jadwal perawatan), rekomendasi_part, potensi_rusak,
        info_listrik, sisa_tanpa_ganti_baterai, sisa_dengan_ganti_baterai,
        dan saran_ganti_baterai.
        """
        self.kategori, self.merek, self.model = kategori, merek, model
        self.sisa_bulan, self.status, self.pembatas_utama = sisa_bulan, status, pembatas_utama
        self.keyakinan, self.saran, self.komponen = keyakinan, saran, komponen
        self.catatan_khusus = catatan_khusus or []
        self.peringatan = peringatan or []
        self.komponen_aus: list[dict[str, str]] = []
        self.rekomendasi_part: list[dict[str, str]] = []
        self.potensi_rusak: list[dict[str, str]] = []
        self.info_listrik: str | None = None
        self.sisa_tanpa_ganti_baterai: float | None = None
        self.sisa_dengan_ganti_baterai: float | None = None
        self.saran_ganti_baterai: str | None = None


class Barang:
    """Kelas induk (abstrak) seluruh kategori dengan alur estimasi terstandar.

    Kelas anak (HP, PanciListrik, Laptop) wajib meng-override hitung_komponen()
    yang mengembalikan {nama_komponen: sisa_bulan}. Metode hitung_sisa_umur()
    di kelas ini menjalankan alur umum yang sama untuk semua kategori:
    cari pembatas utama -> tentukan sisa efektif -> status -> keyakinan ->
    saran -> rekomendasi part -> potensi pemanfaatan ulang.

    Metode yang boleh di-override kelas anak untuk menyesuaikan perilaku:
    perlu_keyakinan_sedang(), _saran_tidak_relevan(), _kunci_part_relevan(),
    hitung_komponen(), dan hitung_sisa_umur() (bila perlu menambah jadwal
    perawatan, info listrik, atau simulasi ganti baterai).
    """

    def __init__(
        self, kategori: str, merek: str, model: str, usia_bulan: float,
        faktor: dict[str, Any], model_ada: bool, ada_data_kosong: bool = False,
    ) -> None:
        """Menyimpan identitas barang, usia pakai (bulan), dan status kelengkapan data.

        Parameter:
        - kategori, merek, model : identitas barang (merek & model wajib diisi).
        - usia_bulan : usia pakai dalam bulan (dari tanggal mulai).
        - faktor : isi faktor.json (parameter aturan).
        - model_ada=False : model belum terdaftar di data_model.json sehingga
          tingkat keyakinan hasil menjadi "Rendah".
        - ada_data_kosong=True : masih ada input opsional yang dikosongkan
          (menurunkan keyakinan ke "Sedang").
        Menyiapkan juga catatan_khusus dan peringatan sebagai list kosong.
        """
        if not str(merek).strip() or not str(model).strip():
            raise ValueError("Merek dan model tidak boleh kosong.")
        self.kategori = kategori
        self.merek, self.model = str(merek).strip(), str(model).strip()
        self.usia_bulan, self.faktor = usia_bulan, faktor
        self.model_ada, self.ada_data_kosong = model_ada, ada_data_kosong
        self.catatan_khusus: list[str] = []
        self.peringatan: list[str] = []

    @staticmethod
    def _siapkan_usia_dan_model(
        kategori: str, merek: str, model: str, data_input: dict[str, Any],
        data_model: dict[str, Any], tanggal_acuan: date | None,
    ) -> tuple[date, date, int, str, str, dict[str, Any] | None]:
        """Menghitung usia pakai (hari) dari input dan mencari spesifikasi model.

        Mengembalikan tuple (tanggal_acuan, tanggal_mulai, usia_hari,
        merek_kanonik, model_kanonik, spesifikasi_atau_None). Tanggal acuan
        default hari ini; tanggal mulai divalidasi lewat hitung_usia_tanggal().
        """
        acuan = tanggal_acuan or date.today()
        tgl_mulai, usia_hari = hitung_usia_tanggal(data_input.get("bulan_mulai"), data_input.get("tahun_mulai"), "mulai dipakai", acuan)
        merek_b, model_b, spec = cari_spesifikasi(data_model, kategori, merek, model)
        return acuan, tgl_mulai, usia_hari, merek_b, model_b, spec

    def _bulan_rilis(self, spesifikasi: dict[str, Any] | None = None) -> int | None:
        """Mengambil bulan rilis (1..12) dari spesifikasi; None bila tidak ada/tidak valid."""
        spec = spesifikasi if spesifikasi is not None else getattr(self, "spesifikasi", {})
        try:
            bulan = int(spec.get("bulan_rilis"))
        except (TypeError, ValueError):
            return None
        return bulan if 1 <= bulan <= 12 else None

    def _resolusi_default_kelas(
        self, default_kat: dict[str, Any], tahun_mulai: int, data_input: dict[str, Any] | None, tanggal_acuan: date
    ) -> tuple[str, dict[str, Any], int]:
        """Menentukan kelas acuan & tahun rilis untuk model yang belum terdaftar.

        Jika input kelas kosong, "(default kelas)", "(sesuai model)", atau tidak
        dikenal, dipakai kelas_default dari faktor.json. Tahun rilis kosong
        memakai tahun_mulai; bila diisi harus bulat 1980..(tahun acuan + 1).
        Mengembalikan (nama_kelas, info_kelas_dict, tahun_rilis).
        """
        raw_kelas = str((data_input or {}).get("kelas") or "").strip()
        if raw_kelas in ("", "(default kelas)", "(sesuai model)") or not isinstance(default_kat.get(raw_kelas), dict):
            kelas = default_kat.get("kelas_default", "entry")
        else:
            kelas = raw_kelas
        info_kelas = default_kat.get(kelas, default_kat)

        tahun_val = parse_angka((data_input or {}).get("tahun_rilis"), "Tahun rilis acuan", izinkan_kosong=True)
        if tahun_val is None:
            tahun_rilis = tahun_mulai
        else:
            if not tahun_val.is_integer() or not (1980 <= int(tahun_val) <= tanggal_acuan.year + 1):
                raise ValueError(f"Tahun rilis acuan harus bilangan bulat antara 1980 dan {tanggal_acuan.year + 1}.")
            tahun_rilis = int(tahun_val)
        return kelas, info_kelas, tahun_rilis

    def _cek_tanggal_mulai_vs_rilis(self, tanggal_mulai: date, spesifikasi: dict[str, Any]) -> None:
        """Memberi peringatan bila tanggal mulai dipakai mendahului tanggal rilis model.

        Peringatan disimpan di self.peringatan (ditampilkan GUI sebagai
        "Peringatan Data") dan tidak menghentikan perhitungan.
        """
        tanggal_rilis = date(int(spesifikasi["tahun_rilis"]), self._bulan_rilis(spesifikasi) or 1, 1)
        if tanggal_mulai < tanggal_rilis:
            self.peringatan.append(
                f"Tanggal mulai dipakai ({tanggal_mulai.month:02d}/{tanggal_mulai.year}) lebih awal dari rilis model ({tanggal_rilis.month:02d}/{tanggal_rilis.year}). Periksa pilihan model atau tanggalnya."
            )

    def hitung_komponen(self) -> dict[str, float]:
        """Wajib di-override kelas anak: menghitung sisa umur tiap komponen (bulan).

        Mengembalikan dictionary {nama_komponen: sisa_bulan}, misalnya
        {"baterai": 18.2, "software": 26.5, "performa": 40.1}. Nilai 9999
        (batas nonaktif) berarti komponen tidak membatasi.
        """
        raise NotImplementedError("Kelas anak harus meng-override hitung_komponen().")

    def perlu_keyakinan_sedang(self) -> bool:
        """Menentukan apakah keyakinan turun ke Sedang karena input opsional kosong.

        Di kelas dasar hanya melihat ada_data_kosong; HP/Laptop menambah syarat
        SoH belum diisi.
        """
        return self.ada_data_kosong

    def _cari_pembatas_utama(self, komponen: dict[str, float]) -> tuple[str, float]:
        """Memilih komponen aktif dengan sisa bulan terkecil sebagai pembatas utama.

        Komponen dengan nilai >= batas_tidak_membatasi_bulan (default 9999)
        diabaikan. Bila semua komponen nonaktif, dipakai komponen pertama.
        Mengembalikan tuple (nama_komponen, sisa_bulan).
        """
        batas_nonaktif = self.faktor.get("batas_tidak_membatasi_bulan", BATAS_TIDAK_MEMBATASI_DEFAULT)
        aktif = [(n, v) for n, v in komponen.items() if v < batas_nonaktif]
        return min(aktif, key=lambda item: item[1]) if aktif else next(iter(komponen.items()))

    def tentukan_keyakinan(self) -> str:
        """Menentukan tingkat keyakinan estimasi: "Rendah", "Sedang", atau "Tinggi".

        Rendah bila model belum terdaftar; Sedang bila perlu_keyakinan_sedang()
        bernilai True (ada input opsional kosong / SoH kosong); selain itu Tinggi.
        """
        if not self.model_ada:
            return "Rendah"
        return "Sedang" if self.perlu_keyakinan_sedang() else "Tinggi"

    def tentukan_status(self, sisa_bulan: float) -> str:
        """Memetakan sisa bulan ke status Aman, Waspada, atau Segera Cek/Ganti.

        Ambang diambil dari faktor.json lewat ambil_ambang_status():
        sisa > aman_di_atas_bulan -> "Aman"; sisa >= waspada_di_atas_bulan ->
        "Waspada"; selain itu "Segera Cek/Ganti".
        """
        batas = ambil_ambang_status(self.faktor, self.kategori)
        if sisa_bulan > batas["aman_di_atas_bulan"]:
            return "Aman"
        return "Waspada" if sisa_bulan >= batas["waspada_di_atas_bulan"] else "Segera Cek/Ganti"

    def _hitung_dod_baterai(self, persen_ngecas: float, tabel_kategori: dict[str, Any]) -> float:
        """Menghitung pengali kedalaman pengisian (DoD) secara interpolasi linear.

        Persen ngecas <= 60% memakai pengali rendah; 60-85% diinterpolasi linear
        antara pengali rendah dan normal; > 85% diinterpolasi sampai 100% ke
        pengali penuh. Makin sering cas sampai penuh, makin besar pengali aus.
        """
        dod_cfg = tabel_kategori.get("dod_pengali", {})
        f60, f85, f100 = float(dod_cfg.get("rendah_maks_60", 0.85)), float(dod_cfg.get("normal_maks_85", 1.0)), float(dod_cfg.get("penuh_di_atas_85", 1.15))
        if persen_ngecas <= 60.0:
            return f60
        if persen_ngecas <= 85.0:
            return f60 + (f85 - f60) * ((persen_ngecas - 60.0) / 25.0)
        return f85 + (f100 - f85) * ((min(persen_ngecas, 100.0) - 85.0) / 15.0)

    def _kalibrasi_laju_baterai(self, soh_input: float | None, usia_baterai_hari: int, degradasi_teoritis: float) -> tuple[float, float, str]:
        """Mengestimasi SoH atau memadukan laju teori dengan laju empiris.

        Tiga kemungkinan:
        1. SoH kosong -> SoH diestimasi = 100 - (usia_baterai_hari x laju teori),
           laju tetap laju teori, sumber "model siklus & calendar aging".
        2. SoH diisi tetapi usia < 90 hari atau laju teori <= 0 -> SoH dipakai
           apa adanya dengan laju teori.
        3. SoH diisi dan usia >= 90 hari -> laju empiris = (100 - SoH) / usia
           (minimal 0.65x laju teori, dan untuk laptop maksimal 1.35x laju teori),
           lalu dipadukan: laptop 70% teori + 30% empiris (SoH awal laptop
           sering bias), HP 50% teori + 50% empiris.
        Mengembalikan (soh_aktual, degradasi_per_hari, teks_sumber untuk catatan).
        """
        if soh_input is None:
            soh_aktual = min(100.0, max(0.0, 100.0 - (usia_baterai_hari * degradasi_teoritis)))
            return soh_aktual, degradasi_teoritis, "model siklus & calendar aging"
        if degradasi_teoritis <= 0 or usia_baterai_hari < 90:
            return soh_input, degradasi_teoritis, "model siklus & calendar aging"

        deg_empiris = max((100.0 - soh_input) / usia_baterai_hari, degradasi_teoritis * BATAS_BAWAH_LAJU_EMPIRIS)
        usia_bln = hari_ke_bulan(usia_baterai_hari)
        if self.kategori == "laptop":
            # Pembacaan SoH laptop awal sering terpengaruh fase SEI atau pembatas BIOS.
            laju = 0.70 * degradasi_teoritis + 0.30 * min(deg_empiris, degradasi_teoritis * 1.35)
            return soh_input, laju, f"paduan 70:30 teori & SoH nyata usia {usia_bln:.1f} bln"
        return soh_input, 0.50 * degradasi_teoritis + 0.50 * deg_empiris, f"paduan 50:50 teori & SoH nyata usia {usia_bln:.1f} bln"

    def _hitung_komponen_baterai(
        self, siklus_ke_70: float, jumlah_ngecas: float, persen_ngecas: float,
        pengali_degradasi: float, soh_input: float | None, usia_baterai_hari: int,
        tabel_kategori: dict[str, Any], pengali_kalender: float = 1.0, faktor_bypass_siklus: float = 1.0,
    ) -> tuple[float, list[str]]:
        """Menghitung sisa umur baterai (bulan) dan catatan rinciannya.

        Parameter: siklus_ke_70 (siklus sampai 70% SoH dari spesifikasi),
        jumlah_ngecas & persen_ngecas (kebiasaan cas harian), pengali_degradasi
        (gabungan stresor siklus), soh_input (None bila tidak diketahui),
        usia_baterai_hari (sejak mulai atau ganti baterai), tabel_kategori (isi
        faktor.json kategori terkait), pengali_kalender (stresor penuaan
        kalender), faktor_bypass_siklus (mis. 0.45 saat laptop selalu tercolok).

        Langkah perhitungan:
        1. Degradasi siklus per hari = (jumlah ngecas/hari x persen ngecas : 100)
           x (30 : siklus_ke_70) x pengali stresor x faktor DoD x bypass siklus.
        2. Degradasi kalender per hari = (degradasi kalender %/tahun) :
           (12 x 30.44) x pengali kalender.
        3. Keduanya dijumlahkan menjadi laju turun teori per hari, lalu
           dikalibrasi dengan SoH nyata bila diisi (usia baterai >= 90 hari).
        4. Sisa poin = SoH - batas_soh_layak. Bila <= 0, sisa bulan = 0.
           Selain itu sisa bulan = sisa poin / laju per hari, dikonversi ke bulan.
        Mengembalikan tuple (sisa_bulan, daftar catatan untuk GUI), termasuk
        proyeksi mencapai SoH 80% bila relevan.
        """
        catatan: list[str] = []
        batas_soh = float(tabel_kategori["batas_soh_layak"])
        batas_tak_terbatas = self.faktor.get("batas_tidak_membatasi_bulan", BATAS_TIDAK_MEMBATASI_DEFAULT)
        kalender_per_tahun = float(tabel_kategori.get("degradasi_kalender_persen_per_tahun", 0.0))

        faktor_dod = self._hitung_dod_baterai(persen_ngecas, tabel_kategori)
        degradasi_siklus = ((jumlah_ngecas * persen_ngecas) / 100.0) * (30.0 / siklus_ke_70) * pengali_degradasi * faktor_dod * faktor_bypass_siklus
        degradasi_kalender = (kalender_per_tahun / (BULAN_PER_TAHUN * HARI_PER_BULAN)) * pengali_kalender
        degradasi_teoritis = degradasi_siklus + degradasi_kalender

        soh_aktual, degradasi_per_hari, sumber_laju = self._kalibrasi_laju_baterai(soh_input, usia_baterai_hari, degradasi_teoritis)
        if soh_input is None:
            catatan.append(f"SoH diestimasi sekitar {soh_aktual:.1f}% dari usia baterai (perkiraan; ukur SoH untuk hasil lebih baik).")
        elif degradasi_teoritis > 0 and usia_baterai_hari >= 90:
            catatan.append(f"Kalibrasi SoH nyata ({soh_aktual:.1f}% pada usia {hari_ke_bulan(usia_baterai_hari):.1f} bln) {sumber_laju}.")

        sisa_poin = soh_aktual - batas_soh
        if soh_aktual <= batas_soh:
            sisa_bulan = 0.0
            catatan.append(f"Status baterai: baterai sudah di batas layak (SoH <= {batas_soh:g}%).")
        elif degradasi_per_hari <= 0:
            sisa_bulan = float(batas_tak_terbatas)
            catatan.append("Degradasi baterai 0%/hari sehingga baterai tidak membatasi.")
        else:
            sisa_bulan = max(0.0, hari_ke_bulan(sisa_poin / degradasi_per_hari))
            catatan.append(
                f"Rincian baterai: SoH {soh_aktual:.1f}% ke batas layak {batas_soh:g}% (sisa {sisa_poin:.1f}% kapasitas), "
                f"laju turun ~{degradasi_per_hari * HARI_PER_BULAN:.2f}%/bln ({sumber_laju}) -> ~{sisa_bulan:.1f} bulan."
            )
            if self.kategori == "laptop" and soh_input is not None and 68.0 <= soh_aktual <= 85.0 and usia_baterai_hari < 900:
                catatan.append("Catatan laptop Windows/BIOS: Fitur penghemat baterai (seperti HP Adaptive Battery / Lenovo Conservation) sering membatasi kapasitas penuh terbaca di ~72-80% agar sel lebih awet.")
            if soh_aktual > 80.0 and batas_soh < 80.0:
                bulan_ke_80 = max(0.0, hari_ke_bulan((soh_aktual - 80.0) / degradasi_per_hari))
                catatan.append(f"Proyeksi mencapai 80% SoH (ganti baterai ideal): ~{bulan_ke_80:.1f} bulan (batas layak {batas_soh:g}% ~{sisa_bulan:.1f} bulan).")
        return sisa_bulan, catatan

    def _hitung_sisa_software(self, tahun_rilis: Any, masa_tahun: Any, tanggal_acuan: date) -> tuple[float, date]:
        """Menghitung sisa bulan dukungan software dari tanggal rilis model.

        Memakai hitung_akhir_dukungan(tahun_rilis, masa_tahun, bulan_rilis);
        hasil minimal 0. Mengembalikan (sisa_bulan, tanggal_akhir_dukungan).
        """
        akhir_dukungan = hitung_akhir_dukungan(tahun_rilis, masa_tahun, self._bulan_rilis())
        return max(0.0, hari_ke_bulan((akhir_dukungan - tanggal_acuan).days)), akhir_dukungan

    def _tentukan_sisa_efektif(self, komponen: dict[str, float]) -> tuple[str, float, str | None]:
        """Menentukan pembatas utama, sisa efektif, dan komponen pengganti.

        Jika pembatas bernilai 0 bulan (dan bukan baterai yang memang habis),
        estimasi memakai komponen positif terlama sebagai pengganti agar sisa
        umur perangkat tetap realistis; status tetap "Segera Cek/Ganti".
        """
        pembatas, sisa = self._cari_pembatas_utama(komponen)
        if (pembatas == "baterai" and sisa <= 0) or sisa > 0:
            return pembatas, max(0.0, sisa), None
        batas_nonaktif = self.faktor.get("batas_tidak_membatasi_bulan", BATAS_TIDAK_MEMBATASI_DEFAULT)
        kandidat = {n: v for n, v in komponen.items() if n != pembatas and 0 < v < batas_nonaktif}
        if kandidat:
            nama_terlama = max(kandidat, key=lambda n: kandidat[n])
            return pembatas, kandidat[nama_terlama], nama_terlama
        if pembatas == "software":
            hardware_nol = [n for n, v in komponen.items() if n != "software" and v < batas_nonaktif]
            if hardware_nol:
                return hardware_nol[0], 0.0, None
        return pembatas, 0.0, None

    def _saran_relevan(self, pembatas: str, komponen: dict[str, float]) -> list[str]:
        """Menyusun daftar saran yang relevan dengan pembatas & komponen habis.

        Kandidat diambil dari faktor.json -> "saran"[kategori][komponen] untuk
        pembatas utama dan semua komponen bernilai 0. Duplikat dibuang, lalu
        disaring dengan _saran_tidak_relevan() milik kategori. Bila semua
        tersaring habis, dipakai kandidat semula; bila tidak ada kandidat sama
        sekali, dipakai saran pemeriksaan rutin umum.
        """
        tabel_saran = self.faktor.get("saran", {}).get(self.kategori, {})
        kandidat_teks: list[str] = []
        for komp in [pembatas] + [n for n, v in komponen.items() if v <= 0 and n != pembatas]:
            for teks in tabel_saran.get(komp, []):
                if teks not in kandidat_teks:
                    kandidat_teks.append(teks)
        if not kandidat_teks:
            kandidat_teks = ["Lakukan pemeriksaan rutin sesuai panduan."]
        return [teks for teks in kandidat_teks if not self._saran_tidak_relevan(teks)] or kandidat_teks

    def _saran_tidak_relevan(self, teks: str) -> bool:
        """Hook bagi kelas anak: True bila teks saran bertentangan dengan input.

        Di kelas dasar selalu False (tanpa penyaringan); HP, PanciListrik, dan
        Laptop meng-override untuk membuang saran yang tidak sesuai kondisi.
        """
        return False

    def _kunci_part_relevan(self, pembatas: str, komponen: dict[str, float]) -> list[str]:
        """Menentukan urutan prioritas kelompok part sesuai pembatas & komponen habis.

        Di kelas dasar: pembatas utama lebih dulu, lalu komponen bernilai <= 0.
        Kelas anak menambahkan kelompok lain sesuai kondisi (mis. charger
        non-original, RAM kecil, storage penuh).
        """
        return [pembatas] + [nama for nama, nilai in komponen.items() if nilai <= 0 and nama != pembatas]

    def _ambil_rekomendasi_part(self, pembatas: str, komponen: dict[str, float]) -> list[dict[str, str]]:
        """Mengambil maksimal empat rekomendasi part beserta kisaran harganya.

        Kelompok part yang relevan dengan pembatas utama diurutkan lebih dulu,
        baru kelompok lain. Item berlingkup "resmi_merek" disesuaikan nama dan
        harganya dengan data part_resmi_merek milik merek tersebut (termasuk
        varian EliteBook bila ada). Dua kelompok teratas ditandai "Prioritas",
        sisanya "Preventif".
        """
        tabel_kat = self.faktor.get("rekomendasi_part", {}).get(self.kategori, {})
        if not isinstance(tabel_kat, dict) or not tabel_kat:
            return []
        part_kat = self.faktor.get("part_resmi_merek", {}).get(self.kategori, {})
        kunci_merek = cari_kunci_casefold(part_kat, self.merek) if isinstance(part_kat, dict) else None
        info_merek = part_kat.get(kunci_merek, {}) if kunci_merek else {}

        prioritas_set = self._kunci_part_relevan(pembatas, komponen)
        urutan_kunci = list(prioritas_set) + [k for k in tabel_kat if k not in prioritas_set]
        batas_kritis = float(ambil_ambang_status(self.faktor, self.kategori)["waspada_di_atas_bulan"])

        hasil, tercatat = [], set()
        for kunci in urutan_kunci:
            apakah_prioritas = (kunci in prioritas_set) and (
                kunci == pembatas or komponen.get(kunci, 9999.0) <= batas_kritis or self.kategori == "panci_listrik" or kunci != "software"
            )
            for item in tabel_kat.get(kunci, []):
                baris = dict(item)
                if info_merek and item.get("lingkup") == "resmi_merek":
                    sub_key = "elitebook" if ("elitebook" in self.model.casefold() and info_merek.get("part_elitebook")) else kunci
                    umum = kunci in ("baterai", "software", "kabel", "pemanas", "lapisan", "penggantian")
                    for field, key_m in (("part", "part"), ("kisaran_harga", "harga")):
                        nilai_m = info_merek.get(f"{key_m}_{sub_key}") or (info_merek.get(key_m) if umum else None)
                        if nilai_m:
                            baris[field] = str(nilai_m)

                nama_part = str(baris.get("part", "")).strip()
                if not nama_part or nama_part in tercatat:
                    continue
                tercatat.add(nama_part)
                baris["prioritas"] = "Prioritas" if apakah_prioritas and kunci in prioritas_set[:2] else "Preventif"
                hasil.append(baris)
                if len(hasil) >= 4:
                    return hasil
        return hasil

    def _ambil_potensi_rusak(self) -> list[dict[str, str]]:
        """Mengambil daftar opsi pemanfaatan ulang dari faktor.json.

        Membaca "potensi_pemanfaatan"[kategori] dan menyalin tiap item agar
        objek hasil tidak berbagi referensi dengan data faktor.
        """
        return [dict(item) for item in self.faktor.get("potensi_pemanfaatan", {}).get(self.kategori, []) if isinstance(item, dict)]

    def hitung_sisa_umur(self) -> HasilEstimasi:
        """Menjalankan seluruh alur estimasi dan mengembalikan HasilEstimasi.

        Tahapannya: hitung sisa tiap komponen, tentukan pembatas utama & sisa
        efektif, tetapkan status, kumpulkan saran relevan, lalu ambil
        rekomendasi part dan potensi pemanfaatan ulang. Jika ada komponen yang
        sudah 0 bulan, status langsung "Segera Cek/Ganti" dan catatan khusus
        menjelaskan komponen mana yang sudah di batas layak.
        """
        # 1) Hitung sisa umur tiap komponen sesuai rumus kategori.
        komponen = self.hitung_komponen()
        # 2) Pilih pembatas utama & sisa efektif (termasuk kasus komponen 0 bulan).
        pembatas_utama, sisa_mentah, pengganti = self._tentukan_sisa_efektif(komponen)
        komponen_habis = [n for n, v in komponen.items() if v <= 0]
        if len(komponen_habis) > 1:
            self.catatan_khusus.append(f"Beberapa komponen sudah di batas layak (0 bulan): {', '.join(komponen_habis)}.")

        if pengganti is not None:
            status = "Segera Cek/Ganti"
            awal = "Dukungan software sudah berakhir (0 bulan), tetapi hardware masih berjalan; waspadai risiko keamanan." if pembatas_utama == "software" else f"Komponen {pembatas_utama} sudah di batas layak (0 bulan) dan perlu segera ditangani."
            self.catatan_khusus.append(f"{awal} Estimasi memakai komponen terlama ({pengganti}, {sisa_mentah:.1f} bulan).")
        elif sisa_mentah <= 0:
            status = "Segera Cek/Ganti"
            self.catatan_khusus.append(f"Komponen {pembatas_utama} sudah di batas layak (0 bulan) dan perlu segera ditangani.")
        else:
            status = self.tentukan_status(sisa_mentah)

        # 3) Kemas semua hasil ke objek HasilEstimasi (dibulatkan 1 desimal).
        hasil = HasilEstimasi(
            self.kategori, self.merek, self.model, round(sisa_mentah, 1), status, pembatas_utama,
            self.tentukan_keyakinan(), self._saran_relevan(pembatas_utama, komponen),
            {nama: round(nilai, 1) for nama, nilai in komponen.items()},
            list(self.catatan_khusus), list(self.peringatan),
        )
        # 4) Lampirkan rekomendasi part & potensi pemanfaatan ulang dari faktor.json.
        hasil.rekomendasi_part = self._ambil_rekomendasi_part(pembatas_utama, komponen)
        hasil.potensi_rusak = self._ambil_potensi_rusak()
        return hasil

    def _siklus_storage_bulan(self, sisa_persen: float, interval: float) -> float:
        """Menghitung bulan berjalan siklus pembersihan storage.

        Sisa ruang <= 15% dianggap sudah waktunya dibersihkan (kembalikan
        interval); 15-30% dianggap tinggal 0.5 bulan lagi; di atas 30% memakai
        usia_siklus_bulan(usia_bulan, interval) seperti perawatan berkala biasa.
        """
        if sisa_persen <= 15:
            return interval
        return max(0.0, interval - 0.5) if sisa_persen <= 30 else usia_siklus_bulan(self.usia_bulan, interval)

    def _simulasi_ganti_baterai(
        self, hasil: HasilEstimasi, siklus_ke_70: float, jumlah_ngecas: float, persen_ngecas: float,
        pengali_degradasi: float, tabel_kategori: dict[str, Any], pengali_kalender: float, faktor_bypass_siklus: float = 1.0,
    ) -> tuple[str, float, float]:
        """Membandingkan sisa umur sebelum vs sesudah ganti baterai (SoH 100%, usia 0).

        Menghitung ulang komponen baterai seolah baru, menggantinya di salinan
        dictionary komponen, lalu memilih pembatas utama baru. Menyimpan
        sisa_tanpa_ganti_baterai dan sisa_dengan_ganti_baterai pada objek hasil.
        Mengembalikan (nama_pembatas_baru, sisa_tanpa_ganti, sisa_dengan_ganti).
        """
        baterai_baru, _ = self._hitung_komponen_baterai(
            siklus_ke_70, jumlah_ngecas, persen_ngecas, pengali_degradasi, 100.0, 0,
            tabel_kategori, pengali_kalender=pengali_kalender, faktor_bypass_siklus=faktor_bypass_siklus,
        )
        komponen_baru = dict(hasil.komponen)
        komponen_baru["baterai"] = round(baterai_baru, 1)
        pembatas_baru, dengan_ganti = self._cari_pembatas_utama(komponen_baru)
        _, tanpa_ganti = self._cari_pembatas_utama(hasil.komponen)
        hasil.sisa_tanpa_ganti_baterai, hasil.sisa_dengan_ganti_baterai = round(tanpa_ganti, 1), round(dengan_ganti, 1)
        return pembatas_baru, hasil.sisa_tanpa_ganti_baterai, hasil.sisa_dengan_ganti_baterai


# =============================================================================
# BAGIAN 7 — MODEL HP
# Kelas HP(Barang). Input penting: bulan/tahun mulai, jumlah ngecas/hari,
# persen ngecas, SoH (opsional), suhu, charger, kebiasaan cas sambil dipakai,
# fast charging, cas semalaman, screen time, gejala lag, sisa storage, pernah
# jatuh/kena air, serta kelas acuan & tahun rilis bila model belum terdaftar.
# Komponen yang dihitung (hitung_komponen):
# - baterai : degradasi siklus + kalender dari Barang._hitung_komponen_baterai
#   dengan pengali stresor HP; usia dihitung sejak ganti baterai bila ada.
# - software : sisa bulan sampai akhir dukungan (tahun rilis + masa update).
# - performa : (umur performa kelas x faktor fisik x faktor gejala - usia
#   tahun) x faktor sisa storage, minimal 0.
# Metode khusus:
# - _siapkan_spesifikasi : default kelas/tahun rilis untuk model tak terdaftar.
# - perlu_keyakinan_sedang / _saran_tidak_relevan / _kunci_part_relevan :
#   penyesuaian keyakinan, penyaring saran, dan urutan kelompok part HP.
# - _hitung_komponen_aus : jadwal cek storage dan baterai/charger.
# - hitung_sisa_umur : alur umum + jadwal perawatan + saran ganti baterai.
# =============================================================================


class HP(Barang):
    """Estimator sisa umur pakai untuk kategori HP (baterai, software, performa).

    Input wajib: bulan/tahun mulai dipakai, jumlah ngecas/hari. Input opsional
    (kosong memakai default faktor.json): persen ngecas (default ~50%),
    SoH, suhu, charger, kebiasaan saat cas, fast charging, cas semalaman,
    screen time, gejala lag, sisa storage, dan centang pernah jatuh/kena air.
    Bila model belum terdaftar, pengguna boleh memilih kelas acuan & tahun
    rilis; bila kosong dipakai default kelas (keyakinan Rendah).

    Perilaku khusus HP:
    - SoH kosong menurunkan keyakinan ke Sedang dan SoH diestimasi dari usia.
    - Saran difilter agar tidak menyarankan charger original bila sudah
      original, atau storage bila ruang masih lega.
    - Rekomendasi part menambahkan kelompok baterai bila charger non-original
      atau SoH <= 80%, dan performa bila sisa storage <= 30%.
    - Jadwal perawatan: cek storage & baterai/charger.
    """

    def __init__(
        self, merek: str, model: str, data_input: dict[str, Any],
        data_model: dict[str, Any], faktor: dict[str, Any], tanggal_acuan: date | None = None,
    ) -> None:
        """Membaca & memvalidasi input HP, lalu menyiapkan usia dan spesifikasinya.

        Input yang dibiarkan kosong memakai nilai default dari faktor.json
        (persen ngecas dan sisa storage). Jika pengguna mencentang "pernah ganti
        baterai", usia baterai dihitung sejak tanggal penggantian agar degradasi
        tidak dihitung ganda.
        """
        self.tanggal_acuan, self.tanggal_mulai, self.usia_hari, merek_b, model_b, spec = self._siapkan_usia_dan_model(
            "hp", merek, model, data_input, data_model, tanggal_acuan
        )
        self.spesifikasi = self._siapkan_spesifikasi(spec, self.tanggal_mulai.year, faktor, data_input)
        validasi_spesifikasi(self.spesifikasi, ("siklus_ke_70", "tahun_rilis", "masa_update_tahun"), f"HP {merek_b} {model_b}")

        self.jumlah_ngecas = parse_jumlah_ngecas(data_input.get("jumlah_ngecas"))
        persen_val = parse_persen(data_input.get("persen_ngecas"), "Persen tiap ngecas", izinkan_kosong=True)
        storage_val = parse_persen(data_input.get("sisa_storage_persen"), "Sisa storage (%)", izinkan_kosong=True)
        self.soh = parse_persen(data_input.get("soh"), "SoH baterai (%)", izinkan_kosong=True)

        tabel_hp = faktor["hp"]
        self.persen_ngecas = float(tabel_hp["persen_ngecas_default"]) if persen_val is None else persen_val
        self.sisa_storage_persen = float(tabel_hp["sisa_storage_default"]) if storage_val is None else storage_val
        self.suhu = str(data_input.get("suhu") or "normal")
        self.charger = str(data_input.get("charger") or "original")
        self.pakai_berat = normalisasi_ya_tidak(data_input.get("pakai_berat_saat_cas", "tidak"))
        self.fast_charging = normalisasi_ya_tidak(data_input.get("fast_charging", "tidak"))
        self.cas_semalaman = normalisasi_ya_tidak(data_input.get("cas_semalaman", "tidak"))
        self.screen_time = str(data_input.get("screen_time") or "normal")
        self.gejala_lag = str(data_input.get("gejala_lag") or "jarang")
        self.pernah_jatuh = parse_bool(data_input.get("pernah_jatuh", False))
        self.pernah_kena_air = parse_bool(data_input.get("pernah_kena_air", False))
        self.pernah_ganti_baterai = parse_bool(data_input.get("pernah_ganti_baterai", False))
        self.usia_baterai_hari = hitung_usia_komponen_hari(data_input, self.tanggal_mulai, self.usia_hari, self.tanggal_acuan)

        super().__init__("hp", merek_b, model_b, hari_ke_bulan(self.usia_hari), faktor, spec is not None, (persen_val is None) or (storage_val is None))

    def _siapkan_spesifikasi(self, spesifikasi: dict[str, Any] | None, tahun_mulai: int, faktor: dict[str, Any], data_input: dict[str, Any] | None = None) -> dict[str, Any]:
        """Mengembalikan spesifikasi dari data_model.json atau default kelas acuan.

        Model yang belum terdaftar memakai kelas & tahun rilis yang diisi
        pengguna (atau default kelas dari faktor.json bila dikosongkan).
        """
        if spesifikasi is not None:
            return spesifikasi
        default_hp = faktor["default_per_kelas"]["hp"]
        kelas, info_kelas, tahun_rilis = self._resolusi_default_kelas(default_hp, tahun_mulai, data_input, self.tanggal_acuan)
        return {
            "kelas": kelas, "tahun_rilis": tahun_rilis,
            "masa_update_tahun": info_kelas.get("masa_update_tahun", default_hp.get("masa_update_tahun", 2)),
            "siklus_ke_70": info_kelas.get("siklus_ke_70", default_hp.get("siklus_ke_70", 600)),
        }

    def perlu_keyakinan_sedang(self) -> bool:
        """Keyakinan turun ke Sedang bila SoH belum diisi atau ada input opsional kosong."""
        return (self.soh is None) or self.ada_data_kosong

    def _saran_tidak_relevan(self, teks: str) -> bool:
        """Menyaring saran yang tidak sesuai kondisi HP yang diisikan.

        Contoh: saran charger original dibuang bila charger sudah original,
        saran hemat fast charging dibuang bila tidak memakai fast charging
        maupun cas semalaman, dan saran storage dibuang bila ruang masih lega.
        """
        t = teks.casefold()
        return any((
            "charger original" in t and self.charger == "original",
            "game berat" in t and self.pakai_berat == "tidak",
            "fast charging" in t and self.fast_charging == "tidak" and self.cas_semalaman == "tidak",
            "screen time" in t and self.screen_time != "berat (>6 jam/hari)",
            "30%" in t and self.sisa_storage_persen > 30,
            "benturan" in t and not self.pernah_jatuh and not self.pernah_kena_air,
        ))

    def _kunci_part_relevan(self, pembatas: str, komponen: dict[str, float]) -> list[str]:
        """Mengurutkan kelompok part HP yang relevan dengan kondisinya.

        Pembatas utama selalu pertama. Kelompok baterai ditambahkan bila
        charger non-original atau SoH <= 80%; kelompok performa ditambahkan
        bila sisa storage <= 30% (mis. perlu kartu memori/bersih-bersih).
        """
        kunci = super()._kunci_part_relevan(pembatas, komponen)
        if (self.charger != "original" or (self.soh is not None and self.soh <= 80.0)) and "baterai" not in kunci:
            kunci.insert(0 if pembatas == "baterai" else 1, "baterai")
        if self.sisa_storage_persen <= 30.0 and "performa" not in kunci:
            kunci.append("performa")
        return kunci

    def hitung_komponen(self) -> dict[str, float]:
        """Menghitung sisa umur baterai, software, dan performa HP (bulan).

        - Baterai: memakai rumus umum Barang._hitung_komponen_baterai dengan
          pengali stresor HP (suhu, charger, kebiasaan saat cas, fast charging,
          cas semalaman, screen time).
        - Software: sisa bulan hingga akhir masa update (tahun rilis + masa update).
        - Performa: (umur performa kelas x faktor fisik x faktor gejala - usia
          tahun) x faktor sisa storage, minimal 0.
        """
        self.catatan_khusus, self.peringatan = [], []
        tabel_hp = self.faktor["hp"]
        kelas_hp = self.spesifikasi.get("kelas", "entry")
        if not self.model_ada:
            self.catatan_khusus.append(f"Model belum terdaftar; tahun rilis acuan {self.spesifikasi['tahun_rilis']} dan spesifikasi mengikuti kelas {kelas_hp}.")

        redaman = float(tabel_hp.get("redaman_stresor", 0.55))
        f_panas = ambil_nilai_tabel(tabel_hp["panas"], self.suhu, "suhu")
        f_charger = ambil_nilai_tabel(tabel_hp["charger"], self.charger, "charger")
        f_kebiasaan = ambil_nilai_tabel(tabel_hp["kebiasaan"], self.pakai_berat, "kebiasaan")
        f_fast = ambil_nilai_tabel(tabel_hp.get("fast_charging", {"tidak": 1.0, "ya": 1.1}), self.fast_charging, "fast charging", "tidak")
        f_malam = ambil_nilai_tabel(tabel_hp.get("cas_semalaman", {"tidak": 1.0, "ya": 1.12}), self.cas_semalaman, "cas semalaman", "tidak")
        f_screen = ambil_nilai_tabel(tabel_hp.get("screen_time", {"normal": 1.0}), self.screen_time, "screen time", "normal")

        # Stresor siklus memakai semua kebiasaan pengisian; penuaan kalender hanya dipengaruhi suhu & cas semalaman.
        self._pengali_baterai_hp = gabung_stresor([f_panas, f_charger, f_kebiasaan, f_fast, f_malam, f_screen], redaman)
        self._pengali_kalender_hp = gabung_stresor([f_panas, f_malam], redaman)
        sisa_baterai, cat_baterai = self._hitung_komponen_baterai(
            self.spesifikasi["siklus_ke_70"], self.jumlah_ngecas, self.persen_ngecas,
            self._pengali_baterai_hp, self.soh, self.usia_baterai_hari, tabel_hp, pengali_kalender=self._pengali_kalender_hp,
        )
        self.catatan_khusus.extend(cat_baterai)

        self._cek_tanggal_mulai_vs_rilis(self.tanggal_mulai, self.spesifikasi)
        sisa_software, _ = self._hitung_sisa_software(self.spesifikasi["tahun_rilis"], self.spesifikasi["masa_update_tahun"], self.tanggal_acuan)

        f_fisik = hitung_faktor_fisik([(self.pernah_jatuh, "jatuh"), (self.pernah_kena_air, "air")], tabel_hp["fisik"])
        f_gejala = ambil_nilai_tabel(tabel_hp["gejala"], self.gejala_lag, "gejala")
        f_storage = ambil_faktor_storage(self.sisa_storage_persen, tabel_hp["storage"])
        # Umur performa kelas dipengaruhi faktor fisik & gejala, dikurangi usia pakai, lalu dikali faktor sisa storage.
        sisa_performa = max(0.0, tahun_ke_bulan(((tabel_hp["umur_performa_kelas"][kelas_hp] * f_fisik * f_gejala) - (self.usia_bulan / BULAN_PER_TAHUN)) * f_storage))
        return {"baterai": sisa_baterai, "software": sisa_software, "performa": sisa_performa}

    def _hitung_komponen_aus(self) -> list[dict[str, str]]:
        """Menyusun jadwal perawatan berkala HP (storage dan charger/baterai).

        Posisi siklus dihitung dari kondisi saat ini: storage yang hampir penuh
        langsung dijadwalkan dibersihkan, sedangkan SoH rendah atau charger
        non-original mempercepat jadwal pengecekan baterai.
        """
        tabel = self.faktor["hp"]
        int_storage, int_charger = float(tabel.get("interval_bersih_storage_bulan", 6)), float(tabel.get("interval_cek_charger_bulan", 12))
        berjalan_storage = self._siklus_storage_bulan(self.sisa_storage_persen, int_storage)
        if self.soh is not None and self.soh <= 75:
            berjalan_bat = int_charger
        elif self.charger != "original":
            berjalan_bat = max(0.0, int_charger - 0.5)
        else:
            berjalan_bat = usia_siklus_bulan(hari_ke_bulan(self.usia_baterai_hari), int_charger)
        return [
            buat_item_jadwal("Bersihkan Cache & Ruang Storage (>30%)", berjalan_storage, int_storage),
            buat_item_jadwal("Cek Charger & Kalibrasi Kondisi Baterai", berjalan_bat, int_charger, "Cek Charger/Baterai"),
        ]

    def hitung_sisa_umur(self) -> HasilEstimasi:
        """Menghitung estimasi sisa umur pakai HP beserta simulasi ganti baterai."""
        hasil = super().hitung_sisa_umur()
        hasil.komponen_aus = self._hitung_komponen_aus()
        pembatas_baru, _, sisa_ganti = self._simulasi_ganti_baterai(
            hasil, self.spesifikasi["siklus_ke_70"], self.jumlah_ngecas, self.persen_ngecas,
            self._pengali_baterai_hp, self.faktor["hp"], self._pengali_kalender_hp,
        )
        hasil.saran_ganti_baterai = f"Setelah ganti baterai: sekitar {sisa_ganti:.1f} bulan; pembatas berikutnya {pembatas_baru}."
        hasil.saran.insert(0, hasil.saran_ganti_baterai)
        return hasil


# =============================================================================
# BAGIAN 8 — MODEL PANCI LISTRIK
# Kelas PanciListrik(Barang). Input penting: bulan/tahun mulai, frekuensi
# masak/hari, bulan sejak bersih kerak, mode masak, kondisi lapisan, cara
# cuci, kondisi listrik, kabel panas, pernah kering, dasar terendam, dan
# pernah ganti kabel/thermostat.
# Komponen yang dihitung (hitung_komponen):
# - pemanas : umur standar dibagi rasio intensitas masak, dikali faktor
#   kering & dasar terendam, dikurangi usia, lalu dikali faktor mode masak,
#   listrik, dan perawatan kerak.
# - lapisan : umur lapisan x faktor lapisan x cara cuci, dikurangi usia,
#   dikali mode masak dan perawatan.
# - kelistrikan : umur subsistem x faktor kabel panas x dasar terendam x
#   cara cuci, dikurangi usia kelistrikan (sejak ganti part bila ada), lalu
#   dikali faktor listrik.
# Metode khusus:
# - _siapkan_spesifikasi : default kelas daya (low-watt/standar/jumbo).
# - _saran_tidak_relevan : saring saran yang bertentangan dengan kondisi input.
# - _ambil_faktor_perawatan : tepat waktu / telat 1-2 / 3-5 / >5 bulan.
# - _hitung_rasio_intensitas : frekuensi masak / frekuensi standar (0.7..2.0).
# - _hitung_komponen_aus : jadwal kerak, pelapis anti-lengket, kabel/thermostat.
# - _hitung_info_listrik : perkiraan pemakaian kWh & rupiah per bulan.
# - _kunci_part_relevan & hitung_sisa_umur : prioritas part + hasil lengkap.
# =============================================================================


class PanciListrik(Barang):
    """Estimator sisa umur pakai & jadwal perawatan untuk kategori Panci Listrik.

    Input wajib: bulan/tahun mulai dipakai, frekuensi memasak per hari, dan
    bulan sejak bersih kerak terakhir. Input opsional: kelas daya acuan (bila
    model belum terdaftar), mode masak, kondisi lapisan, cara cuci, kondisi
    sambungan listrik, centang kabel panas / pernah kering / dasar terendam,
    serta tanggal ganti kabel/thermostat bila pernah.

    Komponen: pemanas (elemen listrik), lapisan anti-lengket, dan kelistrikan
    (kabel/thermostat). Hasil ditambah jadwal perawatan berkala (kerak, pelapis,
    kabel/thermostat) dan perkiraan pemakaian listrik bulanan (kWh & rupiah).
    Ambang status panci dapat berbeda (Aman > 18 bulan di faktor.json).
    """

    def __init__(
        self, merek: str, model: str, data_input: dict[str, Any],
        data_model: dict[str, Any], faktor: dict[str, Any], tanggal_acuan: date | None = None,
    ) -> None:
        """Membaca & memvalidasi input Panci Listrik lalu menyiapkan spesifikasinya.

        Frekuensi memasak/hari dan bulan sejak bersih kerak wajib diisi. Usia
        subsistem kelistrikan (kabel/thermostat) dihitung sejak tanggal ganti
        part bila pengguna pernah menggantinya.
        """
        self.tanggal_acuan, self.tanggal_mulai, self.usia_hari, merek_b, model_b, spec = self._siapkan_usia_dan_model(
            "panci_listrik", merek, model, data_input, data_model, tanggal_acuan
        )
        self.frekuensi_masak_hari = parse_angka(data_input.get("frekuensi_masak_hari"), "Frekuensi memasak per hari", maks=BATAS_ATAS_DEFAULT["frekuensi_masak_hari"])
        self.bulan_bersih_kerak = parse_angka(data_input.get("bulan_bersih_kerak"), "Bulan sejak bersihkan kerak terakhir", maks=BATAS_ATAS_DEFAULT["bulan_rawat"])
        assert self.frekuensi_masak_hari is not None and self.bulan_bersih_kerak is not None

        self.mode_masak = str(data_input.get("mode_masak") or "rebus atau kukus berair (wajar)")
        self.lapisan_panci = str(data_input.get("lapisan_panci") or "mulus anti-lengket")
        self.cara_cuci = str(data_input.get("cara_cuci") or "cuci lembut saat dingin & dasar kering")
        self.listrik = str(data_input.get("listrik") or "stabil langsung ke stopkontak")
        self.kabel_panas = parse_bool(data_input.get("kabel_panas", False))
        self.pernah_kering = parse_bool(data_input.get("pernah_kering", False))
        self.dasar_terendam = parse_bool(data_input.get("dasar_terendam", False))
        self.pernah_ganti_part = parse_bool(data_input.get("pernah_ganti_part", False))
        self.usia_kelistrikan_hari = hitung_usia_komponen_hari(
            data_input, self.tanggal_mulai, self.usia_hari, self.tanggal_acuan,
            "pernah_ganti_part", "bulan_ganti_part", "tahun_ganti_part", "ganti kabel/thermostat",
        )

        self.spesifikasi = self._siapkan_spesifikasi(spec, data_input.get("kelas"), faktor)
        validasi_spesifikasi(self.spesifikasi, ("daya_watt", "umur_tahun_standar", "interval_rawat_bulan"), f"panci listrik {merek_b} {model_b}")
        super().__init__("panci_listrik", merek_b, model_b, hari_ke_bulan(self.usia_hari), faktor, spec is not None, False)

    def _siapkan_spesifikasi(self, spesifikasi: dict[str, Any] | None, kelas_input: Any, faktor: dict[str, Any]) -> dict[str, Any]:
        """Mengembalikan spesifikasi model atau menyusun default sesuai kelas daya.

        Kelas daya yang tersedia: low-watt, standar, dan jumbo. Jika model belum
        terdaftar dan kelas dikosongkan, dipakai kelas_default dari faktor.json.
        """
        if spesifikasi is not None:
            return spesifikasi
        default_panci = faktor["default_per_kelas"]["panci_listrik"]
        kelas_raw = str(kelas_input or "").strip()
        kelas_pakai = str(default_panci.get("kelas_default", "standar")) if kelas_raw in ("", "(default kelas)") or not isinstance(default_panci.get(kelas_raw), dict) else kelas_raw
        info = default_panci.get(kelas_pakai, {})
        return {
            "kelas": kelas_pakai, "daya_watt": info.get("daya_watt", 600),
            "kapasitas_liter": info.get("kapasitas_liter", default_panci.get("kapasitas_liter_default", 1.5)),
            "lapisan_pabrik": default_panci.get("lapisan_pabrik_default", "Anti-Lengket"),
            "umur_tahun_standar": info.get("umur_tahun_standar", 4), "interval_rawat_bulan": info.get("interval_rawat_bulan", 1),
        }

    def _saran_tidak_relevan(self, teks: str) -> bool:
        """Menyaring saran yang bertentangan dengan kondisi panci yang diisikan.

        Saran stopkontak T-cabang dibuang bila listrik sudah stabil, dan saran
        sabut kawat dibuang bila lapisan panci masih mulus.
        """
        t = teks.casefold()
        return ("stopkontak t-cabang" in t and self.listrik == "stabil langsung ke stopkontak") or ("sabut kawat" in t and self.lapisan_panci == "mulus anti-lengket")

    def _ambil_faktor_perawatan(self) -> float:
        """Mengubah keterlambatan pembersihan kerak menjadi pengali perawatan.

        Keterlambatan = bulan sejak bersih kerak terakhir - interval rawat model.
        Semakin lama terlambat, semakin kecil pengali (merusak lebih cepat):
        tepat waktu 1.0, telat 1-2 bulan, telat 3-5 bulan, atau lebih dari 5 bulan.
        """
        assert self.bulan_bersih_kerak is not None
        telat = max(0.0, self.bulan_bersih_kerak - float(self.spesifikasi["interval_rawat_bulan"]))
        kunci = "tepat_waktu" if telat <= 0 else ("telat_1_2" if telat <= 2 else ("telat_3_5" if telat <= 5 else "telat_lebih_5"))
        return float(self.faktor["panci_listrik"]["perawatan"][kunci])

    def _hitung_rasio_intensitas(self) -> float:
        """Menghitung rasio intensitas masak terhadap frekuensi standar (1.5 kali/hari).

        Rasio dibatasi 0.7 sampai 2.0 agar pemakaian sangat jarang/sangat sering
        tetap menghasilkan angka wajar. Makin tinggi rasio, makin cepat aus.
        """
        assert self.frekuensi_masak_hari is not None
        tabel = self.faktor["panci_listrik"]
        frek_std = float(tabel.get("frekuensi_standar_hari", 1.5))
        if frek_std <= 0 or self.frekuensi_masak_hari <= 0:
            return 1.0
        return max(float(tabel.get("rasio_masak_min", 0.7)), min(float(tabel.get("rasio_masak_maks", 2.0)), self.frekuensi_masak_hari / frek_std))

    def _hitung_komponen_aus(self) -> list[dict[str, str]]:
        """Menyusun tiga jadwal perawatan panci: kerak, pelapis, dan kabel/thermostat.

        Posisi siklus mengikuti usia/riwayat saat ini, misalnya bulan sejak
        bersih kerak terakhir dipakai langsung untuk jadwal pembersihan kerak.
        """
        assert self.bulan_bersih_kerak is not None
        tabel = self.faktor["panci_listrik"]
        int_kerak = float(self.spesifikasi["interval_rawat_bulan"])
        int_lapisan, int_thermo = float(tabel.get("interval_cek_pelapis_bulan", 12)), float(tabel.get("interval_cek_thermostat_bulan", 18))
        return [
            buat_item_jadwal("Bersihkan Kerak (Citrun) & Alas", self.bulan_bersih_kerak, int_kerak),
            buat_item_jadwal("Cek Pelapis Anti-Lengket Panci", usia_siklus_bulan(self.usia_bulan, int_lapisan), int_lapisan, "Cek Permukaan"),
            buat_item_jadwal("Cek Kabel 3-Pin & Thermostat", usia_siklus_bulan(hari_ke_bulan(self.usia_kelistrikan_hari), int_thermo), int_thermo, "Cek Soket/Suhu"),
        ]

    def _hitung_info_listrik(self) -> str:
        """Menghitung perkiraan pemakaian listrik bulanan panci (kWh dan rupiah).

        Rumus: (daya_watt : 1000) x (menit per sesi : 60) x frekuensi masak per
        hari x 30.44 hari, lalu dikalikan tarif listrik per kWh dari faktor.json.
        """
        assert self.frekuensi_masak_hari is not None
        daya_watt = float(self.spesifikasi["daya_watt"])
        menit_sesi = float(self.faktor["panci_listrik"].get("menit_masak_per_sesi", 25))
        tarif_kwh = float(self.faktor.get("tarif_listrik_kwh", 1444.7))
        if self.frekuensi_masak_hari <= 0:
            return f"~0.0 kWh/bulan (Rp0/bulan) @ {int(round(daya_watt))} W karena frekuensi masak 0 kali/hari."
        kwh_bulan = (daya_watt / 1000.0) * (menit_sesi / 60.0) * self.frekuensi_masak_hari * HARI_PER_BULAN
        return f"~{kwh_bulan:.1f} kWh/bulan (~{format_rupiah(kwh_bulan * tarif_kwh)}/bulan) @ {int(round(daya_watt))} W, {menit_sesi:g} menit/sesi, tarif acuan {format_rupiah(tarif_kwh)}/kWh."

    def hitung_komponen(self) -> dict[str, float]:
        """Menghitung sisa umur pemanas, lapisan anti-lengket, dan kelistrikan (bulan).

        - Pemanas: umur standar dibagi rasio intensitas masak, dikali faktor
          kondisi fisik (kering/terendam), lalu dikurangi usia; sisanya dikali
          faktor mode masak, kondisi listrik, dan perawatan kerak.
        - Lapisan: umur lapisan x faktor lapisan x cara cuci, dikurangi usia;
          sisanya dikali faktor mode masak dan perawatan kerak.
        - Kelistrikan: umur subsistem x faktor kabel panas x faktor terendam x
          cara cuci, dikurangi usia kelistrikan; sisanya dikali faktor listrik.
        Semua komponen minimal 0 bulan. Bila frekuensi masak 0, pemanas dan
        kelistrikan dianggap tidak membatasi (nilai 9999 bulan).
        """
        assert self.frekuensi_masak_hari is not None and self.bulan_bersih_kerak is not None
        self.catatan_khusus, self.peringatan = [], []
        if not self.model_ada:
            self.catatan_khusus.append(f"Model belum terdaftar; memakai spesifikasi standar kelas {self.spesifikasi.get('kelas', 'standar')} ({self.spesifikasi['daya_watt']} W).")
        if self.bulan_bersih_kerak > self.usia_bulan + 1:
            self.peringatan.append(f"{self.bulan_bersih_kerak:g} bulan sejak bersihkan kerak lebih lama dari usia panci ({self.usia_bulan:.0f} bulan). Periksa kembali isian.")

        tabel = self.faktor["panci_listrik"]
        f_perawatan = self._ambil_faktor_perawatan()
        f_mode = ambil_nilai_tabel(tabel["mode_masak"], self.mode_masak, "mode masak")
        f_lapisan = ambil_nilai_tabel(tabel["lapisan_panci"], self.lapisan_panci, "lapisan panci")
        f_cuci = ambil_nilai_tabel(tabel["cara_cuci"], self.cara_cuci, "cara cuci")
        f_listrik = ambil_nilai_tabel(tabel["listrik"], self.listrik, "listrik")
        fisik_cfg = tabel["fisik"]
        f_kabel = fisik_cfg["kabel_panas"] if self.kabel_panas else 1.0
        f_kering = fisik_cfg["pernah_kering"] if self.pernah_kering else 1.0
        f_dasar = fisik_cfg["dasar_terendam"] if self.dasar_terendam else 1.0

        usia_tahun = self.usia_bulan / BULAN_PER_TAHUN
        usia_kelistrikan_tahun = hari_ke_bulan(self.usia_kelistrikan_hari) / BULAN_PER_TAHUN
        if self.pernah_ganti_part:
            self.catatan_khusus.append("Riwayat ganti kabel power / thermostat tercatat; usia subsistem kelistrikan dihitung sejak tanggal penggantian.")

        batas_nonaktif = float(self.faktor.get("batas_tidak_membatasi_bulan", BATAS_TIDAK_MEMBATASI_DEFAULT))
        if self.frekuensi_masak_hari <= 0:
            self.catatan_khusus.append("Frekuensi memasak bernilai 0 kali/hari sehingga elemen pemanas & kelistrikan tidak membatasi.")
            sisa_pemanas = sisa_kelistrikan = batas_nonaktif
        else:
            # Umur pemanas mengecil bila sering dipakai (rasio), pernah kering, atau dasar terendam; dikoreksi mode masak, listrik, dan perawatan.
            acuan_rasio = float(self.spesifikasi["umur_tahun_standar"]) / self._hitung_rasio_intensitas()
            sisa_pemanas = max(0.0, tahun_ke_bulan(((acuan_rasio * f_kering * f_dasar) - usia_tahun) * f_mode * f_listrik * f_perawatan))
            # Kelistrikan dihitung dari usia subsistem (sejak ganti part bila ada), dipengaruhi kabel panas, dasar terendam, cara cuci, dan listrik.
            sisa_kelistrikan = max(0.0, tahun_ke_bulan(((float(tabel.get("umur_kelistrikan_tahun", 3.5)) * f_kabel * f_dasar * f_cuci) - usia_kelistrikan_tahun) * f_listrik))

        # Lapisan anti-lengket paling terpengaruh kondisi lapisan, cara cuci, mode masak, dan keterlambatan perawatan kerak.
        sisa_lapisan = max(0.0, tahun_ke_bulan(((float(tabel.get("umur_lapisan_tahun", 3.0)) * f_lapisan * f_cuci) - usia_tahun) * f_mode * f_perawatan))
        return {"pemanas": sisa_pemanas, "lapisan": sisa_lapisan, "kelistrikan": sisa_kelistrikan}

    def _kunci_part_relevan(self, pembatas: str, komponen: dict[str, float]) -> list[str]:
        """Mengurutkan kelompok part panci sesuai pembatas dan kondisi fisiknya.

        Kabel didahulukan bila pembatasnya kelistrikan atau kabel terasa panas.
        Bila lapisan sudah mengelupas parah, opsi penggantian panci ikut
        ditampilkan. Selain itu, kelompok lapisan/pemanas mengikuti pembatas.
        """
        if pembatas == "kelistrikan" or self.kabel_panas:
            return ["kabel", "pemanas", "lapisan"]
        if self.lapisan_panci == "mengelupas atau berkerak parah":
            return ["lapisan", "penggantian", "pemanas", "kabel"]
        return ["lapisan", "pemanas", "kabel"] if pembatas == "lapisan" else ["pemanas", "kabel", "lapisan"]

    def hitung_sisa_umur(self) -> HasilEstimasi:
        """Menghitung estimasi Panci Listrik lalu menambahkan jadwal & info listrik.

        Hasil dasar (status, pembatas, saran, rekomendasi part, potensi) berasal
        dari Barang.hitung_sisa_umur(); kelas ini menambahkan jadwal perawatan
        berkala dan perkiraan biaya listrik bulanan.
        """
        hasil = super().hitung_sisa_umur()
        hasil.komponen_aus, hasil.info_listrik = self._hitung_komponen_aus(), self._hitung_info_listrik()
        return hasil


# =============================================================================
# BAGIAN 9 — MODEL LAPTOP
# Kelas Laptop(Barang). Input penting: bulan/tahun mulai, jenis pemakaian,
# SoH, jumlah/persen ngecas, charger selalu tercolok, charge limiter, suhu,
# kipas bising, bulan sejak bersih termal, jenis storage, sisa storage, RAM &
# pemakaian RAM, gejala lag, OS masih update, pernah jatuh/tumpah cairan,
# engsel/layar bermasalah, serta kelas acuan & tahun rilis bila belum terdaftar.
# Komponen yang dihitung (hitung_komponen):
# - baterai : siklus + kalender; selalu tercolok mengurangi siklus
#   (bypass_siklus_tercolok), charge limiter menurunkan stres kalender,
#   tercolok tanpa limiter memperbesar stres kalender; batas SoH layak 50%.
# - pendinginan : (umur termal kelas x faktor kipas x faktor overheat - usia
#   tahun) x faktor interval pembersihan termal, minimal 0.
# - storage : (umur SSD/HDD - usia tahun) x faktor sisa ruang, minimal 0
#   (SSD 8 tahun, HDD 5 tahun bila sesuai faktor.json).
# - software : 0 bila OS tidak lagi update; selain itu sisa masa dukungan OS.
# - performa : (umur performa kelas x faktor fisik x faktor gejala - usia
#   tahun) x faktor RAM x faktor beban pemakaian, minimal 0.
# Metode khusus:
# - _siapkan_spesifikasi : default kelas, RAM, dan tipe storage model.
# - perlu_keyakinan_sedang / _saran_tidak_relevan / _kunci_part_relevan.
# - _hitung_pendinginan_dan_storage / _hitung_software_dan_performa :
#   pemisahan rumus agar mudah dibaca.
# - _hitung_komponen_aus : jadwal kipas/thermal paste & storage.
# - hitung_sisa_umur : alur umum + simulasi ganti baterai (bandingkan sisa
#   umur tanpa vs dengan baterai baru 100% SoH) + jadwal servis.
# =============================================================================


class Laptop(Barang):
    """Estimator sisa umur pakai untuk kategori Laptop + simulasi ganti baterai.

    Input wajib: bulan/tahun mulai dipakai, jumlah ngecas/hari, dan bulan sejak
    bersihkan kipas/pasta termal. Input opsional (kosong memakai default
    faktor.json/spesifikasi model): jenis pemakaian, kelas & tahun rilis acuan
    (bila belum terdaftar), SoH, persen ngecas, charger selalu tercolok,
    charge limiter, suhu, kipas bising, jenis storage, sisa storage, RAM &
    pemakaian RAM, gejala lag, status update OS, serta centang pernah jatuh,
    tumpah cairan, dan engsel/layar bermasalah.

    Komponen: baterai (siklus + kalender), pendinginan, storage, software, dan
    performa. Hasil ditambah jadwal perawatan (kipas/thermal paste, storage)
    dan simulasi ganti baterai: sisa umur tanpa vs dengan baterai baru 100%.
    """

    def __init__(
        self, merek: str, model: str, data_input: dict[str, Any],
        data_model: dict[str, Any], faktor: dict[str, Any], tanggal_acuan: date | None = None,
    ) -> None:
        """Membaca & memvalidasi input laptop lalu menyiapkan spesifikasi acuannya.

        Input kosong memakai default: persen ngecas, sisa storage, dan pemakaian
        RAM dari faktor.json; kapasitas RAM dan jenis storage dari spesifikasi
        model. Usia baterai dihitung sejak tanggal ganti bila pernah ganti.
        """
        self.tanggal_acuan, self.tanggal_mulai, self.usia_hari, merek_b, model_b, spec = self._siapkan_usia_dan_model(
            "laptop", merek, model, data_input, data_model, tanggal_acuan
        )
        self.spesifikasi = self._siapkan_spesifikasi(spec, faktor, self.tanggal_mulai.year, data_input)
        validasi_spesifikasi(self.spesifikasi, ("siklus_ke_70", "masa_update_os_tahun", "ram_gb_standar", "tahun_rilis"), f"laptop {merek_b} {model_b}")

        self.jumlah_ngecas = parse_jumlah_ngecas(data_input.get("jumlah_ngecas"))
        self.bulan_bersih_termal = parse_angka(data_input.get("bulan_bersih_termal"), "Bulan sejak pembersihan termal", maks=BATAS_ATAS_DEFAULT["bulan_termal"])
        assert self.bulan_bersih_termal is not None
        persen_val = parse_persen(data_input.get("persen_ngecas"), "Persen tiap ngecas", izinkan_kosong=True)
        storage_val = parse_persen(data_input.get("sisa_storage_persen"), "Sisa storage (%)", izinkan_kosong=True)
        ram_val = parse_angka(data_input.get("ram_gb"), "RAM (GB)", izinkan_kosong=True, maks=BATAS_ATAS_DEFAULT["ram_gb"])
        if ram_val is not None and ram_val <= 0:
            raise ValueError("RAM (GB) harus lebih dari 0.")
        ram_pakai_val = parse_persen(data_input.get("ram_terpakai_persen"), "RAM terpakai (%)", izinkan_kosong=True)
        self.soh = parse_persen(data_input.get("soh"), "SoH baterai (%)", izinkan_kosong=True)

        tabel_lap = faktor["laptop"]
        self.persen_ngecas = float(tabel_lap["persen_ngecas_default"]) if persen_val is None else persen_val
        self.sisa_storage_persen = float(tabel_lap["sisa_storage_default"]) if storage_val is None else storage_val
        self.ram_gb = float(self.spesifikasi["ram_gb_standar"]) if ram_val is None else ram_val
        self.ram_terpakai_persen = float(tabel_lap["ram_terpakai_default"]) if ram_pakai_val is None else ram_pakai_val

        self.jenis_pemakaian = str(data_input.get("jenis_pemakaian") or "kantor/kuliah")
        self.selalu_tercolok = normalisasi_ya_tidak(data_input.get("selalu_tercolok", "tidak"))
        self.charge_limiter = normalisasi_ya_tidak(data_input.get("charge_limiter", "tidak"))
        self.suhu = str(data_input.get("suhu") or "normal")
        self.kipas_bising = normalisasi_ya_tidak(data_input.get("kipas_bising", "tidak"))
        storage_raw = str(data_input.get("jenis_storage") or "").strip()
        self.jenis_storage = self.spesifikasi.get("tipe_storage_standar", "SSD") if storage_raw in ("", "(sesuai model)") else storage_raw
        self.gejala_lag = str(data_input.get("gejala_lag") or "jarang")
        self.pernah_jatuh = parse_bool(data_input.get("pernah_jatuh", False))
        self.pernah_tumpah = parse_bool(data_input.get("pernah_tumpah", False))
        self.engsel_layar_masalah = parse_bool(data_input.get("engsel_layar_masalah", False))
        self.os_update = normalisasi_ya_tidak(data_input.get("os_update", "ya"), default="ya")
        self.pernah_ganti_baterai = parse_bool(data_input.get("pernah_ganti_baterai", False))
        self.usia_baterai_hari = hitung_usia_komponen_hari(data_input, self.tanggal_mulai, self.usia_hari, self.tanggal_acuan)
        self._pengali_baterai_terakhir = self._pengali_kalender_terakhir = self._bypass_siklus_terakhir = 1.0

        ada_kosong = any(v is None for v in (persen_val, storage_val, ram_val, ram_pakai_val))
        super().__init__("laptop", merek_b, model_b, hari_ke_bulan(self.usia_hari), faktor, spec is not None, ada_kosong)

    def _siapkan_spesifikasi(self, spesifikasi: dict[str, Any] | None, faktor: dict[str, Any], tahun_mulai: int, data_input: dict[str, Any] | None = None) -> dict[str, Any]:
        """Mengembalikan spesifikasi model atau menyusun default kelas acuan.

        Kelas laptop: basic, mid, atau premium. Model yang belum terdaftar
        memakai kelas & tahun rilis isian pengguna (atau default faktor.json).
        """
        if spesifikasi is not None:
            return spesifikasi
        default_lap = faktor["default_per_kelas"]["laptop"]
        kelas, info_kelas, tahun_rilis = self._resolusi_default_kelas(default_lap, tahun_mulai, data_input, self.tanggal_acuan)
        return {
            "kelas": kelas, "tahun_rilis": tahun_rilis,
            "siklus_ke_70": info_kelas.get("siklus_ke_70", default_lap.get("siklus_ke_70", 750)),
            "masa_update_os_tahun": info_kelas.get("masa_update_os_tahun", default_lap.get("masa_update_os_tahun", 8)),
            "ram_gb_standar": default_lap.get("ram_gb_standar", 8),
            "tipe_storage_standar": default_lap.get("tipe_storage_standar", "SSD"),
        }

    def perlu_keyakinan_sedang(self) -> bool:
        """Keyakinan turun ke Sedang bila SoH belum diisi atau ada input opsional kosong."""
        return (self.soh is None) or self.ada_data_kosong

    def _saran_tidak_relevan(self, teks: str) -> bool:
        """Menyaring saran yang tidak sesuai kondisi laptop yang diisikan.

        Misalnya saran migrasi HDD dibuang bila storage sudah SSD, saran RAM
        dibuang bila pemakaian RAM masih rendah, dan saran engsel dibuang bila
        engsel/layar tidak bermasalah.
        """
        t = teks.casefold()
        return any((
            "hdd" in t and self.jenis_storage == "SSD",
            "30%" in t and self.sisa_storage_persen > 30,
            "85%" in t and self.ram_terpakai_persen <= 85,
            ("tercolok" in t or "pengisi daya" in t) and self.selalu_tercolok == "tidak",
            "80%" in t and self.charge_limiter == "ya",
            "engsel" in t and not self.engsel_layar_masalah,
        ))

    def _kunci_part_relevan(self, pembatas: str, komponen: dict[str, float]) -> list[str]:
        """Mengurutkan kelompok part laptop: pembatas dulu, lalu part yang relevan.

        Kelompok tambahan ditambahkan bila kondisinya mendukung: baterai (SoH
        <= 80%), pendinginan (jarang dibersihkan atau suhu tidak normal),
        storage (masih HDD atau ruang <= 30%), dan performa (RAM <= 4 GB atau
        pemakaian RAM > 85%).
        """
        kunci = super()._kunci_part_relevan(pembatas, komponen)
        cek = (
            (self.soh is not None and self.soh <= 80.0, "baterai"),
            (self.bulan_bersih_termal is not None and (self.bulan_bersih_termal > 12 or self.suhu != "normal"), "pendinginan"),
            (self.jenis_storage == "HDD" or self.sisa_storage_persen <= 30.0, "storage"),
            (self.ram_gb <= 4.0 or self.ram_terpakai_persen > 85.0, "performa"),
        )
        return kunci + [k for kondisi, k in cek if kondisi and k not in kunci]

    def _hitung_pendinginan_dan_storage(self, usia_tahun: float) -> tuple[float, float]:
        """Menghitung sisa umur pendinginan dan storage dalam satuan bulan.

        - Pendinginan: (umur termal kelas x faktor kipas x faktor overheat -
          usia tahun) x faktor interval pembersihan termal (<=12, <=24, >24 bln).
        - Storage: (umur storage SSD/HDD - usia tahun) x faktor sisa ruang.
        Keduanya tidak pernah negatif.
        """
        assert self.bulan_bersih_termal is not None
        tabel_lap = self.faktor["laptop"]
        kelas = self.spesifikasi.get("kelas", "mid")
        kunci_termal = "maks_12" if self.bulan_bersih_termal <= 12 else ("antara_13_24" if self.bulan_bersih_termal <= 24 else "lebih_24")
        f_termal = tabel_lap["termal"][kunci_termal]
        f_kipas = ambil_nilai_tabel(tabel_lap["kipas"], self.kipas_bising, "kipas bising")
        f_overheat = tabel_lap["overheat_pendinginan"] if self.suhu == "sering overheat" else 1.0
        sisa_pendinginan = max(0.0, tahun_ke_bulan(((tabel_lap["umur_termal_kelas"][kelas] * f_kipas * f_overheat) - usia_tahun) * f_termal))

        umur_storage = ambil_nilai_tabel(tabel_lap["umur_storage"], self.jenis_storage, "jenis storage")
        f_sisa_storage = ambil_faktor_storage(self.sisa_storage_persen, tabel_lap["storage"])
        return sisa_pendinginan, max(0.0, tahun_ke_bulan((umur_storage - usia_tahun) * f_sisa_storage))

    def _hitung_software_dan_performa(self, usia_tahun: float) -> tuple[float, float]:
        """Menghitung sisa umur dukungan software dan performa (bulan).

        - Software: 0 bila pengguna menyatakan OS sudah tidak dapat update;
          selain itu dihitung dari tahun rilis + masa update OS.
        - Performa: (umur performa kelas x faktor fisik x faktor gejala - usia
          tahun) x faktor RAM (kapasitas & pemakaian > 85%) x faktor beban
          sesuai jenis pemakaian (kantor, coding, desain, gaming/rendering).
        """
        tabel_lap = self.faktor["laptop"]
        kelas = self.spesifikasi.get("kelas", "mid")
        if self.os_update == "tidak":
            sisa_software = 0.0
        else:
            if self.os_update == "tidak tahu":
                self.catatan_khusus.append("Status update OS tidak diketahui; sisa software bersifat estimasi.")
            sisa_software, akhir_os = self._hitung_sisa_software(self.spesifikasi["tahun_rilis"], self.spesifikasi["masa_update_os_tahun"], self.tanggal_acuan)
            if sisa_software <= 0 and self.os_update == "ya":
                self.catatan_khusus.append(f"Berdasarkan tahun rilis model ({self.spesifikasi['tahun_rilis']}), dukungan OS standar diperkirakan berakhir sekitar {akhir_os.month:02d}/{akhir_os.year}.")

        # Faktor RAM tergantung kapasitas (<=4 GB, 8 GB, >=16 GB) dan apakah pemakaian rutin melewati batas (85%).
        ram_cfg = tabel_lap["ram"]
        f_ram_kap = ram_cfg["maks_4"] if self.ram_gb <= 4 else (ram_cfg["menengah_8"] if self.ram_gb < 16 else ram_cfg["minimal_16"])
        f_ram = f_ram_kap * (ram_cfg["pakai_tinggi_pengali"] if self.ram_terpakai_persen > ram_cfg["batas_ram_terpakai_persen"] else 1.0)
        f_fisik = hitung_faktor_fisik([(self.pernah_jatuh, "jatuh"), (self.pernah_tumpah, "tumpah"), (self.engsel_layar_masalah, "engsel_layar")], tabel_lap["fisik"])
        f_gejala = ambil_nilai_tabel(tabel_lap["gejala"], self.gejala_lag, "gejala")
        f_beban_perf = ambil_nilai_tabel(tabel_lap["beban_performa"], self.jenis_pemakaian, "jenis pemakaian")
        # Umur performa kelas dipengaruhi kondisi fisik & gejala; sisa setelah dikurangi usia dikali faktor RAM & beban pemakaian.
        sisa_performa = max(0.0, tahun_ke_bulan(((tabel_lap["umur_performa_kelas"][kelas] * f_fisik * f_gejala) - usia_tahun) * f_ram * f_beban_perf))
        return sisa_software, sisa_performa

    def hitung_komponen(self) -> dict[str, float]:
        """Menghitung sisa umur lima komponen laptop dalam satuan bulan.

        - Baterai: siklus pengisian + penuaan kalender, dengan penyesuaian
          charger selalu tercolok, charge limiter, suhu, dan beban pemakaian.
        - Pendinginan & storage: lihat _hitung_pendinginan_dan_storage().
        - Software & performa: lihat _hitung_software_dan_performa().
        Pengali stresor baterai disimpan agar dipakai ulang oleh simulasi ganti
        baterai di hitung_sisa_umur().
        """
        assert self.bulan_bersih_termal is not None
        self.catatan_khusus, self.peringatan = [], []
        tabel_lap = self.faktor["laptop"]
        if not self.model_ada:
            self.catatan_khusus.append(f"Model belum terdaftar; tahun rilis acuan {self.spesifikasi['tahun_rilis']} dan spesifikasi mengikuti kelas {self.spesifikasi.get('kelas', 'mid')}.")
        self._cek_tanggal_mulai_vs_rilis(self.tanggal_mulai, self.spesifikasi)
        if self.bulan_bersih_termal > self.usia_bulan + 1:
            self.peringatan.append(f"{self.bulan_bersih_termal:g} bulan sejak pembersihan termal lebih lama dari usia laptop ({self.usia_bulan:.0f} bulan). Periksa kembali isian.")

        redaman = float(tabel_lap.get("redaman_stresor", 0.55))
        f_panas = ambil_nilai_tabel(tabel_lap["panas"], self.suhu, "suhu")
        f_tercolok = ambil_nilai_tabel(tabel_lap["tercolok"], self.selalu_tercolok, "charger tercolok")
        f_limiter = ambil_nilai_tabel(tabel_lap.get("charge_limiter", {"tidak": 1.0, "ya": 0.8}), self.charge_limiter, "charge limiter", "tidak")
        f_beban = ambil_nilai_tabel(tabel_lap["beban_baterai"], self.jenis_pemakaian, "jenis pemakaian")

        # Penuaan siklus dipengaruhi suhu, charger tercolok, limiter, dan beban; saat selalu tercolok sebagian siklus baterai dilewati.
        self._pengali_baterai_terakhir = gabung_stresor([f_panas, f_tercolok, f_limiter, f_beban], redaman)
        self._bypass_siklus_terakhir = float(tabel_lap.get("bypass_siklus_tercolok", 0.45)) if self.selalu_tercolok == "ya" else 1.0
        # Penuaan kalender: tercolok terus tanpa limiter memperbesar stres, sedangkan charge limiter (~80%) memperkecilnya.
        f_tercolok_kal = float(tabel_lap.get("kalender_tercolok_tanpa_limiter", 1.45)) if (self.selalu_tercolok == "ya" and self.charge_limiter != "ya") else 1.0
        f_limiter_kal = float(tabel_lap.get("kalender_charge_limiter", 0.65)) if self.charge_limiter == "ya" else 1.0
        self._pengali_kalender_terakhir = gabung_stresor([f_panas, f_tercolok_kal, f_limiter_kal], redaman)

        sisa_baterai, cat_baterai = self._hitung_komponen_baterai(
            self.spesifikasi["siklus_ke_70"], self.jumlah_ngecas, self.persen_ngecas,
            self._pengali_baterai_terakhir, self.soh, self.usia_baterai_hari, tabel_lap,
            pengali_kalender=self._pengali_kalender_terakhir, faktor_bypass_siklus=self._bypass_siklus_terakhir,
        )
        self.catatan_khusus.extend(cat_baterai)
        usia_tahun = self.usia_bulan / BULAN_PER_TAHUN
        sisa_pendinginan, sisa_storage = self._hitung_pendinginan_dan_storage(usia_tahun)
        sisa_software, sisa_performa = self._hitung_software_dan_performa(usia_tahun)
        return {"baterai": sisa_baterai, "pendinginan": sisa_pendinginan, "storage": sisa_storage, "software": sisa_software, "performa": sisa_performa}

    def _hitung_komponen_aus(self) -> list[dict[str, str]]:
        """Menyusun jadwal perawatan laptop: kipas, thermal paste, dan storage.

        Posisi siklus dihitung dari bulan sejak pembersihan termal terakhir dan
        dari kondisi sisa ruang storage saat ini.
        """
        assert self.bulan_bersih_termal is not None
        tabel = self.faktor["laptop"]
        int_kipas, int_paste = float(tabel.get("interval_bersih_kipas_bulan", 6)), float(tabel.get("interval_ganti_paste_bulan", 18))
        return [
            buat_item_jadwal("Bersihkan Kipas & Ventilasi Debu", self.bulan_bersih_termal, int_kipas),
            buat_item_jadwal("Ganti Thermal Paste Prosesor", self.bulan_bersih_termal, int_paste, "Jadwalkan Repaste"),
            buat_item_jadwal("Optimasi Storage (<70% Terpakai)", self._siklus_storage_bulan(self.sisa_storage_persen, 6.0), 6.0),
        ]

    def hitung_sisa_umur(self) -> HasilEstimasi:
        """Menghitung estimasi Laptop beserta simulasi ganti baterai dan jadwal servis.

        Simulasi menghitung ulang komponen baterai seolah baru (SoH 100%, usia 0)
        lalu membandingkan sisa umur sebelum dan sesudah penggantian. Jika selisih
        minimal batas_saran_ganti_baterai_bulan, muncul saran untuk mengganti baterai.
        """
        hasil = super().hitung_sisa_umur()
        hasil.komponen_aus = self._hitung_komponen_aus()
        _, tanpa_ganti, dengan_ganti = self._simulasi_ganti_baterai(
            hasil, self.spesifikasi["siklus_ke_70"], self.jumlah_ngecas, self.persen_ngecas,
            self._pengali_baterai_terakhir, self.faktor["laptop"], self._pengali_kalender_terakhir, self._bypass_siklus_terakhir,
        )
        selisih = dengan_ganti - tanpa_ganti
        teks_baterai = f"Ganti baterai bisa memperpanjang umur laptop sekitar {selisih:.1f} bulan." if selisih >= self.faktor["laptop"]["batas_saran_ganti_baterai_bulan"] else "Ganti baterai tidak banyak membantu karena pembatasnya bukan baterai."
        hasil.saran_ganti_baterai = teks_baterai
        hasil.saran = [teks_baterai] + hasil.saran
        return hasil


# =============================================================================
# BAGIAN 10 — EVALUASI BANYAK BARANG & DETEKSI PERANGKAT LOKAL
# Isi:
# - evaluasi_banyak_barang(daftar_barang) : contoh polimorfisme; satu loop
#   memanggil hitung_sisa_umur() untuk objek kategori apa pun.
# - parse_battery_report_xml(xml_teks) : membaca XML laporan baterai Windows,
#   menjumlahkan DesignCapacity & FullChargeCapacity, menghitung SoH (%).
# - _rapikan_kapasitas_ram_gb(...) : membulatkan RAM terbaca OS ke ukuran
#   modul umum (4, 6, 8, 12, 16, 24, 32, dst.) bila selisihnya wajar.
# - _deteksi_identitas_windows() : baca merek & nama produk dari Registry BIOS.
# - _deteksi_ram_gb_lokal(sistem) : RAM fisik via API OS (Windows/macOS/Linux).
# - _deteksi_soh_lokal(sistem) : SoH baterai dari powercfg/ioreg/sysfs.
# - deteksi_perangkat_lokal() : menggabungkan semuanya (merek, model_produk,
#   ram_gb, soh, sisa_storage_persen, pesan) untuk tombol "Deteksi Laptop Ini".
# Semua fungsi deteksi gagal dengan aman (mengembalikan None/pesan) bila
# informasi tidak tersedia; tidak memakai pustaka eksternal.
# =============================================================================


def evaluasi_banyak_barang(daftar_barang: list[Barang]) -> list[HasilEstimasi]:
    """Memanggil hitung_sisa_umur() secara polimorfik untuk beragam objek Barang.

    Satu perulangan yang sama berlaku untuk HP, PanciListrik, dan Laptop karena
    semuanya mewarisi Barang dan memiliki metode hitung_sisa_umur(). Dipakai
    oleh demo CLI (python gui.py --demo).
    """
    return [barang.hitung_sisa_umur() for barang in daftar_barang]


def parse_battery_report_xml(xml_teks: str) -> dict[str, Any]:
    """Mengekstrak DesignCapacity, FullChargeCapacity, dan SoH dari XML battery report.

    XML dihasilkan perintah powercfg /batteryreport /xml. Semua elemen
    DesignCapacity dan FullChargeCapacity dijumlahkan (mendukung beberapa
    baterai), lalu SoH = min(100, FullChargeCapacity / DesignCapacity * 100).
    Mengembalikan {"design_mwh", "full_mwh", "soh"}; nilai None bila gagal
    dibaca atau data tidak lengkap (tidak pernah melempar error ke pemanggil).
    """
    hasil: dict[str, Any] = {"design_mwh": None, "full_mwh": None, "soh": None}
    if not str(xml_teks or "").strip():
        return hasil
    try:
        akar = ET.fromstring(xml_teks)
    except ET.ParseError:
        return hasil

    def jumlahkan_tag(tag_akhir: str) -> float | None:
        nilai = [
            float(el.text.strip()) for el in akar.iter()
            if el.tag.rsplit("}", 1)[-1] == tag_akhir and el.text and el.text.strip().isdigit()
        ]
        return sum(nilai) if nilai else None

    design, full = jumlahkan_tag("DesignCapacity"), jumlahkan_tag("FullChargeCapacity")
    hasil["design_mwh"], hasil["full_mwh"] = design, full
    if design and full and design > 0:
        hasil["soh"] = round(min(100.0, (full / design) * 100.0), 1)
    return hasil


def _rapikan_kapasitas_ram_gb(ram_gb_mentah: float) -> float:
    """Membulatkan kapasitas RAM terbaca OS ke ukuran modul umum bila wajar.

    OS sering melaporkan sedikit di bawah ukuran fisik (mis. 7.8 GB untuk
    modul 8 GB). Bila nilai berada dalam 85%..105% dari ukuran umum (4, 6, 8,
    12, 16, 24, 32, 48, 64, 96, 128 GB), dikembalikan ukuran umum itu; selain
    itu dibulatkan 1 desimal.
    """
    for ukuran in (4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128):
        if ukuran * 0.85 <= ram_gb_mentah <= ukuran * 1.05:
            return float(ukuran)
    return round(ram_gb_mentah, 1)


def _deteksi_identitas_windows() -> tuple[str | None, str]:
    """Membaca merek & nama produk laptop dari Registry BIOS Windows.

    Membaca SystemManufacturer & SystemProductName di
    HARDWARE\\DESCRIPTION\\System\\BIOS lewat modul standar winreg, lalu
    mencocokkan nama pabrikan ke label merek yang dikenal (Asus, Acer, Lenovo,
    HP, Apple, Dell, MSI, Axioo, Advan). Mengembalikan (merek_atau_None,
    nama_produk) dan tidak melempar error bila gagal.
    """
    pola_merek = (
        ("asus", "Asus"), ("acer", "Acer"), ("lenovo", "Lenovo"), ("hewlett", "HP"),
        ("hp", "HP"), ("apple", "Apple"), ("dell", "Dell"), ("msi", "MSI"),
        ("micro-star", "MSI"), ("axioo", "Axioo"), ("advan", "Advan"),
    )
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\BIOS") as kunci:
            manuf, _ = winreg.QueryValueEx(kunci, "SystemManufacturer")
            try:
                produk, _ = winreg.QueryValueEx(kunci, "SystemProductName")
            except OSError:
                produk = ""
        teks = str(manuf or "").casefold()
        merek_det = next((label for pola, label in pola_merek if pola in teks), None)
        return merek_det, str(produk or "").strip()
    except OSError:
        return None, ""


def _deteksi_ram_gb_lokal(sistem: str) -> float | None:
    """Mengambil kapasitas RAM fisik (GB) memakai API OS bawaan Python.

    - Windows : GlobalMemoryStatusEx via ctypes (ullTotalPhys).
    - macOS   : sysctl -n hw.memsize.
    - Linux   : baris MemTotal di /proc/meminfo.
    Hasil dirapikan dengan _rapikan_kapasitas_ram_gb(); None bila gagal.
    """
    try:
        if sistem == "Windows":
            kolom_ulong = ("dwLength", "dwMemoryLoad")
            kolom_ulonglong = (
                "ullTotalPhys", "ullAvailPhys", "ullTotalPageFile", "ullAvailPageFile",
                "ullTotalVirtual", "ullAvailVirtual", "sullAvailExtendedVirtual",
            )
            class _MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [(n, ctypes.c_ulong) for n in kolom_ulong] + [(n, ctypes.c_ulonglong) for n in kolom_ulonglong]

            stat = _MEMORYSTATUSEX(dwLength=ctypes.sizeof(_MEMORYSTATUSEX))
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):  # type: ignore[attr-defined]
                return _rapikan_kapasitas_ram_gb(stat.ullTotalPhys / (1024 ** 3))
        elif sistem == "Darwin":
            out = subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True, timeout=4).strip()
            if out.isdigit():
                return _rapikan_kapasitas_ram_gb(int(out) / (1024 ** 3))
        elif os.path.exists("/proc/meminfo"):
            with open("/proc/meminfo", encoding="utf-8") as berkas:
                for baris in berkas:
                    if baris.startswith("MemTotal:"):
                        return _rapikan_kapasitas_ram_gb(int(baris.split()[1]) / (1024 ** 2))
    except Exception:
        pass
    return None


def _deteksi_soh_lokal(sistem: str) -> float | None:
    """Mendeteksi SoH baterai (%) dari laporan sistem operasi jika tersedia.

    - Windows : menjalankan powercfg /batteryreport /xml ke berkas sementara,
      membaca XML-nya dengan parse_battery_report_xml(), lalu menghapus berkas
      sementara (selalu di finally).
    - macOS   : ioreg AppleSmartBattery (DesignCapacity vs kapasitas penuh).
    - Linux   : /sys/class/power_supply/BAT*/energy_full atau charge_full
      dibanding *_design.
    Mengembalikan float 0..100 atau None bila tidak tersedia/gagal.
    """
    if sistem == "Windows":
        fd, path_xml = tempfile.mkstemp(prefix="batrep_", suffix=".xml")
        os.close(fd)
        try:
            subprocess.run(
                ["powercfg", "/batteryreport", "/xml", "/output", path_xml],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=8, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=False,
            )
            if os.path.exists(path_xml) and os.path.getsize(path_xml) > 0:
                with open(path_xml, encoding="utf-8", errors="ignore") as berkas:
                    return parse_battery_report_xml(berkas.read()).get("soh")
        except Exception:
            return None
        finally:
            if os.path.exists(path_xml):
                try:
                    os.remove(path_xml)
                except OSError:
                    pass
    elif sistem == "Darwin":
        try:
            out = subprocess.check_output(["ioreg", "-rw0", "-f", "-p", "AppleSmartBattery"], text=True, timeout=5)
            design = re.search(r'"DesignCapacity"\s*=\s*(\d+)', out)
            full = re.search(r'"(?:NominalChargeCapacity|AppleRawMaxCapacity)"\s*=\s*(\d+)', out)
            if design and full and int(design.group(1)) > 0:
                return round(min(100.0, (int(full.group(1)) / int(design.group(1))) * 100.0), 1)
        except Exception:
            return None
    elif os.path.isdir("/sys/class/power_supply"):
        try:
            for nama in sorted(os.listdir("/sys/class/power_supply")):
                if not nama.startswith("BAT"):
                    continue
                folder = os.path.join("/sys/class/power_supply", nama)
                for f_now, f_des in (("energy_full", "energy_full_design"), ("charge_full", "charge_full_design")):
                    p_now, p_des = os.path.join(folder, f_now), os.path.join(folder, f_des)
                    if os.path.exists(p_now) and os.path.exists(p_des):
                        with open(p_now, encoding="utf-8") as fn, open(p_des, encoding="utf-8") as fd_:
                            v_now, v_des = float(fn.read().strip()), float(fd_.read().strip())
                        if v_des > 0:
                            return round(min(100.0, (v_now / v_des) * 100.0), 1)
        except Exception:
            return None
    return None


def deteksi_perangkat_lokal() -> dict[str, Any]:
    """Mendeteksi RAM, sisa storage, merek, model produk, dan SoH laptop ini.

    Fungsi ini dipanggil tombol "Deteksi Laptop Ini" di GUI. Hasilnya dict:
    {"sukses", "merek", "model_produk", "ram_gb", "soh", "sisa_storage_persen",
    "pesan"}. Sisa storage dihitung dari shutil.disk_usage(partisi sistem).
    "sukses" True bila minimal satu dari merek/RAM/SoH/sisa storage terbaca.
    Semua kegagalan ditangani aman (nilai None + pesan penjelasan).
    """
    sistem = platform.system()
    merek_lokal, produk_lokal = _deteksi_identitas_windows() if sistem == "Windows" else (("Apple", "") if sistem == "Darwin" else (None, ""))
    hasil: dict[str, Any] = {
        "sukses": False, "merek": merek_lokal, "model_produk": produk_lokal,
        "ram_gb": _deteksi_ram_gb_lokal(sistem), "soh": _deteksi_soh_lokal(sistem),
        "sisa_storage_persen": None, "pesan": "",
    }
    try:
        disk = shutil.disk_usage(os.path.abspath(os.sep))
        if disk.total > 0:
            hasil["sisa_storage_persen"] = round((disk.free / disk.total) * 100.0, 1)
    except OSError:
        pass

    terisi = [k for k in ("merek", "ram_gb", "soh", "sisa_storage_persen") if hasil[k] is not None]
    hasil["sukses"] = bool(terisi)
    if not terisi:
        hasil["pesan"] = "Tidak ada informasi perangkat keras yang dapat dibaca otomatis pada sistem ini."
    elif hasil["soh"] is None:
        hasil["pesan"] = "RAM & sisa storage terbaca, tetapi SoH baterai tidak tersedia (PC desktop / dibatasi sistem)."
    else:
        hasil["pesan"] = "Spesifikasi utama laptop berhasil dideteksi dari sistem lokal."
    return hasil


# =============================================================================
# BAGIAN 11 — DATA CADANGAN & PENGELOLA BERKAS (PengelolaFile)
# Isi:
# - DEFAULT_DATA_MODEL : data cadangan minimal bila data_model.json hilang/rusak.
# - PengelolaFile :
#   * __init__(folder_kerja) : menentukan lokasi data_model.json & faktor.json.
#   * _validasi_data_model / _baca_json_aman : membaca JSON, memvalidasi
#     struktur & spesifikasi; bila rusak kembalikan cadangan + pesan peringatan.
#   * baca_data_model() / baca_faktor() : pembungkus fungsi di atas dengan
#     jalur berkas masing-masing.
#   * daftar_kategori / daftar_merek / daftar_model / model_sudah_ada /
#     ambil_spesifikasi : melayani isi dropdown & pencarian model.
#   * _tulis_atomik : tulis ke berkas .tmp lalu os.replace agar berkas asli
#     tidak rusak bila proses gagal di tengah.
#   * _baca_model_untuk_edit / _simpan_data_model : validasi & simpan aman;
#     bila data_model.json rusak, tambah/hapus ditolak agar data tidak hilang.
#   * tambah_model(...) : validasi spesifikasi, tambah/update model (tanpa
#     peka huruf besar-kecil), lalu simpan.
#   * hapus_model(...) : hapus model; hapus merek bila semua modelnya habis.
# =============================================================================

# Nilai cadangan internal jika file data_model.json hilang atau rusak (asumsi minimal).
DEFAULT_DATA_MODEL: dict[str, Any] = {
    "hp": {"Infinix": {"Hot 50": {"kelas": "entry", "kapasitas_mah": 5000, "tahun_rilis": 2024, "bulan_rilis": 9, "masa_update_tahun": 2, "siklus_ke_70": 1100}}},
    "panci_listrik": {"Advance": {"C-310": {"kelas": "low-watt", "daya_watt": 400, "kapasitas_liter": 1.6, "lapisan_pabrik": "Keramik Anti-Lengket", "umur_tahun_standar": 3, "interval_rawat_bulan": 1}}},
    "laptop": {"Asus": {"Vivobook": {"kelas": "mid", "tahun_rilis": 2022, "bulan_rilis": 6, "kapasitas_wh": 42, "ram_gb_standar": 8, "tipe_storage_standar": "SSD", "siklus_ke_70": 1250, "masa_update_os_tahun": 8}}},
}


class PengelolaFile:
    """Mengelola pembacaan & penulisan data_model.json dan faktor.json.

    Tanggung jawab:
    - membaca kedua berkas JSON dengan validasi struktur & spesifikasi; bila
      rusak/hilang mengembalikan salinan data cadangan + pesan peringatan;
    - melayani daftar kategori/merek/model dan pencarian spesifikasi;
    - menambah/memperbarui/menghapus model dengan penulisan atomik (.tmp lalu
      os.replace) dan menolak edit bila data_model.json sedang rusak agar data
      pengguna tidak tertimpa nilai cadangan.
    """

    def __init__(self, folder_kerja: str | None = None) -> None:
        """Menentukan lokasi kedua berkas data.

        folder_kerja default = folder "data" di direktori yang sama dengan
        mesin.py. Menyimpan path lengkap di self.path_model (data_model.json)
        dan self.path_faktor (faktor.json).
        """
        dasar = folder_kerja or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
        self.path_model = os.path.join(dasar, "data_model.json")
        self.path_faktor = os.path.join(dasar, "faktor.json")

    def _validasi_data_model(self, data: dict[str, Any], kunci_wajib: tuple[str, ...]) -> None:
        """Memastikan struktur kategori/merek/model dan tiap spesifikasi valid.

        Untuk setiap kategori wajib: memeriksa level merek & model berupa
        dictionary, lalu memvalidasi spesifikasi tiap model dengan
        validasi_spesifikasi_baru(). Melempar ValueError berisi lokasi
        (kategori/merek/model) yang bermasalah.
        """
        for kategori in kunci_wajib:
            daftar_merek = data[kategori]
            if not isinstance(daftar_merek, dict):
                raise ValueError(f"data_model.json: kategori '{kategori}' harus berupa objek.")
            for merek, daftar_model in daftar_merek.items():
                if not isinstance(daftar_model, dict):
                    raise ValueError(f"data_model.json: daftar model '{kategori}/{merek}' harus berupa objek.")
                for model, spesifikasi in daftar_model.items():
                    if not isinstance(spesifikasi, dict):
                        raise ValueError(f"data_model.json: spesifikasi '{kategori}/{merek}/{model}' harus berupa objek.")
                    try:
                        validasi_spesifikasi_baru(kategori, spesifikasi)
                    except (TypeError, ValueError) as err:
                        raise ValueError(f"Spesifikasi '{kategori}/{merek}/{model}' tidak valid: {err}") from err

    def _baca_json_aman(
        self, path_file: str, cadangan: dict[str, Any], nama_file: str, kunci_wajib: tuple[str, ...]
    ) -> tuple[dict[str, Any], str | None]:
        """Membaca berkas JSON dengan aman; cadangan bila hilang atau rusak.

        Memeriksa: berkas bisa dibaca, isinya dictionary, semua kunci_wajib ada,
        nilai tiap kategori di faktor.json berupa dict, dan (khusus
        data_model.json) seluruh spesifikasi lolos validasi. Bila ada error
        FileNotFoundError/JSONDecodeError/ValueError/OSError, mengembalikan
        salinan dalam (deepcopy) dari cadangan + pesan peringatan; bila sukses
        mengembalikan (data, None).
        """
        try:
            with open(path_file, "r", encoding="utf-8") as berkas:
                data = json.load(berkas)
            if not isinstance(data, dict) or not all(k in data for k in kunci_wajib):
                raise ValueError("Struktur JSON tidak lengkap atau bukan dictionary.")
            if nama_file == "faktor.json" and not all(isinstance(data.get(k), dict) for k in kunci_wajib):
                raise ValueError("Struktur faktor.json tidak valid.")
            if nama_file == "data_model.json":
                self._validasi_data_model(data, kunci_wajib)
            return data, None
        except (FileNotFoundError, json.JSONDecodeError, ValueError, OSError) as err:
            akhiran = " Program memakai nilai default." if cadangan else ""
            return copy.deepcopy(cadangan), f"File {nama_file} tidak dapat dibaca ({err}).{akhiran}"

    def baca_data_model(self) -> tuple[dict[str, Any], str | None]:
        """Membaca data_model.json; mengembalikan (data_model, pesan_error_atau_None).

        Kunci wajib: hp, panci_listrik, laptop. Bila rusak, data cadangan
        DEFAULT_DATA_MODEL dipakai dan pesan peringatan dikembalikan.
        """
        return self._baca_json_aman(self.path_model, DEFAULT_DATA_MODEL, "data_model.json", ("hp", "panci_listrik", "laptop"))

    def baca_faktor(self) -> tuple[dict[str, Any], str | None]:
        """Membaca faktor.json; mengembalikan (faktor, pesan_error_atau_None).

        Kunci wajib: hp, panci_listrik, laptop, status (semuanya harus berupa
        objek/dict). Bila rusak, dipakai dictionary kosong + pesan peringatan
        sehingga GUI menampilkan error konfigurasi.
        """
        return self._baca_json_aman(self.path_faktor, {}, "faktor.json", ("hp", "panci_listrik", "laptop", "status"))

    def daftar_kategori(self, data_model: dict[str, Any]) -> list[str]:
        """Mengambil nama kategori aktif (kunci berawalan "_" diabaikan)."""
        return [k for k in data_model if not k.startswith("_")]

    def daftar_merek(self, data_model: dict[str, Any], kategori: str) -> list[str]:
        """Mengembalikan daftar merek yang tersedia pada suatu kategori."""
        return list(data_model.get(kategori, {}).keys())

    def daftar_model(self, data_model: dict[str, Any], kategori: str, merek: str) -> list[str]:
        """Mengembalikan daftar model untuk merek tertentu (tanpa peka huruf besar-kecil)."""
        kat_map = data_model.get(kategori, {})
        merek_asli = cari_kunci_casefold(kat_map, merek)
        return list(kat_map.get(merek_asli, {}).keys()) if merek_asli else []

    def model_sudah_ada(self, data_model: dict[str, Any], kategori: str, merek: str, model: str) -> bool:
        """Mengecek apakah kombinasi merek & model sudah terdaftar (case-insensitive)."""
        return self.ambil_spesifikasi(data_model, kategori, merek, model) is not None

    def ambil_spesifikasi(self, data_model: dict[str, Any], kategori: str, merek: str, model: str) -> dict[str, Any] | None:
        """Mengambil dict spesifikasi model (case-insensitive); None bila tidak ada."""
        return cari_spesifikasi(data_model, kategori, merek, model)[2]

    def _tulis_atomik(self, path_target: str, penulis_fn: Any, newline: str | None = None, encoding: str = "utf-8") -> tuple[bool, Any]:
        """Menulis berkas secara atomik: tulis ke ".tmp" lalu os.replace.

        penulis_fn dipanggil dengan handle berkas sementara untuk menulis isi
        (mis. json.dump). Bila berhasil, berkas asli diganti sekaligus sehingga
        tidak pernah setengah tertulis. Bila gagal (PermissionError/OSError),
        berkas sementara dihapus dan dikembalikan (False, error).
        """
        path_sementara = path_target + ".tmp"
        try:
            with open(path_sementara, "w", newline=newline, encoding=encoding) as berkas:
                penulis_fn(berkas)
            os.replace(path_sementara, path_target)
            return True, None
        except (PermissionError, OSError) as err:
            if os.path.exists(path_sementara):
                try:
                    os.remove(path_sementara)
                except OSError:
                    pass
            return False, err

    def _baca_model_untuk_edit(self, kategori: str, merek: str, model: str, aksi: str) -> tuple[dict[str, Any] | None, str, str, str]:
        """Memvalidasi parameter edit dan membaca data_model.json dengan aman.

        Mengembalikan (data_model_atau_None, merek_bersih, model_bersih,
        pesan_error). Bila data_model.json sedang rusak/hilang, aksi simpan/hapus
        ditolak (data_model=None) agar berkas asli tidak tertimpa data cadangan.
        """
        if kategori not in ("hp", "panci_listrik", "laptop"):
            return None, "", "", f"Kategori '{kategori}' tidak valid."
        merek_bersih, model_bersih = str(merek).strip(), str(model).strip()
        if not merek_bersih or not model_bersih:
            return None, "", "", "Merek dan nama model tidak boleh kosong."
        data_model, peringatan = self.baca_data_model()
        if peringatan:
            # Jangan menimpa file asli dengan nilai cadangan: data pengguna bisa hilang.
            return None, "", "", f"Model tidak {aksi} agar file asli tidak tertimpa. {peringatan} Perbaiki atau pulihkan data_model.json terlebih dahulu."
        return data_model, merek_bersih, model_bersih, ""

    def _simpan_data_model(self, data_model: dict[str, Any], pesan_sukses: str) -> tuple[bool, str]:
        """Menulis data_model.json secara atomik lalu kembalikan (sukses, pesan).

        Isi ditulis dengan indentasi 2 spasi dan karakter non-ASCII apa adanya
        (ensure_ascii=False) agar nama model tetap terbaca.
        """
        sukses, err = self._tulis_atomik(self.path_model, lambda b: json.dump(data_model, b, indent=2, ensure_ascii=False))
        return (True, pesan_sukses) if sukses else (False, f"Gagal menyimpan data_model.json: {err}")

    def tambah_model(self, kategori: str, merek: str, model: str, spesifikasi: dict[str, Any]) -> tuple[bool, str]:
        """Menambah atau memperbarui model di data_model.json.

        Langkah: validasi spesifikasi (validasi_spesifikasi_baru) -> baca data
        lama dengan aman -> cari merek/model lama tanpa peka huruf besar-kecil
        (bila sudah ada, kunci lama dipertahankan dan isinya ditimpa) -> simpan
        atomik. Mengembalikan (sukses, pesan untuk pengguna).
        """
        try:
            spec_tervalidasi = validasi_spesifikasi_baru(kategori, spesifikasi)
        except ValueError as err:
            return False, str(err)
        data_model, merek_bersih, model_bersih, err_msg = self._baca_model_untuk_edit(kategori, merek, model, "disimpan")
        if data_model is None:
            return False, err_msg

        kat_map = data_model.setdefault(kategori, {})
        merek_kanonik, model_kanonik, spec_lama = cari_spesifikasi(data_model, kategori, merek_bersih, model_bersih)
        merek_simpan = merek_kanonik if merek_kanonik in kat_map else merek_bersih
        model_simpan = model_kanonik if spec_lama is not None else model_bersih
        kat_map.setdefault(merek_simpan, {})[model_simpan] = spec_tervalidasi
        return self._simpan_data_model(data_model, f"Model '{merek_simpan} {model_simpan}' berhasil disimpan.")

    def hapus_model(self, kategori: str, merek: str, model: str) -> tuple[bool, str]:
        """Menghapus model dari data_model.json (tanpa peka huruf besar-kecil).

        Bila model tidak ditemukan, mengembalikan (False, pesan). Setelah model
        dihapus, merek yang tidak punya model lagi ikut dihapus agar data rapi,
        lalu berkas disimpan atomik. Mengembalikan (sukses, pesan).
        """
        data_model, merek_bersih, model_bersih, err_msg = self._baca_model_untuk_edit(kategori, merek, model, "dihapus")
        if data_model is None:
            return False, err_msg

        merek_kanonik, model_kanonik, spec_lama = cari_spesifikasi(data_model, kategori, merek_bersih, model_bersih)
        if spec_lama is None or merek_kanonik is None or model_kanonik is None:
            return False, f"Model '{merek_bersih} {model_bersih}' tidak ditemukan pada kategori '{kategori}'."

        del data_model[kategori][merek_kanonik][model_kanonik]
        if not data_model[kategori][merek_kanonik]:
            del data_model[kategori][merek_kanonik]
        return self._simpan_data_model(data_model, f"Model '{merek_kanonik} {model_kanonik}' berhasil dihapus.")

