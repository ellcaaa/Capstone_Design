"""Akses basis data SQLite PANDU."""
import hashlib
import hmac
import os
import sqlite3
from datetime import date

import logic

BASE = os.path.dirname(os.path.abspath(__file__))


def lokasi() -> str:
    return os.environ.get("PANDU_DB", os.path.join(BASE, "pandu_demo.db"))


def koneksi() -> sqlite3.Connection:
    c = sqlite3.connect(lokasi())
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c


# ---------- akun ----------
def cek_sandi(sandi: str, tersimpan: str) -> bool:
    try:
        _, iterasi, garam, h = tersimpan.split("$")
        baru = hashlib.pbkdf2_hmac("sha256", sandi.encode(), bytes.fromhex(garam), int(iterasi)).hex()
        return hmac.compare_digest(baru, h)
    except ValueError:
        return False


def masuk(nama_pengguna: str, sandi: str):
    """Mengembalikan dict pengguna bila nama dan sandi cocok, selain itu None."""
    with koneksi() as c:
        r = c.execute("SELECT * FROM pengguna WHERE nama_pengguna = ?", (nama_pengguna.strip(),)).fetchone()
    if r and cek_sandi(sandi, r["kata_sandi"]):
        d = dict(r)
        d.pop("kata_sandi")
        return d
    return None


def nama_unit(kode_unit: str) -> str:
    with koneksi() as c:
        r = c.execute("SELECT nama_unit FROM unit WHERE kode_unit = ?", (kode_unit,)).fetchone()
    return r["nama_unit"] if r else kode_unit


# ---------- referensi ----------
def periode_tersedia() -> list:
    with koneksi() as c:
        return [r[0] for r in c.execute("SELECT DISTINCT periode FROM isian ORDER BY periode")]


def parameter_unit(kode_unit: str) -> list:
    """Semua parameter beserta keberlakuannya untuk satu unit."""
    with koneksi() as c:
        return [dict(r) for r in c.execute(
            """SELECT p.id_parameter, p.nama_parameter, p.indikator, p.satuan, k.berlaku
               FROM parameter p JOIN keberlakuan k ON k.id_parameter = p.id_parameter
               WHERE k.kode_unit = ? ORDER BY p.id_parameter""", (kode_unit,))]


def isian_unit(kode_unit: str, periode: str) -> dict:
    with koneksi() as c:
        return {r["id_parameter"]: dict(r) for r in c.execute(
            "SELECT * FROM isian WHERE kode_unit = ? AND periode = ?", (kode_unit, periode))}


def pengingat_terakhir(kode_unit: str, periode: str, hari_ini: date):
    """Pengingat aplikasi terbaru yang tanggalnya sudah tercapai (mengikuti Tanggal Simulasi)."""
    with koneksi() as c:
        r = c.execute(
            """SELECT tahap, tanggal FROM pengingat
               WHERE kode_unit = ? AND periode = ? AND saluran = 'Aplikasi' AND tanggal <= ?
               ORDER BY tanggal DESC LIMIT 1""", (kode_unit, periode, hari_ini.isoformat())).fetchone()
    return dict(r) if r else None


# ---------- simpan isian dan penanda ----------
def simpan_isian(kode_unit: str, id_parameter: int, periode: str, nilai: float, hari_ini: date) -> int:
    """Simpan nilai. Tanggal isi pertama tidak berubah saat simpan ulang. Lalu periksa penanda."""
    if nilai is None or nilai < 0:
        raise ValueError("Masukkan angka nol atau lebih")
    tgl = hari_ini.isoformat()
    with koneksi() as c:
        r = c.execute(
            "SELECT id_isian FROM isian WHERE kode_unit=? AND id_parameter=? AND periode=?",
            (kode_unit, id_parameter, periode)).fetchone()
        if r:
            id_isian = r["id_isian"]
            c.execute("UPDATE isian SET nilai=?, tanggal_ubah=? WHERE id_isian=?", (nilai, tgl, id_isian))
        else:
            id_isian = c.execute(
                """INSERT INTO isian (kode_unit,id_parameter,periode,nilai,tanggal_isi,tanggal_ubah)
                   VALUES (?,?,?,?,?,?)""", (kode_unit, id_parameter, periode, nilai, tgl, tgl)).lastrowid
        riwayat = [x[0] for x in c.execute(
            "SELECT nilai FROM isian WHERE kode_unit=? AND id_parameter=? AND periode<? ORDER BY periode",
            (kode_unit, id_parameter, periode))]
        _sinkron_penanda(c, id_isian, nilai, logic.cek_penanda(nilai, riwayat))
    return id_isian


def _sinkron_penanda(c, id_isian: int, nilai: float, jenis_baru: list):
    """Tambah penanda baru, hapus penanda Terbuka yang tidak berlaku lagi, biarkan yang sudah ditinjau."""
    ada = {r["jenis"]: r["status"] for r in c.execute(
        "SELECT jenis, status FROM penanda WHERE id_isian=?", (id_isian,))}
    for j in jenis_baru:
        if j not in ada:
            c.execute("INSERT INTO penanda (id_isian,jenis,nilai_awal) VALUES (?,?,?)", (id_isian, j, nilai))
    for j, st in ada.items():
        if st == "Terbuka" and j not in jenis_baru:
            c.execute("DELETE FROM penanda WHERE id_isian=? AND jenis=?", (id_isian, j))
