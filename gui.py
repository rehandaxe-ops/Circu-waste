"""Antarmuka grafis (Tkinter) Estimator Sisa Umur Pakai Barang.

Modul ini adalah titik masuk aplikasi dan berisi seluruh komponen tampilan.
Seluruh perhitungan dilakukan oleh mesin.py; modul ini hanya mengumpulkan
input, meneruskannya ke kelas kategori, lalu menampilkan hasil.

Peta bagian berkas ini (cari penanda "BAGIAN n")
------------------------------------------------
Bagian 1  Impor, konstanta tema (font, PALET warna, kategori didukung), dan
          petunjuk cara mengecek SoH per kategori.
Bagian 2  Fungsi bantu form & pembuat form per kategori (HP, Panci Listrik,
          Laptop): opsi dropdown dari faktor.json, format bulan, toggle ganti
          part, label WAJIB + bingkai validasi, penyusun grid form.
Bagian 3  Area gulir (scroll): kanvas + scrollbar, gulir mouse lintas OS,
          dan garis pemisah.
Bagian 4  GUIKomponenMixin : membangun tab Estimasi (panel kiri form, panel
          kanan hasil) & tab Tambah Model, menangani perubahan dropdown dan
          info spesifikasi model.
Bagian 5  GUIHasilMixin : _hitung_estimasi(), _tampilkan_hasil(), reset
          panel hasil, dan penggambaran grafik batang komponen.
Bagian 6  GUIAksiMixin : contoh cepat 1-klik, Deteksi Laptop Ini, muat
          spesifikasi model lama, simpan model baru, hapus model.
Bagian 7  AplikasiGUI : kelas utama, memuat konfigurasi, tema/ttk, kerangka
          jendela (header + notebook 2 tab), pintasan F5 / Ctrl+Enter.
Bagian 8  demo_polimorfisme() & main() (GUI atau --demo).

Cara menjalankan
----------------
- Aplikasi GUI : python gui.py
- Demo CLI     : python gui.py --demo
  Menjalankan satu perulangan polimorfik hitung_sisa_umur() untuk objek HP,
  PanciListrik, dan Laptop lalu mencetak ringkasan hasil ke terminal.

Alur pemakaian GUI
------------------
1. Aplikasi mulai -> AplikasiGUI.__init__ membaca data_model.json dan
   faktor.json lewat PengelolaFile. Jika faktor.json rusak, muncul error dan
   jendela ditutup; jika data_model.json rusak, dipakai data cadangan dan
   muncul peringatan.
2. Tab "Estimasi" aktif. Pengguna memilih kategori (hp/panci_listrik/laptop),
   merek, dan model. _saat_kategori_berubah() membangun form yang sesuai;
   _perbarui_info_model() menampilkan spesifikasi acuan atau membuka kolom
   kelas/tahun rilis bila model belum terdaftar.
3. Pengguna mengisi form (kolom WAJIB bertanda lencana merah; bingkai input
   merah saat kosong, hijau saat terisi) lalu menekan Hitung Estimasi (atau
   F5 / Ctrl+Enter). _hitung_estimasi() membentuk objek HP/PanciListrik/Laptop,
   memanggil hitung_sisa_umur(), dan menangkap ValueError sebagai pesan error.
4. _tampilkan_hasil() mengisi panel kanan: sisa umur, badge status berwarna,
   peringatan data, info listrik (panci), tabel komponen, diagram batang
   komponen dengan garis ambang Waspada/Aman, jadwal perawatan, catatan
   khusus, saran, disclaimer, tabel rekomendasi part & harga, dan tabel
   potensi pemanfaatan ulang.
5. Tab "Tambah Model" dipakai untuk menambah/menimpa model di
   data_model.json. Spesifikasi divalidasi validasi_spesifikasi_baru() lalu
   disimpan lewat PengelolaFile.tambah_model(); "Hapus Model Ini" memanggil
   hapus_model() setelah konfirmasi.
6. Tombol "Contoh cepat" mengisi form dengan data demo lalu langsung
   menghitung. Tombol "Deteksi Laptop Ini" (hanya aktif di kategori Laptop)
   memanggil deteksi_perangkat_lokal() dan mengisi merek/model/SoH/RAM/sisa
   storage yang terbaca.

Peta kelas & mixin
------------------
- GUIKomponenMixin : komponen visual (tab, panel, form, dropdown, info model).
- GUIHasilMixin    : perhitungan & penayangan hasil + grafik komponen.
- GUIAksiMixin     : aksi tombol (demo, deteksi, tambah/muat/hapus model).
- AplikasiGUI      : mewarisi ketiganya; mengatur jendela, gaya, dan data.

Catatan teknis
--------------
- Tema memakai ttk.Style theme "clam" agar warna konsisten di Windows,
  macOS, dan Linux. FONT_UTAMA dan KURSOR_TANGAN dipilih sesuai sys.platform.
- Semua perhitungan ada di mesin.py; GUI tidak menghitung rumus umur sendiri.
- Aplikasi berjalan sepenuhnya offline tanpa membuka tautan eksternal apa pun.
"""

# =============================================================================
# BAGIAN 1 — IMPOR, KONSTANTA TEMA & PETUNJUK INPUT
# Isi:
# - Impor pustaka standar (os, sys, tkinter, datetime, typing) dan kelas/fungsi
#   dari mesin.py (HP, Laptop, PanciListrik, PengelolaFile, deteksi, dll.).
# - FONT_UTAMA & KURSOR_TANGAN : menyesuaikan font dan kursor tangan sesuai OS.
# - PALET : warna tema hijau tua (latar, permukaan, teks, aksen, warna badge
#   aman/waspada/bahaya, warna batang grafik).
# - KATEGORI_DIDUKUNG = ("hp", "panci_listrik", "laptop") : urutan kategori.
# - PETUNJUK_SOH : teks bantuan cara mengecek kesehatan baterai per kategori.
# =============================================================================

from __future__ import annotations

import os
import sys
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk
from typing import Any

from mesin import (
    BATAS_TIDAK_MEMBATASI_DEFAULT, HP, HasilEstimasi, Laptop, PanciListrik,
    PengelolaFile, ambil_ambang_status, deteksi_perangkat_lokal,
    evaluasi_banyak_barang, hitung_akhir_dukungan, validasi_spesifikasi_baru,
)

FONT_UTAMA = "Helvetica Neue" if sys.platform == "darwin" else ("Segoe UI" if sys.platform == "win32" else "DejaVu Sans")
KURSOR_TANGAN = "pointinghand" if sys.platform == "darwin" else "hand2"

PALET = {
    "latar": "#EDF2EE", "lembut": "#F6F9F6", "permukaan": "#FFFFFF", "pemisah": "#C7D2CA",
    "teks": "#121E17", "teks_sekunder": "#3F5247", "garis": "#5F6F65",
    "aksen": "#14532D", "aksen_hover": "#0F3D21", "aksen_sub": "#D1FAE5",
    "aman_bg": "#DCFCE7", "aman_fg": "#14532D", "waspada_bg": "#FEF3C7", "waspada_fg": "#92400E",
    "bahaya_bg": "#FEE2E2", "bahaya_fg": "#991B1B", "bar_latar": "#E5ECE7",
    "bar_aman": "#15803D", "bar_waspada": "#D97706", "bar_bahaya": "#DC2626",
}

KATEGORI_DIDUKUNG = ("hp", "panci_listrik", "laptop")

PETUNJUK_SOH = {
    "hp": "Cek SoH baterai di Settings > Battery (iPhone/Pixel) atau aplikasi AccuBattery. Kosongkan kolom opsional jika tidak tahu.",
    "panci_listrik": "Isi bulan/tahun mulai dipakai, rata-rata frekuensi memasak per hari, dan bulan sejak pembersihan kerak terakhir.",
    "laptop": "Di Windows jalankan powercfg /batteryreport atau cek System Report > Power di Mac. Kosongkan kolom opsional jika tidak tahu.",
}


# =============================================================================
# BAGIAN 2 — FUNGSI BANTU FORM & PEMBUAT FORM PER KATEGORI
# Fungsi di sini menerjemahkan konfigurasi faktor.json menjadi widget Tkinter.
# Isi:
# - _opsi_faktor(...) : daftar opsi dropdown dari faktor.json (mis. opsi suhu).
# - _format_bulan_manusia(bulan) : 27.4 -> "~2 tahun 3 bulan".
# - _atur_toggle_ganti(...) : mengaktifkan/menonaktifkan input bulan & tahun
#   ganti part mengikuti centang "pernah ganti ...".
# - _buat_label_field(...) : label biasa atau huruf tebal + lencana "WAJIB"
#   (merah) bila nama field diakhiri tanda "*".
# - _bungkus_input_wajib(...) : bingkai 1px di sekitar input wajib; merah saat
#   kosong, hijau saat terisi (diperbarui otomatis lewat trace StringVar).
# - _isi_grid_form(...) : loop daftar field -> membuat StringVar/BooleanVar,
#   label, dan kontrol (section, combo, bulan, tahun, check, entry) di grid.
# - buat_form_hp / buat_form_panci_listrik / buat_form_laptop : daftar field
#   tiap kategori (dikelompokkan dengan baris "section"), lalu memanggil
#   _isi_grid_form + _atur_toggle_ganti dan mendaftarkan kontrol yang
#   dikunci/dibuka saat model terdaftar/belum (widgets["kontrol_tak_terdaftar"]).
# =============================================================================


def _opsi_faktor(faktor: dict[str, Any] | None, kategori: str, subkunci: str) -> list[str]:
    """Mengambil daftar nama opsi dropdown dari faktor.json.

    Contoh: _opsi_faktor(faktor, "hp", "panas") -> ["normal", "hangat", ...].
    Mengembalikan list kosong bila kategori/subkunci tidak ada.
    """
    return list((faktor or {}).get(kategori, {}).get(subkunci, {}).keys())


def _format_bulan_manusia(bulan: float) -> str:
    """Mengubah nilai bulan (float) menjadi teks ramah baca.

    Contoh: 0 -> "0 bulan (perlu penanganan segera)"; 7.4 -> "~7 bulan";
    24.0 -> "~2 tahun"; 27.4 -> "~2 tahun 3 bulan" (dibulatkan ke bulan
    terdekat dulu).
    """
    if bulan <= 0:
        return "0 bulan (perlu penanganan segera)"
    tahun, sisa = divmod(round(bulan), 12)
    if tahun == 0:
        return f"~{sisa} bulan"
    return f"~{tahun} tahun" if sisa == 0 else f"~{tahun} tahun {sisa} bulan"


def _atur_toggle_ganti(
    vars_form: dict[str, Any], kontrol: dict[str, Any], widgets: dict[str, Any],
    kunci_toggle: str = "pernah_ganti_baterai", kunci_bulan: str = "bulan_ganti_baterai", kunci_tahun: str = "tahun_ganti_baterai",
) -> None:
    """Menghubungkan centang "pernah ganti ..." ke input bulan & tahun ganti.

    Saat centang tidak aktif, kedua input bulan/tahun ganti dinonaktifkan
    (state="disabled"); saat aktif, keduanya bisa diisi. Callback toggle
    disimpan di widgets["toggle_ganti"] agar bisa dipanggil ulang setelah
    form diisi contoh otomatis.
    """
    entri_ganti = (kontrol[kunci_bulan], kontrol[kunci_tahun])

    def ubah_status_ganti() -> None:
        state = "normal" if vars_form[kunci_toggle].get() else "disabled"
        for item in entri_ganti:
            item.configure(state=state)

    kontrol[kunci_toggle].configure(command=ubah_status_ganti)
    ubah_status_ganti()
    widgets["vars"], widgets["toggle_ganti"] = vars_form, ubah_status_ganti


def _buat_label_field(parent: tk.Misc, teks: str, bg_warna: str, style_normal: str, style_wajib: str, wajib: bool = False) -> tk.Widget:
    """Membuat label untuk satu kolom form.

    Field wajib (nama diakhiri "*") ditampilkan huruf tebal dengan lencana
    "WAJIB" merah; tanda "*" dibuang dari teks label. Field biasa memakai
    label standar.
    """
    if not wajib:
        return ttk.Label(parent, text=teks, style=style_normal)
    wadah = tk.Frame(parent, bg=bg_warna)
    ttk.Label(wadah, text=teks.rstrip().removesuffix("*").strip(), style=style_wajib).pack(side="left")
    tk.Label(wadah, text="WAJIB", bg=PALET["bahaya_bg"], fg=PALET["bahaya_fg"], font=(FONT_UTAMA, 7, "bold"), padx=5, pady=1).pack(side="left", padx=(6, 0))
    return wadah


def _bungkus_input_wajib(parent: tk.Misc, var: tk.StringVar, pembuat_widget: Any) -> tuple[tk.Frame, tk.Widget]:
    """Membungkus input wajib dengan bingkai validasi 1px.

    Setiap perubahan isi StringVar memeriksa kosong/terisi: bingkai merah
    (bar_bahaya) bila kosong, hijau (bar_aman) bila terisi. Mengembalikan
    (frame_pembungkus, widget_input) agar pemanggil bisa menata letaknya.
    """
    bingkai = tk.Frame(parent, bg=PALET["bar_bahaya"], padx=1, pady=1)
    widget_input = pembuat_widget(bingkai)
    widget_input.pack(fill="both", expand=True)

    def perbarui_bingkai(*_args: Any) -> None:
        try:
            if bingkai.winfo_exists():
                bingkai.configure(bg=PALET["bar_aman"] if str(var.get()).strip() else PALET["bar_bahaya"])
        except tk.TclError:
            pass

    var.trace_add("write", perbarui_bingkai)
    perbarui_bingkai()
    return bingkai, widget_input


def _isi_grid_form(parent: ttk.Frame, fields: list[tuple[str, str, str | None, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Menyusun daftar field menjadi widget form di dalam parent (grid 2 kolom).

    Tiap item fields = (tipe, label, kunci, ekstra):
    - "section" : judul seksi (label tebal), kunci boleh None;
    - "check"   : Checkbutton (BooleanVar);
    - "combo"   : Combobox read-only dengan pilihan ekstra (list);
    - "bulan"   : Combobox 1..12 yang bisa diketik;
    - "tahun"   : Spinbox 1980..(tahun ini + 1);
    - "entry"   : Entry teks biasa (dianggap wajib bila label berakhiran "*").
    Mengembalikan (vars_form, kontrol): dictionary StringVar/BooleanVar dan
    dictionary widget, masing-masing berindeks kunci field.
    """
    vars_form: dict[str, Any] = {}
    kontrol: dict[str, Any] = {}
    tahun_maks = date.today().year + 1
    for idx, (tipe, label, kunci, ekstra) in enumerate(fields):
        if tipe == "section":
            ttk.Label(parent, text=label, style="LatarSeksi.TLabel").grid(row=idx, column=0, columnspan=2, sticky="w", pady=(2 if idx == 0 else 10, 3))
            continue
        assert kunci is not None
        if tipe == "check":
            var: Any = tk.BooleanVar(value=False)
            vars_form[kunci] = var
            cb = ttk.Checkbutton(parent, text=label, variable=var, style="Latar.TCheckbutton", cursor=KURSOR_TANGAN)
            cb.grid(row=idx, column=0, columnspan=2, sticky="w", pady=(4, 2))
            kontrol[kunci] = cb
            continue

        var = tk.StringVar(value=(ekstra[0] if tipe == "combo" and ekstra else ""))
        vars_form[kunci] = var
        wajib = label.rstrip().endswith("*")
        _buat_label_field(parent, label, PALET["latar"], "LatarForm.TLabel", "LatarWajib.TLabel", wajib=wajib).grid(row=idx, column=0, sticky="w", pady=4, padx=(0, 12))

        def buat_kontrol(induk: tk.Misc, _t: str = tipe, _v: Any = var, _e: Any = ekstra) -> tk.Widget:
            if _t == "combo":
                return ttk.Combobox(induk, textvariable=_v, values=_e, state="readonly", width=22, cursor=KURSOR_TANGAN)
            if _t == "bulan":
                return ttk.Combobox(induk, textvariable=_v, values=[str(i) for i in range(1, 13)], state="normal", width=22, cursor=KURSOR_TANGAN)
            if _t == "tahun":
                return ttk.Spinbox(induk, textvariable=_v, from_=1980, to=tahun_maks, width=23)
            return ttk.Entry(induk, textvariable=_v, width=25)

        if wajib:
            wadah_input, w = _bungkus_input_wajib(parent, var, buat_kontrol)
            wadah_input.grid(row=idx, column=1, sticky="ew", pady=4)
        else:
            w = buat_kontrol(parent)
            w.grid(row=idx, column=1, sticky="ew", pady=4)
        kontrol[kunci] = w
    parent.columnconfigure(1, weight=1)
    return vars_form, kontrol


def buat_form_hp(parent: ttk.Frame, widgets: dict[str, Any], faktor: dict[str, Any] | None = None) -> None:
    """Membangun form kategori HP dengan opsi dropdown dari faktor.json.

    Seksi: Usia & Spesifikasi Acuan, Baterai & Pengisian, Performa & Kondisi
    Fisik. Kolom wajib ditandai "*" (bulan/tahun mulai, jumlah ngecas/hari).
    Setelah form tersusun, status input ganti baterai diatur dan kontrol
    kelas/tahun rilis didaftarkan sebagai kontrol_tak_terdaftar.
    """
    fields: list[tuple[str, str, str | None, Any]] = [
        ("section", "Usia & Spesifikasi Acuan", None, None),
        ("bulan", "Bulan mulai dipakai (1-12) *", "bulan_mulai", None),
        ("tahun", "Tahun mulai dipakai *", "tahun_mulai", None),
        ("combo", "Kelas acuan (jika model tak terdaftar)", "kelas", ["(default kelas)"] + _opsi_faktor(faktor, "hp", "umur_performa_kelas")),
        ("entry", "Tahun rilis (jika model tak terdaftar)", "tahun_rilis", None),
        ("section", "Baterai & Pengisian", None, None),
        ("entry", "Jumlah ngecas per hari *", "jumlah_ngecas", None),
        ("entry", "Rata-rata tingkat baterai setelah ngecas (%) (kosong = tidak tahu)", "persen_ngecas", None),
        ("entry", "Kesehatan baterai / SoH % (kosong = tidak tahu)", "soh", None),
        ("combo", "Suhu saat ngecas", "suhu", _opsi_faktor(faktor, "hp", "panas")),
        ("combo", "Jenis charger", "charger", _opsi_faktor(faktor, "hp", "charger")),
        ("combo", "Ngecas sambil dipakai berat", "pakai_berat_saat_cas", _opsi_faktor(faktor, "hp", "kebiasaan")),
        ("combo", "Pakai fast charging rutin", "fast_charging", _opsi_faktor(faktor, "hp", "fast_charging")),
        ("combo", "Sering cas penuh semalaman", "cas_semalaman", _opsi_faktor(faktor, "hp", "cas_semalaman")),
        ("combo", "Intensitas screen time harian", "screen_time", _opsi_faktor(faktor, "hp", "screen_time")),
        ("check", "Pernah ganti baterai", "pernah_ganti_baterai", None),
        ("bulan", "Bulan ganti baterai (1-12)", "bulan_ganti_baterai", None),
        ("tahun", "Tahun ganti baterai", "tahun_ganti_baterai", None),
        ("section", "Performa & Kondisi Fisik", None, None),
        ("combo", "Gejala lambat, macet (hang), atau restart", "gejala_lag", _opsi_faktor(faktor, "hp", "gejala")),
        ("entry", "Sisa ruang storage internal % (kosong = tidak tahu)", "sisa_storage_persen", None),
        ("check", "Pernah jatuh keras", "pernah_jatuh", None),
        ("check", "Pernah terkena air", "pernah_kena_air", None),
    ]
    vars_form, kontrol = _isi_grid_form(parent, fields)
    _atur_toggle_ganti(vars_form, kontrol, widgets)
    widgets["kontrol_tak_terdaftar"] = [("kelas", kontrol["kelas"]), ("tahun_rilis", kontrol["tahun_rilis"])]


def buat_form_panci_listrik(parent: ttk.Frame, widgets: dict[str, Any], faktor: dict[str, Any] | None = None) -> None:
    """Membangun form kategori Panci Listrik dengan opsi dropdown faktor.json.

    Seksi: Usia, Spesifikasi & Intensitas Masak; Perawatan, Lapisan &
    Kelistrikan. Wajib: bulan/tahun mulai, frekuensi masak/hari, dan bulan
    sejak bersih kerak. Toggle ganti part memakai kunci pernah_ganti_part.
    """
    fields: list[tuple[str, str, str | None, Any]] = [
        ("section", "Usia, Spesifikasi & Intensitas Masak", None, None),
        ("bulan", "Bulan mulai dipakai (1-12) *", "bulan_mulai", None),
        ("tahun", "Tahun mulai dipakai *", "tahun_mulai", None),
        ("combo", "Kelas daya (jika model tak terdaftar)", "kelas", ["(default kelas)", "low-watt", "standar", "jumbo"]),
        ("entry", "Frekuensi memasak rata-rata (kali/hari) *", "frekuensi_masak_hari", None),
        ("section", "Perawatan, Lapisan & Kelistrikan", None, None),
        ("entry", "Bulan sejak bersihkan kerak (citrun) terakhir *", "bulan_bersih_kerak", None),
        ("combo", "Kebiasaan mode memasak", "mode_masak", _opsi_faktor(faktor, "panci_listrik", "mode_masak")),
        ("combo", "Kondisi lapisan dalam panci", "lapisan_panci", _opsi_faktor(faktor, "panci_listrik", "lapisan_panci")),
        ("combo", "Kebiasaan mencuci panci", "cara_cuci", _opsi_faktor(faktor, "panci_listrik", "cara_cuci")),
        ("combo", "Kondisi sambungan listrik", "listrik", _opsi_faktor(faktor, "panci_listrik", "listrik")),
        ("check", "Kabel power 3-lubang atau pin soket terasa panas / longgar", "kabel_panas", None),
        ("check", "Pernah dimasak sampai air habis / kering (overheat)", "pernah_kering", None),
        ("check", "Bagian soket/alas bawah pernah basah atau terendam saat cuci", "dasar_terendam", None),
        ("check", "Pernah ganti kabel power / thermostat?", "pernah_ganti_part", None),
        ("bulan", "Bulan ganti part (1-12)", "bulan_ganti_part", None),
        ("tahun", "Tahun ganti part", "tahun_ganti_part", None),
    ]
    vars_form, kontrol = _isi_grid_form(parent, fields)
    _atur_toggle_ganti(vars_form, kontrol, widgets, "pernah_ganti_part", "bulan_ganti_part", "tahun_ganti_part")
    widgets["kontrol_tak_terdaftar"] = [("kelas", kontrol["kelas"])]


def buat_form_laptop(parent: ttk.Frame, widgets: dict[str, Any], faktor: dict[str, Any] | None = None) -> None:
    """Membangun form kategori Laptop dengan opsi dropdown dari faktor.json.

    Seksi: Usia, Pemakaian & Model; Baterai & Pengisian; Pendinginan &
    Penyimpanan; Performa, Sistem & Fisik. Wajib: bulan/tahun mulai, jumlah
    ngecas/hari, dan bulan sejak bersihkan kipas/pasta termal.
    """
    fields: list[tuple[str, str, str | None, Any]] = [
        ("section", "Usia, Pemakaian & Model", None, None),
        ("bulan", "Bulan mulai dipakai (1-12) *", "bulan_mulai", None),
        ("tahun", "Tahun mulai dipakai *", "tahun_mulai", None),
        ("combo", "Jenis pemakaian utama", "jenis_pemakaian", _opsi_faktor(faktor, "laptop", "beban_performa")),
        ("combo", "Kelas acuan (jika model tak terdaftar)", "kelas", ["(default kelas)"] + _opsi_faktor(faktor, "laptop", "umur_performa_kelas")),
        ("entry", "Tahun rilis (jika model tak terdaftar)", "tahun_rilis", None),
        ("section", "Baterai & Pengisian", None, None),
        ("entry", "Kesehatan baterai / SoH % (kosong = tidak tahu)", "soh", None),
        ("entry", "Jumlah ngecas per hari *", "jumlah_ngecas", None),
        ("entry", "Rata-rata tingkat baterai setelah ngecas (%) (kosong = tidak tahu)", "persen_ngecas", None),
        ("combo", "Charger selalu tercolok", "selalu_tercolok", _opsi_faktor(faktor, "laptop", "tercolok")),
        ("combo", "Charge limiter (~80%) aktif", "charge_limiter", _opsi_faktor(faktor, "laptop", "charge_limiter")),
        ("check", "Pernah ganti baterai", "pernah_ganti_baterai", None),
        ("bulan", "Bulan ganti baterai (1-12)", "bulan_ganti_baterai", None),
        ("tahun", "Tahun ganti baterai", "tahun_ganti_baterai", None),
        ("section", "Pendinginan & Penyimpanan", None, None),
        ("combo", "Suhu pemakaian laptop", "suhu", _opsi_faktor(faktor, "laptop", "panas")),
        ("combo", "Kipas bising terus", "kipas_bising", _opsi_faktor(faktor, "laptop", "kipas")),
        ("entry", "Bulan sejak bersihkan kipas / pasta termal *", "bulan_bersih_termal", None),
        ("combo", "Jenis storage", "jenis_storage", ["(sesuai model)"] + _opsi_faktor(faktor, "laptop", "umur_storage")),
        ("entry", "Sisa ruang storage % (kosong = tidak tahu)", "sisa_storage_persen", None),
        ("section", "Performa, Sistem & Fisik", None, None),
        ("entry", "Kapasitas RAM GB (kosong = standar model)", "ram_gb", None),
        ("entry", "Rata-rata pemakaian RAM % (kosong = tidak tahu)", "ram_terpakai_persen", None),
        ("combo", "Gejala lambat, macet (hang), atau blue screen", "gejala_lag", _opsi_faktor(faktor, "laptop", "gejala")),
        ("combo", "OS masih dapat update", "os_update", ["ya", "tidak", "tidak tahu"]),
        ("check", "Pernah jatuh keras", "pernah_jatuh", None),
        ("check", "Pernah tumpah cairan", "pernah_tumpah", None),
        ("check", "Engsel atau layar bermasalah", "engsel_layar_masalah", None),
    ]
    vars_form, kontrol = _isi_grid_form(parent, fields)
    _atur_toggle_ganti(vars_form, kontrol, widgets)
    widgets["kontrol_tak_terdaftar"] = [("kelas", kontrol["kelas"]), ("tahun_rilis", kontrol["tahun_rilis"])]


# =============================================================================
# BAGIAN 3 — AREA GULIR (SCROLL) & GARIS PEMISAH
# Isi:
# - _cari_kanvas_scroll(widget) : menelusuri widget induk untuk menemukan
#   Canvas gulir terdekat (disimpan sebagai atribut _kanvas_scroll).
# - _gulir_kanvas(kanvas, event, horizontal) : menghitung langkah gulir dari
#   delta roda mouse (macOS/Linux/Windows) lalu memanggil yview/xview_scroll.
# - _buat_area_scroll(...) : membuat Canvas + Scrollbar (opsional horizontal),
#   frame isi di dalamnya, mengatur lebar isi mengikuti kanvas, menghitung
#   ulang scrollregion saat isi berubah, dan memasang handler gulir global
#   sekali per jendela (kecuali di atas Treeview/Text yang punya scrollbar).
# - _garis_pemisah(parent) : garis horizontal tipis warna pemisah.
# =============================================================================


def _cari_kanvas_scroll(widget: Any) -> tk.Canvas | None:
    """Menelusuri hierarki induk widget untuk menemukan Canvas gulir terdekat.

    Setiap area gulir menyimpan referensi kanvasnya di atribut _kanvas_scroll;
    fungsi ini naik dari widget yang disorot mouse sampai menemukannya (atau
    None bila widget tidak berada di dalam area gulir).
    """
    curr = widget
    while curr is not None:
        kanvas = getattr(curr, "_kanvas_scroll", None)
        if isinstance(kanvas, tk.Canvas):
            return kanvas
        curr = getattr(curr, "master", None)
    return None


def _gulir_kanvas(kanvas: tk.Canvas, ev: tk.Event, horizontal: bool = False) -> None:
    """Menggulir kanvas target sesuai arah roda mouse (vertikal/horizontal).

    Langkah gulir disesuaikan per OS: macOS memakai -event.delta, Linux
    memakai nomor tombol 4/5, Windows membagi delta dengan 120. Tidak
    melakukan apa-apa bila isi kanvas muat seluruhnya (yview 0..1).
    """
    if (kanvas.xview() if horizontal else kanvas.yview()) == (0.0, 1.0):
        return
    if sys.platform == "darwin":
        langkah = -ev.delta
    elif sys.platform.startswith("linux") and ev.num in (4, 5):
        langkah = -1 if ev.num == 4 else 1
    else:
        langkah = int(-ev.delta / 120) or (-1 if ev.delta > 0 else (1 if ev.delta < 0 else 0))
    if langkah != 0:
        (kanvas.xview_scroll if horizontal else kanvas.yview_scroll)(langkah, "units")


def _buat_area_scroll(parent: tk.Misc, bg_warna: str, padding: Any, style_frame: str = "TFrame", scroll_x: bool = False) -> tuple[tk.Canvas, ttk.Frame]:
    """Membuat area gulir berisi Canvas + Scrollbar + frame isi.

    Mengembalikan (kanvas, frame_isi). Frame isi diletakkan di dalam kanvas
    dan lebarnya mengikuti lebar kanvas (bila tidak scroll_x), scrollregion
    diperbarui otomatis saat ukuran isi berubah. Handler roda mouse global
    dipasang sekali per jendela dan meneruskan gulir ke kanvas induk widget
    yang disorot, kecuali Treeview/Text yang punya scrollbar sendiri.
    """
    wadah = ttk.Frame(parent, style=style_frame)
    wadah.pack(fill="both", expand=True)
    wadah.rowconfigure(0, weight=1)
    wadah.columnconfigure(0, weight=1)

    kanvas = tk.Canvas(wadah, bg=bg_warna, highlightthickness=0)
    scroll_y = ttk.Scrollbar(wadah, orient="vertical", command=kanvas.yview)
    isi = ttk.Frame(kanvas, style=style_frame, padding=padding)
    win_id = kanvas.create_window((0, 0), window=isi, anchor="nw")

    def segarkan_scroll(_e: tk.Event | None = None) -> None:
        if _e is None:
            kanvas.update_idletasks()
        bbox = kanvas.bbox("all")
        if bbox is not None:
            kanvas.configure(scrollregion=bbox)

    def atur_lebar_isi(ev: tk.Event) -> None:
        if not scroll_x:
            kanvas.itemconfigure(win_id, width=ev.width)
        segarkan_scroll()

    isi.bind("<Configure>", segarkan_scroll, add="+")
    kanvas.bind("<Configure>", atur_lebar_isi, add="+")
    for obj, attr, val in ((wadah, "_kanvas_scroll", kanvas), (kanvas, "_kanvas_scroll", kanvas), (kanvas, "_segarkan_scroll", segarkan_scroll)):
        setattr(obj, attr, val)

    root_top = kanvas.winfo_toplevel()
    if not getattr(root_top, "_gulir_global_terpasang", False):
        def gulir_global(ev: tk.Event, horizontal: bool = False) -> None:
            curr: Any = ev.widget
            while curr is not None:
                if isinstance(curr, (ttk.Treeview, tk.Text)) and str(curr.cget("yscrollcommand") or "").strip():
                    return
                curr = getattr(curr, "master", None)
            target = _cari_kanvas_scroll(ev.widget)
            if target is not None:
                _gulir_kanvas(target, ev, horizontal=horizontal)

        root_top.bind_all("<MouseWheel>", lambda e: gulir_global(e, False), add="+")
        root_top.bind_all("<Shift-MouseWheel>", lambda e: gulir_global(e, True), add="+")
        if sys.platform.startswith("linux"):
            root_top.bind_all("<Button-4>", lambda e: gulir_global(e, False), add="+")
            root_top.bind_all("<Button-5>", lambda e: gulir_global(e, False), add="+")
        setattr(root_top, "_gulir_global_terpasang", True)

    kanvas.configure(yscrollcommand=scroll_y.set)
    kanvas.grid(row=0, column=0, sticky="nsew")
    scroll_y.grid(row=0, column=1, sticky="ns")
    if scroll_x:
        sb_x = ttk.Scrollbar(wadah, orient="horizontal", command=kanvas.xview)
        kanvas.configure(xscrollcommand=sb_x.set)
        sb_x.grid(row=1, column=0, sticky="ew")
    return kanvas, isi


def _garis_pemisah(parent: tk.Misc) -> tk.Frame:
    """Membuat garis pemisah horizontal tipis (1px) berwarna pemisah."""
    return tk.Frame(parent, bg=PALET["pemisah"], height=1)


# =============================================================================
# BAGIAN 4 — MIXIN KOMPONEN VISUAL (GUIKomponenMixin)
# Membangun seluruh tampilan statis aplikasi. Daftar metode:
# - _buat_treeview(...) : Treeview standar (heading + lebar kolom).
# - _buat_tab_estimasi() : panel kiri tab Estimasi (dropdown kategori/merek/
#   model, tombol Contoh cepat & Deteksi Laptop Ini, label info model & tip
#   SoH, legenda WAJIB, area form yang bisa digulir, tombol Hitung/Reset);
#   diakhiri memanggil _buat_panel_hasil().
# - _buat_panel_hasil() : panel kanan tab Estimasi. Membuat seluruh widget
#   hasil dalam keadaan kosong: label ringkasan, badge status, peringatan,
#   info listrik, kanvas grafik komponen, tree komponen, jadwal perawatan,
#   catatan khusus, saran, disclaimer, tree rekomendasi part, dan tree potensi.
# - _buat_tab_tambah_model() : tab Tambah Model (pilih kategori, isi merek &
#   nama model, tombol Muat Spec Model Lama, frame spesifikasi dinamis, tombol
#   Simpan Model ke Daftar & Hapus Model Ini).
# - _bangun_field_tambah_model() : menyusun ulang kolom spesifikasi sesuai
#   kategori yang dipilih (skema per kategori, kolom "opsional" tidak wajib).
# - _muat_opsi_kategori() : isi dropdown kategori dari data_model lalu pilih
#   yang pertama dan panggil _saat_kategori_berubah().
# - _saat_kategori_berubah() : perbarui daftar merek, bangun form kategori,
#   lalu panggil _saat_merek_berubah().
# - _saat_merek_berubah(pertahankan_model) : perbarui daftar model & info.
# - _saat_ketik_model(event) : saring dropdown model sesuai substring yang
#   diketik (tanpa mengganggu tombol panah/Enter/Tab/Escape).
# - _bangun_form_kategori(kat) : hancurkan form lama, buat form baru, atur
#   tombol Deteksi Laptop (aktif hanya untuk laptop), pasang tip SoH, reset
#   posisi gulir & panel hasil.
# - _perbarui_info_model() : kunci/buka kolom kelas & tahun rilis sesuai status
#   model, lalu tampilkan ringkasan spesifikasi acuan model.
# - _segarkan_dropdown_tanpa_reset() : refresh daftar dropdown setelah model
#   ditambah/dihapus tanpa mereset form yang sedang diisi.
# =============================================================================


class GUIKomponenMixin:
    """Mixin pembangun komponen visual: tab Estimasi, panel hasil, dan tab Tambah Model."""

    def _buat_treeview(
        self, parent: tk.Misc, kolom: tuple[tuple[str, str, int, str], ...],
        height: int, pady: tuple[int, int] = (0, 6),
    ) -> ttk.Treeview:
        """Membuat Treeview standar lengkap dengan heading dan lebar kolom.

        kolom = tuple (id, teks_heading, lebar_px, anchor). Mode "headings"
        (tanpa kolom pohon), tinggi baris = height, langsung di-pack dengan
        jarak vertikal pady.
        """
        tree = ttk.Treeview(parent, columns=tuple(k[0] for k in kolom), show="headings", height=height)
        for cid, teks, lebar, anchor in kolom:
            tree.heading(cid, text=teks)
            tree.column(cid, width=lebar, anchor=anchor)  # type: ignore[arg-type]
        tree.pack(fill="x", pady=pady)
        return tree

    def _buat_tab_estimasi(self) -> None:
        """Membangun tab Estimasi: panel input di kiri dan panel hasil di kanan.

        Layout grid 2 kolom sama lebar. Panel kiri (dari atas ke bawah):
        - judul "Perangkat & Pemakaian";
        - dropdown kategori (read-only), merek & model (bisa diketik);
        - baris "Contoh cepat: HP | Panci | Laptop" + tombol "Deteksi Laptop Ini"
          (state disabled, baru aktif saat kategori laptop);
        - label info model (spesifikasi acuan) & label tip cara cek SoH;
        - legenda WAJIB (merah = kosong, hijau = terisi);
        - area form yang bisa digulir (diisi belakangan oleh
          _bangun_form_kategori());
        - tombol "Hitung Estimasi" (gaya Aksen) & "Reset" di bagian bawah.
        Terakhir memanggil _buat_panel_hasil() untuk membuat panel kanan.
        """
        self.tab_estimasi.columnconfigure(0, weight=1, uniform="panel")
        self.tab_estimasi.columnconfigure(1, weight=1, uniform="panel")
        self.tab_estimasi.rowconfigure(0, weight=1)

        panel_kiri = ttk.Frame(self.tab_estimasi, padding=(4, 2, 12, 4))
        panel_kiri.grid(row=0, column=0, sticky="nsew")
        ttk.Label(panel_kiri, text="Perangkat & Pemakaian", style="LatarJudul.TLabel").pack(anchor="w", pady=(0, 8))

        pilih_frame = ttk.Frame(panel_kiri)
        pilih_frame.pack(fill="x", pady=(0, 8))
        self.var_kategori, self.var_merek, self.var_model = tk.StringVar(), tk.StringVar(), tk.StringVar()

        ttk.Label(pilih_frame, text="Kategori barang", style="LatarForm.TLabel").grid(row=0, column=0, sticky="w", pady=3, padx=(0, 12))
        self.cb_kategori = ttk.Combobox(pilih_frame, textvariable=self.var_kategori, state="readonly", width=24, cursor=KURSOR_TANGAN)
        self.cb_kategori.grid(row=0, column=1, sticky="ew", pady=3)
        self.cb_kategori.bind("<<ComboboxSelected>>", lambda _e: self._saat_kategori_berubah())

        ttk.Label(pilih_frame, text="Merek (pilih atau ketik)", style="LatarForm.TLabel").grid(row=1, column=0, sticky="w", pady=3, padx=(0, 12))
        self.cb_merek = ttk.Combobox(pilih_frame, textvariable=self.var_merek, state="normal", width=24)
        self.cb_merek.grid(row=1, column=1, sticky="ew", pady=3)
        self.cb_merek.bind("<<ComboboxSelected>>", lambda _e: self._saat_merek_berubah())
        self.cb_merek.bind("<FocusOut>", lambda _e: self._saat_merek_berubah(pertahankan_model=True))
        self.cb_merek.bind("<KeyRelease>", lambda _e: self._perbarui_info_model())

        ttk.Label(pilih_frame, text="Model (pilih atau ketik)", style="LatarForm.TLabel").grid(row=2, column=0, sticky="w", pady=3, padx=(0, 12))
        self.cb_model = ttk.Combobox(pilih_frame, textvariable=self.var_model, state="normal", width=24)
        self.cb_model.grid(row=2, column=1, sticky="ew", pady=3)
        self.cb_model.bind("<<ComboboxSelected>>", lambda _e: self._perbarui_info_model())
        self.cb_model.bind("<KeyRelease>", self._saat_ketik_model)
        pilih_frame.columnconfigure(1, weight=1)

        alat_bar = ttk.Frame(panel_kiri)
        alat_bar.pack(fill="x", pady=(0, 4))
        ttk.Label(alat_bar, text="Contoh cepat:", style="LatarInfo.TLabel").pack(side="left", padx=(0, 6))
        for kat_demo, teks_demo in (("hp", "HP"), ("panci_listrik", "Panci"), ("laptop", "Laptop")):
            ttk.Button(alat_bar, text=teks_demo, style="Sekunder.TButton", cursor=KURSOR_TANGAN, width=6, command=lambda k=kat_demo: self._muat_contoh_demo(k)).pack(side="left", padx=(0, 4))
        self.btn_deteksi_laptop = ttk.Button(alat_bar, text="Deteksi Laptop Ini", style="Sekunder.TButton", cursor=KURSOR_TANGAN, command=self._deteksi_laptop_ini, state="disabled")
        self.btn_deteksi_laptop.pack(side="right")

        self.lbl_info_model = ttk.Label(panel_kiri, text="", style="LatarInfo.TLabel", wraplength=420)
        self.lbl_info_model.pack(fill="x", pady=(2, 2))
        self.lbl_tip_soh = ttk.Label(panel_kiri, text="", style="LatarInfo.TLabel", wraplength=420)
        self.lbl_tip_soh.pack(fill="x", pady=(0, 8))
        _garis_pemisah(panel_kiri).pack(fill="x", pady=(0, 6))

        legenda_bar = tk.Frame(panel_kiri, bg=PALET["latar"])
        legenda_bar.pack(fill="x", pady=(0, 6))
        tk.Label(legenda_bar, text="WAJIB", bg=PALET["bahaya_bg"], fg=PALET["bahaya_fg"], font=(FONT_UTAMA, 7, "bold"), padx=5, pady=1).pack(side="left", padx=(0, 6))
        ttk.Label(legenda_bar, text="Kolom wajib diisi (bingkai merah = kosong, hijau = terisi); lainnya opsional.", style="LatarInfo.TLabel").pack(side="left")

        # Tombol aksi dipasang lebih dulu di bawah agar tidak terpotong; area form mengisi sisa ruang.
        tombol_bar = ttk.Frame(panel_kiri)
        tombol_bar.pack(side="bottom", fill="x")
        _garis_pemisah(panel_kiri).pack(side="bottom", fill="x", pady=(8, 10))
        baris_btn_1 = ttk.Frame(tombol_bar)
        baris_btn_1.pack(fill="x")
        self.btn_hitung = ttk.Button(baris_btn_1, text="Hitung Estimasi", style="Aksen.TButton", cursor=KURSOR_TANGAN, command=self._hitung_estimasi)
        self.btn_hitung.pack(side="left", padx=(0, 6))
        ttk.Button(baris_btn_1, text="Reset", style="Sekunder.TButton", cursor=KURSOR_TANGAN, command=self._reset_form).pack(side="left", padx=(0, 6))

        self.kanvas_form, self.frame_form = _buat_area_scroll(panel_kiri, PALET["latar"], (0, 2, 8, 8))

        def atur_lebar_kiri(event: tk.Event) -> None:
            lebar = max(250, event.width - 24)
            self.lbl_info_model.configure(wraplength=lebar)
            self.lbl_tip_soh.configure(wraplength=lebar)

        panel_kiri.bind("<Configure>", atur_lebar_kiri)
        self._buat_panel_hasil()

    def _buat_panel_hasil(self) -> None:
        """Membangun panel kanan untuk menampilkan hasil estimasi.

        Seluruh widget dibuat sekali dalam keadaan kosong/awal; nilainya baru
        diisi oleh _tampilkan_hasil() setiap kali Hitung Estimasi ditekan.
        Urutan widget dari atas ke bawah:
        - label ringkasan sisa umur & teks meta (format tahun/bulan);
        - badge status berwarna + label peringatan data + label info listrik
          (dua terakhir baru di-pack saat datanya ada);
        - judul "Komponen Penentu", kanvas grafik batang komponen, dan tree
          komponen (Komponen | Sisa (Bulan) | Peran);
        - jadwal perawatan & komponen cepat aus + catatan khusus;
        - daftar saran perawatan & disclaimer model;
        - tabel rekomendasi part (Part | Kisaran Harga Pasar (Rp) | Status)
          dan keterangan singkatnya;
        - tabel potensi pemanfaatan ulang (Judul | Skenario) + keterangan.
        Label teks panjang diberi wraplength otomatis saat panel di-resize.
        """
        wadah_kanan = tk.Frame(self.tab_estimasi, bg=PALET["permukaan"], highlightbackground=PALET["pemisah"], highlightthickness=1)
        wadah_kanan.grid(row=0, column=1, sticky="nsew")
        tk.Frame(wadah_kanan, bg=PALET["aksen"], height=3).pack(fill="x")
        self.kanvas_hasil, panel_kanan = _buat_area_scroll(wadah_kanan, PALET["permukaan"], 18, "Lembar.TFrame")

        hdr_hasil = ttk.Frame(panel_kanan, style="Lembar.TFrame")
        hdr_hasil.pack(fill="x")
        ttk.Label(hdr_hasil, text="Ringkasan Sisa Umur", style="SheetJudul.TLabel").pack(side="left")

        self.lbl_status_kosong = ttk.Label(panel_kanan, text="Belum ada hasil yang dihitung. Isi data perangkat di sebelah kiri lalu tekan Hitung Estimasi (Ctrl+Enter / F5).", style="SheetInfo.TLabel", wraplength=440)
        self.lbl_status_kosong.pack(anchor="w", pady=(10, 6))
        self.lbl_hasil_utama = tk.Label(panel_kanan, text="", bg=PALET["permukaan"], fg=PALET["aksen"], font=(FONT_UTAMA, 17, "bold"), anchor="w", justify="left", wraplength=440)
        self.lbl_hasil_utama.pack(fill="x", pady=(4, 2))
        self.lbl_hasil_meta = ttk.Label(panel_kanan, text="", style="SheetInfo.TLabel", wraplength=440)
        self.lbl_hasil_meta.pack(fill="x", pady=(0, 8))
        self.lbl_badge_status = tk.Label(panel_kanan, text="", bg=PALET["permukaan"], fg=PALET["teks"], font=(FONT_UTAMA, 9, "bold"), padx=10, pady=4, anchor="w")
        self.lbl_badge_status.pack(anchor="w", pady=(0, 8))

        self.lbl_peringatan_data = tk.Label(panel_kanan, text="", bg=PALET["waspada_bg"], fg=PALET["waspada_fg"], font=(FONT_UTAMA, 9, "bold"), padx=10, pady=6, anchor="w", justify="left", wraplength=440)
        self.lbl_info_listrik = ttk.Label(panel_kanan, text="", style="SheetForm.TLabel", wraplength=440, justify="left")

        self.lbl_judul_komponen = ttk.Label(panel_kanan, text="Komponen Penentu", style="SheetJudul.TLabel")
        self.lbl_judul_komponen.pack(anchor="w", pady=(2, 4))
        self.kanvas_grafik = tk.Canvas(panel_kanan, bg=PALET["permukaan"], height=0, highlightthickness=0)
        self.kanvas_grafik.pack(fill="x", pady=(0, 6))
        self.kanvas_grafik.bind("<Configure>", lambda _e: self._gambar_grafik_komponen())

        self.tree_komponen = self._buat_treeview(panel_kanan, (("komponen", "Komponen", 120, "w"), ("sisa", "Sisa (Bulan)", 95, "center"), ("ket", "Peran", 225, "w")), 5, (0, 8))
        for tag, warna_key in (("aman", "aman_fg"), ("waspada", "waspada_fg"), ("bahaya", "bahaya_fg"), ("nonaktif", "teks_sekunder")):
            self.tree_komponen.tag_configure(tag, foreground=PALET[warna_key])

        self.lbl_komponen_aus_judul = ttk.Label(panel_kanan, text="Jadwal Perawatan & Komponen Cepat Aus", style="SheetJudul.TLabel")
        self.lbl_komponen_aus = ttk.Label(panel_kanan, text="", style="SheetForm.TLabel", wraplength=440, justify="left")
        self.lbl_catatan_khusus = ttk.Label(panel_kanan, text="", style="SheetInfo.TLabel", wraplength=440, justify="left")
        self.lbl_catatan_khusus.pack(fill="x", pady=(0, 8))

        _garis_pemisah(panel_kanan).pack(fill="x", pady=(2, 10))
        ttk.Label(panel_kanan, text="Saran Perawatan", style="SheetJudul.TLabel").pack(anchor="w", pady=(0, 4))
        self.lbl_saran = ttk.Label(panel_kanan, text="Saran perawatan akan muncul setelah estimasi dihitung.", style="SheetInfo.TLabel", wraplength=440, justify="left")
        self.lbl_saran.pack(fill="x", anchor="w")
        self.lbl_disclaimer = ttk.Label(panel_kanan, text="", style="SheetInfo.TLabel", wraplength=440, justify="left")
        self.lbl_disclaimer.pack(fill="x", anchor="w", pady=(10, 0))

        _garis_pemisah(panel_kanan).pack(fill="x", pady=(10, 8))
        ttk.Label(panel_kanan, text="Rekomendasi Part & Kisaran Harga Referensi", style="SheetJudul.TLabel").pack(anchor="w", pady=(0, 4))
        self.lbl_info_part = ttk.Label(panel_kanan, text="Rekomendasi part dan kisaran harga pasar berdasarkan komponen pembatas utama.", style="SheetInfo.TLabel", wraplength=440, justify="left")
        self.lbl_info_part.pack(fill="x", anchor="w", pady=(0, 6))

        self.tree_part = self._buat_treeview(panel_kanan, (("part", "Part", 215, "w"), ("harga", "Kisaran Harga Pasar (Rp)", 155, "w"), ("prioritas", "Status", 75, "center")), 4, (0, 8))

        _garis_pemisah(panel_kanan).pack(fill="x", pady=(4, 8))
        ttk.Label(panel_kanan, text="Potensi Jika Barang Rusak / Tidak Terpakai", style="SheetJudul.TLabel").pack(anchor="w", pady=(0, 4))
        self.lbl_potensi_rusak = ttk.Label(panel_kanan, text="Opsi pemanfaatan ulang (second-life, kanibal part, & daur ulang e-waste) muncul setelah estimasi dihitung.", style="SheetInfo.TLabel", wraplength=440, justify="left")
        self.lbl_potensi_rusak.pack(fill="x", anchor="w", pady=(0, 6))

        self.tree_potensi = self._buat_treeview(panel_kanan, (("judul", "Judul", 175, "w"), ("skenario", "Skenario", 270, "w")), 3, (0, 4))

        def atur_lebar_teks(event: tk.Event) -> None:
            lebar = max(260, event.width - 40)
            for lbl in (
                self.lbl_status_kosong, self.lbl_hasil_utama, self.lbl_hasil_meta, self.lbl_peringatan_data,
                self.lbl_info_listrik, self.lbl_komponen_aus, self.lbl_catatan_khusus, self.lbl_saran,
                self.lbl_disclaimer, self.lbl_info_part, self.lbl_potensi_rusak,
            ):
                lbl.configure(wraplength=lebar)

        panel_kanan.bind("<Configure>", atur_lebar_teks, add="+")

    def _buat_tab_tambah_model(self) -> None:
        """Membangun tab Tambah Model: isian identitas, spesifikasi, dan aksi.

        Isi tab (di dalam area gulir):
        - dropdown kategori (hp/panci_listrik/laptop);
        - input wajib Merek & Nama Model (berlencana WAJIB + bingkai validasi);
        - tombol "Muat Spec Model Lama" di samping input model;
        - frame spesifikasi dinamis (diisi ulang oleh _bangun_field_tambah_model()
          setiap kategori berubah);
        - tombol "Simpan Model ke Daftar" (gaya Aksen) dan "Hapus Model Ini".
        """
        wadah = tk.Frame(self.tab_tambah, bg=PALET["permukaan"], highlightbackground=PALET["pemisah"], highlightthickness=1)
        wadah.pack(fill="both", expand=True)
        _, lembar = _buat_area_scroll(wadah, PALET["permukaan"], (20, 16), "Lembar.TFrame")
        ttk.Label(lembar, text="Tambah atau Perbarui Model ke data_model.json", style="SheetJudul.TLabel").pack(anchor="w", pady=(0, 10))

        atas = ttk.Frame(lembar, style="Lembar.TFrame")
        atas.pack(fill="x", pady=(0, 10))
        self.var_tambah_kat = tk.StringVar(value="hp")
        self.var_tambah_merek, self.var_tambah_model = tk.StringVar(), tk.StringVar()

        ttk.Label(atas, text="Kategori", style="SheetForm.TLabel").grid(row=0, column=0, sticky="w", pady=4, padx=(0, 14))
        cb_kat = ttk.Combobox(atas, textvariable=self.var_tambah_kat, values=list(KATEGORI_DIDUKUNG), state="readonly", width=24, cursor=KURSOR_TANGAN)
        cb_kat.grid(row=0, column=1, sticky="w", pady=4)
        cb_kat.bind("<<ComboboxSelected>>", lambda _e: self._bangun_field_tambah_model())

        for baris, teks_lbl, var_ent in ((1, "Merek", self.var_tambah_merek), (2, "Nama Model", self.var_tambah_model)):
            _buat_label_field(atas, teks_lbl, PALET["permukaan"], "SheetForm.TLabel", "SheetWajib.TLabel", wajib=True).grid(row=baris, column=0, sticky="w", pady=4, padx=(0, 14))
            _bungkus_input_wajib(atas, var_ent, lambda p, _v=var_ent: ttk.Entry(p, textvariable=_v, width=27))[0].grid(row=baris, column=1, sticky="w", pady=4)
        ttk.Button(atas, text="Muat Spec Model Lama", style="Sekunder.TButton", cursor=KURSOR_TANGAN, command=self._muat_spec_model_lama).grid(row=2, column=2, sticky="w", padx=(10, 0), pady=4)

        _garis_pemisah(lembar).pack(fill="x", pady=(4, 10))
        self.frame_spec_tambah = ttk.Frame(lembar, style="Lembar.TFrame")
        self.frame_spec_tambah.pack(fill="x", pady=(0, 12))
        self.vars_spec_tambah: dict[str, tuple[str, str, tk.StringVar]] = {}
        self._bangun_field_tambah_model()

        aksi_model = ttk.Frame(lembar, style="Lembar.TFrame")
        aksi_model.pack(anchor="w")
        ttk.Button(aksi_model, text="Simpan Model ke Daftar", style="Aksen.TButton", cursor=KURSOR_TANGAN, command=self._simpan_model_baru).pack(side="left", padx=(0, 8))
        ttk.Button(aksi_model, text="Hapus Model Ini", style="Sekunder.TButton", cursor=KURSOR_TANGAN, command=self._hapus_model_lama).pack(side="left")

    def _bangun_field_tambah_model(self) -> None:
        """Menyusun ulang kolom spesifikasi sesuai kategori yang dipilih.

        Langkah: hapus semua widget lama di frame_spec_tambah, siapkan dict
        vars_spec_tambah kosong, pilih skema sesuai kategori:
        - hp : kelas, kapasitas_mah (opsional), tahun_rilis, bulan_rilis
          (opsional), masa_update_tahun, siklus_ke_70;
        - panci_listrik : kelas, daya_watt, kapasitas_liter (opsional),
          lapisan_pabrik (opsional), umur_tahun_standar, interval_rawat_bulan;
        - laptop : kelas, tahun_rilis, bulan_rilis (opsional), kapasitas_wh
          (opsional), ram_gb_standar, tipe_storage_standar, siklus_ke_70,
          masa_update_os_tahun.
        Tiap kolom menjadi Entry atau Combobox (combo) dengan nilai default.
        Kolom yang labelnya memuat kata "opsional" tidak dibungkus bingkai
        WAJIB. Semua nilai disimpan sebagai (tipe, label, StringVar) di
        vars_spec_tambah untuk dibaca saat simpan/muat.
        """
        for w in self.frame_spec_tambah.winfo_children():
            w.destroy()
        self.vars_spec_tambah = {}
        # Skema kolom spesifikasi per kategori; kolom berlabel "opsional" tidak wajib diisi.
        skema: list[tuple[str, str, str, Any]] = {
            "hp": [
                ("combo", "Kelas", "kelas", _opsi_faktor(self.faktor, "hp", "umur_performa_kelas")),
                ("entry", "Kapasitas baterai mAh (info, opsional)", "kapasitas_mah", ""),
                ("entry", "Tahun rilis", "tahun_rilis", "2024"),
                ("entry", "Bulan rilis (1-12, opsional)", "bulan_rilis", ""),
                ("entry", "Masa update (tahun)", "masa_update_tahun", "2"),
                ("entry", "Siklus ke 70% SoH", "siklus_ke_70", "600"),
            ],
            "panci_listrik": [
                ("combo", "Kelas daya", "kelas", ["low-watt", "standar", "jumbo"]),
                ("entry", "Daya listrik Watt (boleh titik ribuan)", "daya_watt", "400"),
                ("entry", "Kapasitas liter (opsional, mis. 1.5)", "kapasitas_liter", ""),
                ("entry", "Lapisan panci (opsional, mis. Keramik Anti-Lengket)", "lapisan_pabrik", ""),
                ("entry", "Umur standar pemakaian (tahun)", "umur_tahun_standar", "3"),
                ("entry", "Interval bersihkan kerak (bulan)", "interval_rawat_bulan", "1"),
            ],
            "laptop": [
                ("combo", "Kelas", "kelas", _opsi_faktor(self.faktor, "laptop", "umur_performa_kelas")),
                ("entry", "Tahun rilis", "tahun_rilis", "2023"),
                ("entry", "Bulan rilis (1-12, opsional)", "bulan_rilis", ""),
                ("entry", "Kapasitas baterai Wh (info, opsional)", "kapasitas_wh", ""),
                ("entry", "RAM standar (GB)", "ram_gb_standar", "8"),
                ("combo", "Tipe storage standar", "tipe_storage_standar", _opsi_faktor(self.faktor, "laptop", "umur_storage")),
                ("entry", "Siklus ke 70% SoH", "siklus_ke_70", "500"),
                ("entry", "Masa update OS (tahun)", "masa_update_os_tahun", "8"),
            ],
        }[self.var_tambah_kat.get()]

        for idx, (tipe, label, kunci, default) in enumerate(skema):
            var = tk.StringVar(value=default[0] if tipe == "combo" else default)
            self.vars_spec_tambah[kunci] = (tipe, label, var)
            wajib = "opsional" not in label.casefold()
            _buat_label_field(self.frame_spec_tambah, label, PALET["permukaan"], "SheetForm.TLabel", "SheetWajib.TLabel", wajib=wajib).grid(row=idx, column=0, sticky="w", pady=4, padx=(0, 14))

            def buat_spec(induk: tk.Misc, _t: str = tipe, _v: tk.StringVar = var, _d: Any = default) -> tk.Widget:
                return ttk.Combobox(induk, textvariable=_v, values=_d, state="readonly", width=24, cursor=KURSOR_TANGAN) if _t == "combo" else ttk.Entry(induk, textvariable=_v, width=27)

            target_w = _bungkus_input_wajib(self.frame_spec_tambah, var, buat_spec)[0] if wajib else buat_spec(self.frame_spec_tambah)
            target_w.grid(row=idx, column=1, sticky="w", pady=4)

    def _muat_opsi_kategori(self) -> None:
        """Mengisi dropdown kategori dari data_model.json lalu memilih yang pertama.

        Hanya kategori yang ada di KATEGORI_DIDUKUNG yang ditampilkan; bila
        tidak ada yang cocok, dipakai daftar KATEGORI_DIDUKUNG. Setelah itu
        memanggil _saat_kategori_berubah() untuk mengisi merek/form.
        """
        kategori_list = [k for k in self.pengelola.daftar_kategori(self.data_model) if k in KATEGORI_DIDUKUNG] or list(KATEGORI_DIDUKUNG)
        self.cb_kategori["values"] = kategori_list
        if kategori_list and not self.var_kategori.get():
            self.var_kategori.set(kategori_list[0])
        self._saat_kategori_berubah()

    def _saat_kategori_berubah(self) -> None:
        """Menangani pergantian kategori (hp/panci_listrik/laptop).

        Langkah: ambil daftar merek kategori -> isi dropdown merek -> pilih
        merek pertama -> bangun ulang form kategori -> perbarui daftar model
        dan info spesifikasi lewat _saat_merek_berubah().
        """
        kat = self.var_kategori.get()
        merek_list = self.pengelola.daftar_merek(self.data_model, kat)
        self.cb_merek["values"] = merek_list
        self.var_merek.set(merek_list[0] if merek_list else "")
        self._bangun_form_kategori(kat)
        self._saat_merek_berubah()

    def _saat_merek_berubah(self, pertahankan_model: bool = False) -> None:
        """Menangani pergantian merek: perbarui daftar model dan info spesifikasi.

        Daftar model merek disimpan di _semua_model_merek (untuk penyaringan
        saat mengetik). Bila pertahankan_model=False, model pertama langsung
        dipilih; bila True (dipakai saat merek diketik ulang atau mengisi
        contoh cepat), model yang sedang terpilih dipertahankan.
        """
        daftar = list(self.pengelola.daftar_model(self.data_model, self.var_kategori.get(), self.var_merek.get().strip()))
        self._semua_model_merek = daftar
        self.cb_model["values"] = daftar
        if not pertahankan_model:
            self.var_model.set(daftar[0] if daftar else "")
        self._perbarui_info_model()

    def _saat_ketik_model(self, event: tk.Event | None = None) -> None:
        """Menyaring dropdown model sesuai substring yang diketik.

        Tombol navigasi (Up, Down, Left, Right, Return, Tab, Escape) diabaikan
        agar tidak mengganggu pergerakan kursor di Combobox. Bila teks yang
        diketik kosong atau sama persis dengan salah satu model, semua model
        ditampilkan; selain itu hanya model yang memuat substring tersebut.
        Akhirnya info spesifikasi model diperbarui.
        """
        if event is not None and event.keysym in ("Up", "Down", "Left", "Right", "Return", "Tab", "Escape"):
            return
        ketik = self.var_model.get().strip().casefold()
        semua = self._semua_model_merek
        self.cb_model["values"] = semua if (not ketik or any(m.casefold() == ketik for m in semua)) else [m for m in semua if ketik in m.casefold()]
        self._perbarui_info_model()

    def _bangun_form_kategori(self, kat: str) -> None:
        """Menghancurkan form lama lalu membangun form sesuai kategori aktif.

        Langkah: kosongkan frame_form & form_aktif_data -> pilih pembuat form
        sesuai kategori (buat_form_hp / buat_form_panci_listrik /
        buat_form_laptop) -> aktifkan tombol Deteksi Laptop hanya untuk
        kategori laptop -> pasang teks petunjuk SoH -> gulir form ke atas ->
        kosongkan panel hasil karena input sudah berganti.
        """
        for w in self.frame_form.winfo_children():
            w.destroy()
        self.form_aktif_data = {}
        pembuat = {"hp": buat_form_hp, "panci_listrik": buat_form_panci_listrik, "laptop": buat_form_laptop}.get(kat)
        if pembuat:
            pembuat(self.frame_form, self.form_aktif_data, self.faktor)
        if hasattr(self, "btn_deteksi_laptop"):
            self.btn_deteksi_laptop.configure(state="normal" if kat == "laptop" else "disabled")
        self.lbl_tip_soh.configure(text=PETUNJUK_SOH.get(kat, ""))
        self.kanvas_form.yview_moveto(0)
        self._reset_panel_hasil()

    def _perbarui_info_model(self) -> None:
        """Menampilkan info spesifikasi acuan model yang sedang dipilih.

        Langkah:
        1. Cari spesifikasi model di data_model. Bila ditemukan, kolom
           kelas/tahun rilis (kontrol_tak_terdaftar) dikunci & dikosongkan;
           bila tidak ditemukan, kolom kelas diaktifkan (readonly) dan tahun
           rilis bisa diisi manual.
        2. Bila model belum terdaftar, tampilkan pesan bahwa hasil berkeyakinan
           Rendah dan pengguna boleh mengisi acuan.
        3. Bila terdaftar, susun ringkasan spesifikasi sesuai kategori:
           - hp : kelas, kapasitas baterai (info), tahun rilis, masa update,
             dan tanggal perkiraan akhir dukungan (bulan/tahun);
           - panci_listrik : kelas, kapasitas liter, daya watt, lapisan pabrik,
             umur standar, interval bersihkan kerak;
           - laptop : kelas, kapasitas baterai Wh (info), RAM standar, tipe
             storage, dan tahun rilis.
        """
        kat = self.var_kategori.get()
        spec = self.pengelola.ambil_spesifikasi(self.data_model, kat, self.var_merek.get().strip(), self.var_model.get().strip())
        for kunci_ctrl, ctrl in self.form_aktif_data.get("kontrol_tak_terdaftar", []):
            if spec is not None:
                ctrl.configure(state="disabled")
                self.form_aktif_data["vars"][kunci_ctrl].set("(default kelas)" if kunci_ctrl == "kelas" else "")
            else:
                ctrl.configure(state="readonly" if kunci_ctrl == "kelas" else "normal")

        if spec is None:
            self.lbl_info_model.configure(text="Model belum terdaftar di data_model.json. Anda bisa mengisi acuan perangkat (atau kosongkan untuk default) dengan keyakinan Rendah.")
            return
        # Teks ringkasan spesifikasi disesuaikan dengan kategori barang.
        if kat == "hp":
            try:
                akhir = hitung_akhir_dukungan(spec.get("tahun_rilis", 2024), spec.get("masa_update_tahun", 2), spec.get("bulan_rilis"))
                teks_akhir = f"{akhir.month:02d}/{akhir.year}"
            except (TypeError, ValueError):
                teks_akhir = "tidak diketahui"
            info_mah = f", baterai {spec.get('kapasitas_mah')} mAh (info)" if spec.get("kapasitas_mah") else ""
            teks = f"Spesifikasi acuan: kelas {spec.get('kelas')}{info_mah}, rilis {spec.get('tahun_rilis')}, update {spec.get('masa_update_tahun')} tahun (berakhir sekitar {teks_akhir})."
        elif kat == "panci_listrik":
            info_lit = f", {spec.get('kapasitas_liter')} L" if spec.get("kapasitas_liter") else ""
            info_lap = f", {spec.get('lapisan_pabrik')}" if spec.get("lapisan_pabrik") else ""
            teks = f"Spesifikasi acuan: kelas {spec.get('kelas')}{info_lit}, daya {spec.get('daya_watt')} Watt{info_lap}, umur standar {spec.get('umur_tahun_standar')} tahun, bersihkan kerak tiap {spec.get('interval_rawat_bulan')} bulan."
        else:
            info_wh = f", baterai {spec.get('kapasitas_wh')} Wh (info)" if spec.get("kapasitas_wh") else ""
            teks = f"Spesifikasi acuan: kelas {spec.get('kelas')}{info_wh}, RAM {spec.get('ram_gb_standar')} GB, {spec.get('tipe_storage_standar', 'SSD')}, rilis {spec.get('tahun_rilis')}."
        self.lbl_info_model.configure(text=teks)

    def _segarkan_dropdown_tanpa_reset(self) -> None:
        """Memperbarui daftar dropdown kategori/merek/model tanpa mereset form.

        Dipakai setelah model ditambah/dihapus dari tab Tambah Model agar
        pilihan terbaru langsung tersedia di tab Estimasi.
        """
        kat = self.var_kategori.get()
        self.cb_kategori["values"] = [k for k in self.pengelola.daftar_kategori(self.data_model) if k in KATEGORI_DIDUKUNG] or list(KATEGORI_DIDUKUNG)
        self.cb_merek["values"] = self.pengelola.daftar_merek(self.data_model, kat)
        self.cb_model["values"] = self.pengelola.daftar_model(self.data_model, kat, self.var_merek.get().strip())
        self._perbarui_info_model()


# =============================================================================
# BAGIAN 5 — MIXIN HASIL ESTIMASI (GUIHasilMixin)
# Metode:
# - _bersihkan_tree(*trees) : hapus semua baris pada Treeview yang diberikan.
# - _reset_panel_hasil() : kosongkan semua widget panel kanan & hasil_terakhir.
# - _segarkan_scroll_hasil() : hitung ulang scrollregion lalu gulir ke atas.
# - _reset_form() : bangun ulang form kategori aktif (tombol Reset).
# - _hitung_estimasi() : ambil isian form -> bentuk objek HP/PanciListrik/
#   Laptop -> hitung_sisa_umur() -> simpan hasil_terakhir -> tampilkan hasil.
#   ValueError (input tidak valid) dan KeyError/TypeError/ZeroDivisionError
#   (konfigurasi rusak) ditampilkan sebagai kotak pesan error.
# - _gambar_grafik_komponen() : gambar batang horizontal sisa umur tiap
#   komponen; warna hijau/oranye/merah sesuai status, garis putus-putus untuk
#   ambang Waspada & Aman, label "Nonaktif" untuk komponen 9999 bulan.
# - _tampilkan_hasil(hasil) : isi ringkasan angka sisa umur, badge status
#   (termasuk kasus khusus komponen 0 bulan), peringatan data, info listrik,
#   tabel komponen (dengan peran: pembatas utama, normal, habis, nonaktif),
#   jadwal perawatan, catatan khusus, saran, disclaimer, tabel rekomendasi
#   part, dan tabel potensi pemanfaatan ulang.
# =============================================================================


class GUIHasilMixin:
    """Mixin perhitungan dan penayangan hasil estimasi pada panel kanan."""

    def _bersihkan_tree(self, *trees: ttk.Treeview) -> None:
        """Menghapus seluruh baris pada satu atau beberapa Treeview."""
        for tree in trees:
            tree.delete(*tree.get_children())

    def _reset_panel_hasil(self) -> None:
        """Mengosongkan seluruh tampilan hasil di panel kanan.

        Mengatur hasil_terakhir = None, mengosongkan teks label, menyembunyikan
        peringatan & info listrik, menghapus gambar grafik, menyembunyikan
        jadwal perawatan, mengosongkan isi tabel part/potensi/komponen, lalu
        menyegarkan scroll (kembali ke atas).
        """
        self.hasil_terakhir = None
        self.lbl_status_kosong.configure(text="Belum ada hasil yang dihitung. Isi data perangkat di sebelah kiri lalu tekan Hitung Estimasi (Ctrl+Enter / F5).")
        self.lbl_hasil_utama.configure(text="")
        self.lbl_hasil_meta.configure(text="")
        self.lbl_badge_status.configure(text="", bg=PALET["permukaan"])
        self.lbl_peringatan_data.pack_forget()
        self.lbl_info_listrik.configure(text="")
        self.lbl_info_listrik.pack_forget()
        self.kanvas_grafik.delete("all")
        self.kanvas_grafik.configure(height=0)
        self.lbl_komponen_aus_judul.pack_forget()
        self.lbl_komponen_aus.pack_forget()
        self.lbl_catatan_khusus.configure(text="")
        self.lbl_saran.configure(text="Saran perawatan akan muncul setelah estimasi dihitung.", style="SheetInfo.TLabel")
        self.lbl_disclaimer.configure(text="")
        self.lbl_potensi_rusak.configure(
            text="Opsi pemanfaatan ulang (second-life, kanibal part, & daur ulang e-waste) muncul setelah estimasi dihitung.",
            style="SheetInfo.TLabel",
        )
        self._bersihkan_tree(self.tree_part, self.tree_potensi, self.tree_komponen)
        self._segarkan_scroll_hasil()

    def _segarkan_scroll_hasil(self) -> None:
        """Memperbarui scrollregion panel hasil kanan dan mengembalikan guliran ke atas."""
        if hasattr(self, "kanvas_hasil"):
            segarkan = getattr(self.kanvas_hasil, "_segarkan_scroll", None)
            if callable(segarkan):
                segarkan()
            self.kanvas_hasil.yview_moveto(0)

    def _reset_form(self) -> None:
        """Mereset form kategori aktif ke keadaan awal (tombol Reset).

        Membangun ulang form kategori yang sedang dipilih (nilai kembali
        default) lalu memperbarui info model & petunjuk SoH.
        """
        self._bangun_form_kategori(self.var_kategori.get())
        self._perbarui_info_model()

    def _hitung_estimasi(self) -> None:
        """Menjalankan perhitungan estimasi untuk isian form yang aktif.

        Langkah:
        1. Ambil kategori, merek, model, dan semua isian form.
        2. Pastikan kategori didukung; bila tidak, tampilkan error.
        3. Bentuk objek HP / PanciListrik / Laptop lalu panggil
           hitung_sisa_umur(). Konstruktor kategori memvalidasi input; bila
           ada yang tidak valid, ValueError ditampilkan lewat kotak pesan.
        4. Kesalahan konfigurasi JSON (KeyError/TypeError/ZeroDivisionError)
           ditampilkan dengan pesan khusus.
        5. Simpan hasil ke hasil_terakhir (termasuk data_input asli), tampilkan
           ke panel kanan lewat _tampilkan_hasil(), dan bila ada peringatan
           konsistensi data tampilkan kotak peringatan.
        """
        kat, merek, model = self.var_kategori.get(), self.var_merek.get().strip(), self.var_model.get().strip()
        kelas_map: dict[str, Any] = {"hp": HP, "panci_listrik": PanciListrik, "laptop": Laptop}
        if kat not in kelas_map or "vars" not in self.form_aktif_data:
            messagebox.showerror("Kategori Tidak Didukung", f"Kategori '{kat}' belum didukung oleh formulir aplikasi.")
            return
        try:
            data_input = {k: v.get() for k, v in self.form_aktif_data["vars"].items()}
            hasil = kelas_map[kat](merek, model, data_input, self.data_model, self.faktor).hitung_sisa_umur()
            hasil.data_input = data_input
        except ValueError as err:
            messagebox.showerror("Input Tidak Valid", str(err))
            return
        except (KeyError, TypeError, ZeroDivisionError) as err:
            messagebox.showerror("Data Konfigurasi Bermasalah", f"Perhitungan gagal karena data_model.json atau faktor.json tidak lengkap/tidak valid ({type(err).__name__}: {err}).")
            return

        self.hasil_terakhir = hasil
        self._tampilkan_hasil(hasil)
        if hasil.peringatan:
            messagebox.showwarning("Peringatan Konsistensi Data", "\n".join(hasil.peringatan))

    def _gambar_grafik_komponen(self) -> None:
        """Menggambar diagram batang horizontal komponen di kanvas grafik.

        Skala maksimum = max(1.5 x ambang Aman, 36 bulan, nilai komponen
        aktif terbesar). Menggambar garis putus-putus vertikal untuk ambang
        Waspada & Aman, lalu satu batang per komponen:
        - hijau bila > ambang Aman, oranye bila >= ambang Waspada, merah bila
          di bawahnya; komponen nonaktif (>= 9999) ditandai teks "Nonaktif".
        Kanvas diberi tinggi sesuai jumlah komponen dan digambar ulang saat
        ukuran kanvas berubah.
        """
        self.kanvas_grafik.delete("all")
        if self.hasil_terakhir is None or not self.hasil_terakhir.komponen:
            self.kanvas_grafik.configure(height=0)
            return
        h = self.hasil_terakhir
        batas_nonaktif = float(self.faktor.get("batas_tidak_membatasi_bulan", BATAS_TIDAK_MEMBATASI_DEFAULT))
        ambang = ambil_ambang_status(self.faktor, h.kategori)
        nilai_aktif = [v for v in h.komponen.values() if v < batas_nonaktif]
        skala_maks = max([ambang["aman_di_atas_bulan"] * 1.5, 36.0] + nilai_aktif)

        baris_t, y_offset = 24, 18
        y_batang_bawah = y_offset + len(h.komponen) * baris_t
        self.kanvas_grafik.configure(height=y_batang_bawah + 6)
        lebar = max(320, self.kanvas_grafik.winfo_width() or 420)
        x_awal, x_akhir = 115, max(205, lebar - 72)
        bentang = max(40, x_akhir - x_awal)

        for nilai_batas, label_batas in ((ambang["waspada_di_atas_bulan"], f"Waspada {ambang['waspada_di_atas_bulan']:g}b"), (ambang["aman_di_atas_bulan"], f"Aman {ambang['aman_di_atas_bulan']:g}b")):
            rasio_b = min(1.0, max(0.0, nilai_batas / skala_maks)) if skala_maks > 0 else 0.0
            x_g = x_awal + int(bentang * rasio_b)
            self.kanvas_grafik.create_line(x_g, 14, x_g, y_batang_bawah, fill=PALET["garis"], dash=(3, 3), width=1)
            self.kanvas_grafik.create_text(x_g, 2, text=label_batas, anchor="n", fill=PALET["teks_sekunder"], font=(FONT_UTAMA, 7))

        for idx, (nama, nilai) in enumerate(h.komponen.items()):
            y0 = y_offset + idx * baris_t
            self.kanvas_grafik.create_text(4, y0 + 8, text=nama.title(), anchor="w", fill=PALET["teks"], font=(FONT_UTAMA, 8, "bold"))
            self.kanvas_grafik.create_rectangle(x_awal, y0 + 2, x_akhir, y0 + 15, fill=PALET["bar_latar"], outline="")
            if nilai >= batas_nonaktif:
                self.kanvas_grafik.create_text(x_akhir + 6, y0 + 8, text="Nonaktif", anchor="w", fill=PALET["teks_sekunder"], font=(FONT_UTAMA, 8))
                continue
            rasio = min(1.0, max(0.0, nilai / skala_maks)) if skala_maks > 0 else 0.0
            panjang = max(4 if nilai > 0 else 0, int(bentang * rasio))
            warna = PALET["bar_aman"] if nilai > ambang["aman_di_atas_bulan"] else (PALET["bar_waspada"] if nilai >= ambang["waspada_di_atas_bulan"] else PALET["bar_bahaya"])
            if panjang > 0:
                self.kanvas_grafik.create_rectangle(x_awal, y0 + 2, x_awal + panjang, y0 + 15, fill=warna, outline="")
            self.kanvas_grafik.create_text(x_akhir + 6, y0 + 8, text=f"{nilai} bln", anchor="w", fill=PALET["teks"], font=(FONT_UTAMA, 8))

    def _tampilkan_hasil(self, hasil: HasilEstimasi) -> None:
        """Menulis seluruh isi objek HasilEstimasi ke widget panel kanan.

        Bagian yang diisi berurutan:
        1. Ringkasan: angka sisa bulan (atau "0.0 bulan (batas layak tercapai)")
           dan teks "Perkiraan ~X tahun Y bulan untuk merek model".
        2. Badge status berwarna sesuai ambang kategori. Ada kasus khusus: bila
           status "Segera Cek/Ganti" tetapi sisa efektif masih >= ambang
           waspada, badge menjelaskan komponen/software yang sudah habis.
        3. Peringatan data (bila ada) & info pemakaian listrik (khusus panci).
        4. Tabel komponen: nama, sisa bulan, dan peran (Pembatas utama, Normal,
           Sudah di batas layak, Update berakhir, Tidak membatasi, atau
           Menyamai pembatas utama), plus warna baris sesuai status.
        5. Grafik batang komponen.
        6. Jadwal perawatan & komponen cepat aus (bila ada).
        7. Catatan khusus, daftar saran, dan disclaimer model.
        8. Tabel rekomendasi part & harga, serta tabel potensi pemanfaatan
           ulang (judul & skenario; bila kosong ditampilkan "-").
        Di akhir, scroll panel kanan disegarkan.
        """
        self.hasil_terakhir = hasil
        self.lbl_status_kosong.configure(text="")
        self.lbl_hasil_utama.configure(text="0.0 bulan (batas layak tercapai)" if hasil.sisa_bulan <= 0 else f"{hasil.sisa_bulan} bulan")
        self.lbl_hasil_meta.configure(text=f"Perkiraan {_format_bulan_manusia(hasil.sisa_bulan)} untuk {hasil.merek} {hasil.model}")

        ambang = ambil_ambang_status(self.faktor, hasil.kategori)
        aman_di_atas, waspada_di_atas = ambang["aman_di_atas_bulan"], ambang["waspada_di_atas_bulan"]
        # Status khusus: ada komponen habis (0 bulan) meski sisa efektif masih di atas ambang waspada.
        if hasil.status == "Segera Cek/Ganti" and hasil.sisa_bulan >= waspada_di_atas:
            ket_habis = "Update software berakhir" if hasil.pembatas_utama == "software" else f"Komponen {hasil.pembatas_utama.title()} sudah habis"
            bg, fg, label_status = PALET["bahaya_bg"], PALET["bahaya_fg"], f"Status: Segera Cek/Ganti ({ket_habis})"
        else:
            warna_status = {
                "Aman": (PALET["aman_bg"], PALET["aman_fg"], f"Status: Aman (> {aman_di_atas:g} bulan)"),
                "Waspada": (PALET["waspada_bg"], PALET["waspada_fg"], f"Status: Waspada ({waspada_di_atas:g} sampai {aman_di_atas:g} bulan)"),
                "Segera Cek/Ganti": (PALET["bahaya_bg"], PALET["bahaya_fg"], f"Status: Segera Cek/Ganti (< {waspada_di_atas:g} bulan)"),
            }
            bg, fg, label_status = warna_status.get(hasil.status, (PALET["permukaan"], PALET["teks"], f"Status: {hasil.status}"))
        self.lbl_badge_status.configure(text=label_status, bg=bg, fg=fg)

        if hasil.peringatan:
            self.lbl_peringatan_data.configure(text="Peringatan Data: " + " ".join(p.strip() for p in hasil.peringatan))
            self.lbl_peringatan_data.pack(fill="x", pady=(0, 8), before=self.lbl_judul_komponen)
        else:
            self.lbl_peringatan_data.pack_forget()
        if hasil.info_listrik:
            self.lbl_info_listrik.configure(text="Perkiraan Pemakaian Listrik: " + hasil.info_listrik)
            self.lbl_info_listrik.pack(fill="x", pady=(0, 6), before=self.lbl_judul_komponen)
        else:
            self.lbl_info_listrik.pack_forget()

        self._bersihkan_tree(self.tree_komponen, self.tree_part, self.tree_potensi)
        batas_nonaktif = float(self.faktor.get("batas_tidak_membatasi_bulan", BATAS_TIDAK_MEMBATASI_DEFAULT))
        nilai_pembatas = hasil.komponen.get(hasil.pembatas_utama, 0.0)
        # Tabel komponen: tandai pembatas utama, komponen nonaktif, habis, atau menyamai pembatas.
        for nama, nilai in hasil.komponen.items():
            if nama == hasil.pembatas_utama:
                ket = "Pembatas utama"
            elif nilai >= batas_nonaktif:
                ket = "Tidak membatasi (penggunaan nol)"
            elif nilai <= 0:
                ket = "Update berakhir (0 bln)" if nama == "software" else "Sudah di batas layak (0 bln)"
            elif abs(nilai - nilai_pembatas) < 1e-6:
                ket = "Menyamai pembatas utama"
            else:
                ket = "Normal"
            tag = "nonaktif" if nilai >= batas_nonaktif else ("aman" if nilai > aman_di_atas else ("waspada" if nilai >= waspada_di_atas else "bahaya"))
            self.tree_komponen.insert("", "end", values=(nama.title(), nilai, ket), tags=(tag,))

        self._gambar_grafik_komponen()
        if hasil.komponen_aus:
            self.lbl_komponen_aus_judul.pack(anchor="w", pady=(0, 4), before=self.lbl_catatan_khusus)
            self.lbl_komponen_aus.configure(text="\n".join(f"• {item['nama']}: sisa {item['sisa']} ({item['status']})" for item in hasil.komponen_aus))
            self.lbl_komponen_aus.pack(fill="x", pady=(0, 8), before=self.lbl_catatan_khusus)
        else:
            self.lbl_komponen_aus_judul.pack_forget()
            self.lbl_komponen_aus.pack_forget()

        catatan_bersih = [c.strip().rstrip(".") + "." for c in hasil.catatan_khusus if c.strip()]
        self.lbl_catatan_khusus.configure(text="\n".join(f"• {c}" for c in catatan_bersih) if catatan_bersih else "")
        self.lbl_saran.configure(text="\n".join(f"- {baris}" for baris in hasil.saran), style="SheetForm.TLabel")
        self.lbl_disclaimer.configure(text="Catatan model: seluruh bobot dan faktor perhitungan merupakan asumsi berbasis aturan kelompok, belum dikalibrasi dengan data kerusakan nyata. Label keyakinan menunjukkan kelengkapan data, bukan peluang statistik.")

        for it in hasil.rekomendasi_part:
            self.tree_part.insert("", "end", values=(it.get("part", ""), it.get("kisaran_harga", ""), it.get("prioritas", "Preventif")))

        if hasil.potensi_rusak:
            self.lbl_potensi_rusak.configure(text="\n".join(f"• {p.get('judul', '')} ({p.get('skenario', '')}): {p.get('manfaat', '')}" for p in hasil.potensi_rusak), style="SheetForm.TLabel")
            for p in hasil.potensi_rusak:
                self.tree_potensi.insert("", "end", values=(p.get("judul", ""), p.get("skenario", "")))
        else:
            self.lbl_potensi_rusak.configure(text="-", style="SheetInfo.TLabel")
        self._segarkan_scroll_hasil()


# =============================================================================
# BAGIAN 6 — MIXIN AKSI PENGGUNA (GUIAksiMixin)
# Aksi yang dipicu tombol. Metode:
# - _muat_contoh_demo(kategori) : pilih kategori/merek/model contoh, isi field
#   sesuai preset (HP Xiaomi Redmi Note 13, Panci Han River HRLG01, Laptop
#   Asus Vivobook), lalu langsung panggil _hitung_estimasi().
# - _deteksi_laptop_ini() : pindah ke kategori laptop bila perlu, panggil
#   deteksi_perangkat_lokal(), isi merek/model yang cocok di data_model, SoH,
#   RAM, dan sisa storage yang terbaca, lalu tampilkan ringkasan hasil deteksi.
# - _ambil_target_model_tambah() : ambil (kategori, merek, model) dari form
#   tab Tambah Model.
# - _segarkan_setelah_ubah_model(pesan) : muat ulang data_model dari berkas,
#   kosongkan isian merek/model, segarkan dropdown, tampilkan pesan berhasil.
# - _muat_spec_model_lama() : cari spesifikasi model di form lalu isi semua
#   kolom spesifikasi; beri info bila model tidak ditemukan.
# - _simpan_model_baru() : validasi identitas & spesifikasi, minta konfirmasi
#   bila model sudah ada (timpa), simpan lewat PengelolaFile.tambah_model().
# - _hapus_model_lama() : minta konfirmasi lalu hapus lewat
#   PengelolaFile.hapus_model().
# =============================================================================


class GUIAksiMixin:
    """Mixin aksi pengguna: contoh cepat, deteksi laptop, dan pengelolaan model."""

    def _muat_contoh_demo(self, kategori: str) -> None:
        """Mengisi contoh perangkat realistis 1-klik lalu langsung menghitung.

        Preset per kategori: HP Xiaomi Redmi Note 13, Panci Han River HRLG01,
        dan Laptop Asus Vivobook, dengan usia pakai 2 tahun terakhir. Setelah
        kategori/merek/model/field diisi, toggle ganti part disesuaikan lalu
        _hitung_estimasi() dipanggil sehingga hasil langsung tampil.
        """
        tahun_pakai = str(max(2020, date.today().year - 2))
        preset: dict[str, dict[str, Any]] = {
            "hp": {
                "merek": "Xiaomi", "model": "Redmi Note 13",
                "isian": {"bulan_mulai": "3", "tahun_mulai": tahun_pakai, "jumlah_ngecas": "1.5", "persen_ngecas": "60", "soh": "84", "sisa_storage_persen": "28", "suhu": "hangat", "charger": "original", "fast_charging": "ya"},
            },
            "panci_listrik": {
                "merek": "Han River", "model": "HRLG01",
                "isian": {"bulan_mulai": "1", "tahun_mulai": tahun_pakai, "frekuensi_masak_hari": "2", "bulan_bersih_kerak": "2", "mode_masak": "sering tumis atau goreng panas tinggi", "lapisan_panci": "mulai baret ringan atau lengket", "kabel_panas": False, "pernah_ganti_part": False},
            },
            "laptop": {
                "merek": "Asus", "model": "Vivobook",
                "isian": {"bulan_mulai": "6", "tahun_mulai": tahun_pakai, "jumlah_ngecas": "1", "persen_ngecas": "50", "soh": "79", "ram_gb": "8", "ram_terpakai_persen": "75", "sisa_storage_persen": "32", "bulan_bersih_termal": "14", "suhu": "hangat"},
            },
        }
        cfg = preset.get(kategori)
        if not cfg:
            return
        self.var_kategori.set(kategori)
        self._saat_kategori_berubah()
        self.var_merek.set(cfg["merek"])
        self._saat_merek_berubah(pertahankan_model=True)
        self.var_model.set(cfg["model"])
        self._perbarui_info_model()

        vars_form = self.form_aktif_data.get("vars", {})
        for k, v in cfg["isian"].items():
            if k in vars_form:
                vars_form[k].set(v)
        if "toggle_ganti" in self.form_aktif_data:
            self.form_aktif_data["toggle_ganti"]()
        self._hitung_estimasi()

    def _deteksi_laptop_ini(self) -> None:
        """Membaca data laptop lokal lewat deteksi_perangkat_lokal() ke form.

        Langkah: pastikan kategori laptop (bangun ulang form bila perlu) ->
        panggil deteksi_perangkat_lokal() -> isi merek bila dikenali di
        data_model, pilih model yang namanya cocok dengan produk terbaca ->
        isi kolom SoH, RAM, dan sisa storage yang tidak None -> perbarui info
        model -> tampilkan kotak pesan berisi pesan deteksi & daftar field
        yang terisi otomatis.
        """
        if self.var_kategori.get() != "laptop":
            self.var_kategori.set("laptop")
            self._saat_kategori_berubah()

        info = deteksi_perangkat_lokal()
        vars_form = self.form_aktif_data.get("vars", {})
        terisi: list[str] = []

        merek_deteksi = info.get("merek")
        if merek_deteksi and merek_deteksi in self.pengelola.daftar_merek(self.data_model, "laptop"):
            self.var_merek.set(merek_deteksi)
            self._saat_merek_berubah()
            terisi.append(f"Merek: {merek_deteksi}")
            produk_teks = str(info.get("model_produk") or "").casefold()
            kandidat = [m for m in self.pengelola.daftar_model(self.data_model, "laptop", merek_deteksi) if produk_teks and m.casefold() in produk_teks]
            if kandidat:
                model_cocok = max(kandidat, key=len)
                self.var_model.set(model_cocok)
                terisi.append(f"Model: {model_cocok}")

        for kunci, label, satuan in (("soh", "SoH", "%"), ("ram_gb", "RAM", " GB"), ("sisa_storage_persen", "Sisa Storage", "%")):
            val = info.get(kunci)
            if val is not None and kunci in vars_form:
                teks_val = str(int(val) if kunci == "ram_gb" and float(val).is_integer() else val)
                vars_form[kunci].set(teks_val)
                terisi.append(f"{label}: {teks_val}{satuan}")

        self._perbarui_info_model()
        ringkas_isi = ", ".join(terisi) if terisi else "tidak ada field yang terisi otomatis"
        messagebox.showinfo("Deteksi Laptop Ini", f"{info.get('pesan', '')}\n\nTerisi ke form: {ringkas_isi}")

    def _ambil_target_model_tambah(self) -> tuple[str, str, str]:
        """Mengambil (kategori, merek, model) dari form tab Tambah Model."""
        return self.var_tambah_kat.get(), self.var_tambah_merek.get().strip(), self.var_tambah_model.get().strip()

    def _segarkan_setelah_ubah_model(self, pesan: str) -> None:
        """Memuat ulang data model setelah simpan/hapus lalu menyegarkan dropdown.

        Membaca ulang data_model.json agar perubahan tersimpan, mengosongkan
        input merek & model di tab Tambah Model, memanggil
        _segarkan_dropdown_tanpa_reset(), lalu menampilkan pesan berhasil.
        """
        self.data_model, _ = self.pengelola.baca_data_model()
        self.var_tambah_merek.set("")
        self.var_tambah_model.set("")
        self._segarkan_dropdown_tanpa_reset()
        messagebox.showinfo("Berhasil", pesan)

    def _muat_spec_model_lama(self) -> None:
        """Memuat spesifikasi model yang sudah terdaftar ke form Tambah Model.

        Mencari model berdasarkan kategori, merek, nama model yang diisi;
        bila tidak ditemukan tampilkan info. Bila ada, setiap kolom di
        vars_spec_tambah diisi nilai dari spesifikasi (None menjadi "").
        """
        kat, merek, model = self._ambil_target_model_tambah()
        spec = self.pengelola.ambil_spesifikasi(self.data_model, kat, merek, model)
        if spec is None:
            messagebox.showinfo("Tidak Ditemukan", f"Model '{merek} {model}' tidak ditemukan di kategori '{kat}'.")
            return
        for kunci, (_, _, var) in self.vars_spec_tambah.items():
            val = spec.get(kunci, "")
            var.set("" if val is None else str(val))

    def _hapus_model_lama(self) -> None:
        """Menghapus model terdaftar dari data_model.json dengan konfirmasi.

        Validasi merek/model terisi & terdaftar, minta konfirmasi ya/tidak,
        lalu panggil PengelolaFile.hapus_model(). Bila berhasil, data model
        dimuat ulang dan dropdown disegarkan; bila gagal, tampilkan error.
        """
        kat, merek, model = self._ambil_target_model_tambah()
        if not merek or not model:
            messagebox.showerror("Input Tidak Lengkap", "Isi merek dan nama model yang ingin dihapus.")
            return
        if not self.pengelola.model_sudah_ada(self.data_model, kat, merek, model):
            messagebox.showinfo("Tidak Ditemukan", f"Model '{merek} {model}' tidak terdaftar di kategori '{kat}'.")
            return
        if not messagebox.askyesno("Konfirmasi Hapus Model", f"Hapus model '{merek} {model}' ({kat}) dari data_model.json?"):
            return
        sukses, pesan = self.pengelola.hapus_model(kat, merek, model)
        if not sukses:
            messagebox.showerror("Gagal Menghapus Model", pesan)
            return
        self._segarkan_setelah_ubah_model(pesan)

    def _simpan_model_baru(self) -> None:
        """Memvalidasi form Tambah Model lalu menyimpannya ke data_model.json.

        Langkah:
        1. Pastikan merek & nama model diisi.
        2. Kumpulkan semua nilai spesifikasi dan validasi lewat
           validasi_spesifikasi_baru(); ValueError ditampilkan sebagai error.
        3. Bila model sudah terdaftar, minta konfirmasi untuk menimpa.
        4. Simpan lewat PengelolaFile.tambah_model() (penulisan atomik). Bila
           gagal tampilkan error; bila berhasil muat ulang data model dan
           segarkan dropdown lewat _segarkan_setelah_ubah_model().
        """
        kat, merek, model = self._ambil_target_model_tambah()
        if not merek or not model:
            messagebox.showerror("Data Model Tidak Valid", "Merek dan nama model tidak boleh kosong.")
            return
        try:
            spesifikasi = validasi_spesifikasi_baru(kat, {k: v.get().strip() for k, (_, _, v) in self.vars_spec_tambah.items()})
        except ValueError as err:
            messagebox.showerror("Data Model Tidak Valid", str(err))
            return

        if self.pengelola.model_sudah_ada(self.data_model, kat, merek, model):
            if not messagebox.askyesno("Model Sudah Ada", f"'{merek} {model}' sudah terdaftar. Timpa spesifikasi lamanya?"):
                return
        sukses, pesan = self.pengelola.tambah_model(kat, merek, model, spesifikasi)
        if not sukses:
            messagebox.showerror("Gagal Menyimpan Model", pesan)
            return
        self._segarkan_setelah_ubah_model(pesan)


# =============================================================================
# BAGIAN 7 — KELAS UTAMA APLIKASI (AplikasiGUI)
# Merangkai ketiga mixin di atas. Metode:
# - __init__(root, pengelola_file) : atur judul/ukuran jendela, muat
#   data_model.json & faktor.json (faktor rusak -> error lalu tutup jendela;
#   data_model rusak -> pakai cadangan + peringatan), siapkan state awal,
#   panggil _konfigurasi_gaya(), _bangun_kerangka(), _muat_opsi_kategori(),
#   lalu pasang pintasan F5 & Ctrl+Enter.
# - _pintasan_hitung(event) : jalankan _hitung_estimasi() hanya saat tab
#   Estimasi sedang aktif.
# - _konfigurasi_gaya() : style ttk tema "clam", warna & font tiap jenis
#   label/tombol/tab/treeview, dan penerusan gulir mouse dari Combobox/
#   Spinbox/Treeview ke kanvas induknya.
# - _bangun_kerangka() : header hijau tua, Notebook dengan tab "Estimasi" dan
#   "Tambah Model", lalu memanggil _buat_tab_estimasi() dan
#   _buat_tab_tambah_model().
# =============================================================================


class AplikasiGUI(GUIKomponenMixin, GUIHasilMixin, GUIAksiMixin):
    """Kelas utama aplikasi yang merangkai seluruh mixin dan memuat data konfigurasi."""

    def __init__(self, root: tk.Tk, pengelola_file: PengelolaFile) -> None:
        """Menyiapkan jendela utama dan memuat konfigurasi aplikasi.

        Langkah:
        1. Simpan root & PengelolaFile, atur judul, ukuran 1180x760, ukuran
           minimum 940x620, dan warna latar.
        2. Baca data_model.json & faktor.json. Bila faktor.json rusak/kosong,
           tampilkan error lalu tutup jendela (aplikasi tidak bisa jalan tanpa
           parameter aturan).
        3. Siapkan state: hasil_terakhir=None, _semua_model_merek,
           form_aktif_data.
        4. Panggil _konfigurasi_gaya(), _bangun_kerangka(),
           _muat_opsi_kategori().
        5. Pasang pintasan F5 dan Ctrl+Enter ke _pintasan_hitung.
        6. Bila data_model.json memakai cadangan, tampilkan peringatan.
        """
        self.root, self.pengelola = root, pengelola_file
        self.root.title("Estimator Sisa Umur Pakai Barang")
        self.root.geometry("1180x760")
        self.root.minsize(940, 620)
        self.root.configure(bg=PALET["latar"])

        self.data_model, warn_model = self.pengelola.baca_data_model()
        self.faktor, warn_faktor = self.pengelola.baca_faktor()
        if warn_faktor or not self.faktor:
            messagebox.showerror("Error File Konfigurasi", warn_faktor or "File faktor.json kosong atau tidak valid.")
            self.root.destroy()
            return
        self.hasil_terakhir: HasilEstimasi | None = None
        self._semua_model_merek: list[str] = []
        self.form_aktif_data: dict[str, Any] = {}

        self._konfigurasi_gaya()
        self._bangun_kerangka()
        self._muat_opsi_kategori()

        self.root.bind("<F5>", self._pintasan_hitung)
        self.root.bind("<Control-Return>", self._pintasan_hitung)
        if warn_model:
            messagebox.showwarning("Peringatan File Konfigurasi", warn_model)

    def _pintasan_hitung(self, _event: tk.Event | None = None) -> None:
        """Menjalankan estimasi lewat pintasan keyboard saat tab Estimasi aktif.

        Dipasang pada tombol F5 dan Ctrl+Enter. Bila tab yang aktif adalah tab
        Tambah Model, pintasan diabaikan agar tidak salah hitung.
        """
        if self.notebook.select() == str(self.tab_estimasi):
            self._hitung_estimasi()

    def _konfigurasi_gaya(self) -> None:
        """Mengatur tema clam, warna, font ttk, dan penerusan gulir mouse.

        Langkah:
        1. Pakai theme "clam" agar warna seragam lintas OS; tombol bisa
           diaktifkan dengan tombol Enter.
        2. Untuk Combobox, Spinbox, dan Treeview: roda mouse diteruskan ke
           kanvas gulir induk, kecuali Treeview yang punya scrollbar sendiri
           (scroll sendiri).
        3. Konfigurasi style ttk: TFrame, Lembar.TFrame, Latar*, Sheet*,
           TNotebook & tab, Aksen.TButton, Sekunder.TButton, Treeview &
           heading-nya sesuai PALET dan FONT_UTAMA.
        """
        style = ttk.Style()
        style.theme_use("clam")
        self.root.bind_class("TButton", "<Return>", lambda e: e.widget.invoke())

        def teruskan_gulir(ev: tk.Event) -> str | None:
            if isinstance(ev.widget, ttk.Treeview) and str(ev.widget.cget("yscrollcommand") or "").strip():
                return None
            target = _cari_kanvas_scroll(ev.widget)
            if target is not None:
                _gulir_kanvas(target, ev)
            return "break"

        for kelas_widget in ("TCombobox", "TSpinbox", "Treeview"):
            self.root.bind_class(kelas_widget, "<MouseWheel>", teruskan_gulir)
            if sys.platform.startswith("linux"):
                self.root.bind_class(kelas_widget, "<Button-4>", teruskan_gulir)
                self.root.bind_class(kelas_widget, "<Button-5>", teruskan_gulir)

        style.configure("TFrame", background=PALET["latar"])
        style.configure("Lembar.TFrame", background=PALET["permukaan"])
        style.configure("Latar.TCheckbutton", background=PALET["latar"], foreground=PALET["teks"], font=(FONT_UTAMA, 9))
        for nama, bg, fg, fnt in (
            ("TLabel", PALET["latar"], PALET["teks"], (FONT_UTAMA, 10)),
            ("LatarForm.TLabel", PALET["latar"], PALET["teks"], (FONT_UTAMA, 9)),
            ("LatarWajib.TLabel", PALET["latar"], PALET["teks"], (FONT_UTAMA, 9, "bold")),
            ("LatarInfo.TLabel", PALET["latar"], PALET["teks_sekunder"], (FONT_UTAMA, 9)),
            ("LatarJudul.TLabel", PALET["latar"], PALET["teks"], (FONT_UTAMA, 11, "bold")),
            ("LatarSeksi.TLabel", PALET["latar"], PALET["aksen"], (FONT_UTAMA, 9, "bold")),
            ("SheetForm.TLabel", PALET["permukaan"], PALET["teks"], (FONT_UTAMA, 9)),
            ("SheetWajib.TLabel", PALET["permukaan"], PALET["teks"], (FONT_UTAMA, 9, "bold")),
            ("SheetInfo.TLabel", PALET["permukaan"], PALET["teks_sekunder"], (FONT_UTAMA, 9)),
            ("SheetJudul.TLabel", PALET["permukaan"], PALET["teks"], (FONT_UTAMA, 11, "bold")),
        ):
            style.configure(nama, background=bg, foreground=fg, font=fnt)

        style.configure("TNotebook", background=PALET["latar"], borderwidth=0)
        style.configure("TNotebook.Tab", padding=(14, 6), font=(FONT_UTAMA, 9, "bold"), background="#DCE5DE", foreground=PALET["teks"])
        style.map("TNotebook.Tab", background=[("selected", PALET["permukaan"])], foreground=[("selected", PALET["aksen"])])
        style.configure("Aksen.TButton", background=PALET["aksen"], foreground="#FFFFFF", font=(FONT_UTAMA, 10, "bold"), padding=(14, 7), borderwidth=0)
        style.map("Aksen.TButton", background=[("active", PALET["aksen_hover"]), ("disabled", PALET["garis"])])
        style.configure("Sekunder.TButton", background=PALET["permukaan"], foreground=PALET["teks"], font=(FONT_UTAMA, 9), padding=(10, 6))
        style.map("Sekunder.TButton", background=[("active", PALET["lembut"])])
        style.configure("Treeview", rowheight=25, font=(FONT_UTAMA, 9), background=PALET["permukaan"], foreground=PALET["teks"], fieldbackground=PALET["permukaan"])
        style.configure("Treeview.Heading", font=(FONT_UTAMA, 9, "bold"), background="#E1EAE3", foreground=PALET["teks"])
        style.map("Treeview", background=[("selected", PALET["aman_bg"])], foreground=[("selected", PALET["aksen"])])

    def _bangun_kerangka(self) -> None:
        """Membangun header aplikasi dan Notebook berisi tab Estimasi & Tambah Model.

        Header berwarna aksen berisi judul aplikasi dan subjudul bahwa hasil
        adalah estimasi berbasis aturan, bukan jaminan umur. Notebook memiliki
        dua tab: "Estimasi" (tab_estimasi) dan "Tambah Model" (tab_tambah);
        keduanya langsung diisi lewat _buat_tab_estimasi() dan
        _buat_tab_tambah_model().
        """
        header = tk.Frame(self.root, bg=PALET["aksen"], padx=20, pady=12)
        header.pack(fill="x")
        tk.Label(header, text="Estimator Sisa Umur Pakai Barang", bg=PALET["aksen"], fg="#FFFFFF", font=(FONT_UTAMA, 15, "bold")).pack(anchor="w")
        tk.Label(
            header, text="Perkiraan berbasis aturan untuk HP, Laptop, dan Panci Listrik (estimasi berbasis aturan, bukan jaminan umur)",
            bg=PALET["aksen"], fg=PALET["aksen_sub"], font=(FONT_UTAMA, 9),
        ).pack(anchor="w", pady=(2, 0))

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=16, pady=(10, 14))
        self.tab_estimasi = ttk.Frame(self.notebook, padding=(4, 10, 4, 4))
        self.tab_tambah = ttk.Frame(self.notebook, padding=(4, 10, 4, 4))
        self.notebook.add(self.tab_estimasi, text="Estimasi")
        self.notebook.add(self.tab_tambah, text="Tambah Model")
        self._buat_tab_estimasi()
        self._buat_tab_tambah_model()


# =============================================================================
# BAGIAN 8 — DEMO CLI & TITIK MASUK PROGRAM
# - demo_polimorfisme(pengelola) : membuat 3 objek contoh (HP Samsung A55,
#   PanciListrik Advance C-310, Laptop Asus Vivobook) lalu memanggil
#   evaluasi_banyak_barang() (satu loop polimorfik hitung_sisa_umur()).
# - main() : membuat PengelolaFile dengan folder data/ di samping gui.py.
#   Bila argumen "--demo" ada, cetak ringkasan tiap hasil lalu selesai.
#   Selain itu: atur DPI awareness di Windows (opsional), buat jendela Tk,
#   jalankan AplikasiGUI(root, pengelola), lalu root.mainloop().
# =============================================================================


def demo_polimorfisme(pengelola: PengelolaFile) -> list[HasilEstimasi]:
    """Contoh polimorfisme: satu loop menghitung HP, Panci Listrik, dan Laptop.

    Membuat tiga objek contoh dengan isian secukupnya lalu mengembalikan
    daftar HasilEstimasi dari evaluasi_banyak_barang(). Dipakai oleh mode
    "python gui.py --demo".
    """
    data_model, _ = pengelola.baca_data_model()
    faktor, _ = pengelola.baca_faktor()
    daftar_barang = [
        HP("Samsung", "A55", {"bulan_mulai": "6", "tahun_mulai": "2025", "jumlah_ngecas": "1", "persen_ngecas": "50", "soh": "90"}, data_model, faktor),
        PanciListrik("Advance", "C-310", {"bulan_mulai": "6", "tahun_mulai": "2025", "frekuensi_masak_hari": "1.5", "bulan_bersih_kerak": "1"}, data_model, faktor),
        Laptop(
            "Asus",
            "Vivobook",
            {
                "bulan_mulai": "1", "tahun_mulai": "2024", "jumlah_ngecas": "1", "persen_ngecas": "50",
                "bulan_bersih_termal": "8", "sisa_storage_persen": "40", "ram_gb": "8", "ram_terpakai_persen": "60",
            },
            data_model,
            faktor,
        ),
    ]
    return evaluasi_banyak_barang(daftar_barang)


def main() -> None:
    """Titik masuk program: menjalankan GUI atau demo CLI "--demo".

    PengelolaFile dibuat dengan folder "data" di direktori gui.py. Bila
    "--demo" ada di argumen, hasil demo dicetak (kategori, merek/model, sisa
    bulan, status, pembatas, keyakinan) lalu selesai tanpa membuka jendela.
    Selain itu DPI awareness Windows diatur bila memungkinkan, jendela Tk
    dibuat, AplikasiGUI dijalankan, dan root.mainloop() memulai event loop.
    """
    pengelola = PengelolaFile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"))
    if "--demo" in sys.argv[1:]:
        for hasil in demo_polimorfisme(pengelola):
            print(
                f"[{hasil.kategori.upper()}] {hasil.merek} {hasil.model}: {hasil.sisa_bulan} bln | "
                f"Status: {hasil.status} | Pembatas: {hasil.pembatas_utama} | Keyakinan: {hasil.keyakinan}"
            )
        return
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    root = tk.Tk()
    AplikasiGUI(root, pengelola)
    root.mainloop()


if __name__ == "__main__":
    main()
