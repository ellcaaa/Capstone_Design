"""Membangun pandu_demo.db: skema, 17 unit anonim, keberlakuan, riwayat dummy, penanda, pengingat, akun demo.

Semua angka adalah DATA DUMMY. Jalankan:  python seed.py
Kata sandi akun demo: pandu123 (hanya untuk demo lokal).
"""
import hashlib
import math
import os
import random
import sqlite3
from datetime import date

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "pandu_demo.db")
SKEMA = os.path.join(BASE, "schema.sql")
SANDI_DEMO = "pandu123"

UNITS = (
    [(f"H0{i}", f"Hotel H0{i}", "Hotel") for i in range(1, 10)]
    + [("R01", "Resort R01", "Resort")]
    + [(f"P0{i}", f"Properti P0{i}", "Properti") for i in range(1, 8)]
)
PARAMETER = [
    (1, "Listrik", "Listrik", "kWh"),
    (2, "Air Tanah", "Air Bersih", "m3"),
    (3, "PDAM", "Air Bersih", "m3"),
    (4, "Air Limbah", "Air Limbah", "m3"),
]
# Tidak berlaku (TB) sesuai lembar pemantauan
TB_LISTRIK = {"H07"}
TB_AIR_BERSIH = {"H07", "P03"}
TB_LIMBAH = {"H03", "H07", "P01", "P03", "P07"}

BULAN = ["2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]
RIWAYAT = BULAN[:-1]
OKT = "2026-10"

RENTANG = {
    1: {"Hotel": (20000, 70000), "Resort": (120000, 200000), "Properti": (40000, 260000)},
    2: {"Hotel": (600, 2500), "Resort": (3000, 6000), "Properti": (200, 2000)},
    3: {"Hotel": (20, 150), "Resort": (50, 150), "Properti": (20, 150)},
}


def berlaku(kode, pid):
    if pid == 1:
        return kode not in TB_LISTRIK
    if pid in (2, 3):
        return kode not in TB_AIR_BERSIH
    return kode not in TB_LIMBAH


def bulan_depan(periode, hari):
    t, b = int(periode[:4]), int(periode[5:])
    t, b = (t + 1, 1) if b == 12 else (t, b + 1)
    return date(t, b, hari).isoformat()


def hash_sandi(sandi):
    garam = os.urandom(8).hex()
    h = hashlib.pbkdf2_hmac("sha256", sandi.encode(), bytes.fromhex(garam), 120000).hex()
    return f"pbkdf2_sha256$120000${garam}${h}"


def main():
    if os.path.exists(DB):
        os.remove(DB)
    rng = random.Random(2026)
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys = ON")
    with open(SKEMA, encoding="utf-8") as f:
        con.executescript(f.read())

    con.executemany("INSERT INTO unit VALUES (?,?,?)", UNITS)
    con.executemany("INSERT INTO parameter VALUES (?,?,?,?)", PARAMETER)
    con.executemany(
        "INSERT INTO keberlakuan VALUES (?,?,?)",
        [(k, p[0], int(berlaku(k, p[0]))) for k, _, _ in UNITS for p in PARAMETER],
    )

    # Nilai dasar per unit dan parameter
    dasar = {}
    for kode, _, kel in UNITS:
        for pid in (1, 2, 3):
            lo, hi = RENTANG[pid][kel]
            dasar[(kode, pid)] = rng.randint(lo, hi)
    dasar[("P03", 1)] = 10200  # unit kecil, supaya lonjakan jelas terlihat

    def musim(m):
        return 1 + 0.06 * math.sin(2 * math.pi * (int(m[5:]) - 1) / 12)

    nilai = {}
    for kode, _, _ in UNITS:
        for m in BULAN:
            for pid in (1, 2, 3):
                if berlaku(kode, pid):
                    nilai[(kode, pid, m)] = round(dasar[(kode, pid)] * musim(m) * rng.uniform(0.95, 1.05))
            if berlaku(kode, 4):
                gabung = nilai[(kode, 2, m)] + nilai[(kode, 3, m)]
                nilai[(kode, 4, m)] = round(0.8 * gabung * rng.uniform(0.95, 1.05))

    def rata(kode, pid, sebelum):
        v = [nilai[(kode, pid, m)] for m in BULAN if m < sebelum and (kode, pid, m) in nilai]
        return sum(v) / len(v)

    # Kasus khusus untuk penanda
    awal_koreksi = round(rata("H06", 3, "2026-07") * 5)           # nanti dikoreksi
    nilai_koreksi = round(rata("H06", 3, "2026-07") * 1.05)
    nilai[("H06", 3, "2026-07")] = nilai_koreksi
    nilai[("H02", 1, "2026-08")] = round(rata("H02", 1, "2026-08") * 3.2)  # diterima
    nilai[("P03", 1, OKT)] = 40380                                  # lebih dari 3 kali (terbuka)
    nilai[("H05", 2, OKT)] = round(rata("H05", 2, OKT) * 0.25)      # kurang dari sepertiga (terbuka)
    nilai[("R01", 4, OKT)] = 0                                      # nol (terbuka)

    # Oktober belum lengkap: H03, H08, P06, P05
    belum = {("H03", 1), ("H03", 2), ("H03", 3), ("H08", 1), ("P06", 1), ("P05", 2), ("P05", 3)}
    baris = []
    for (kode, pid, m), v in sorted(nilai.items()):
        if m == OKT and (kode, pid) in belum:
            continue
        if m == OKT:
            tgl = bulan_depan(m, rng.randint(1, 5))
        else:
            tgl = bulan_depan(m, rng.choice([1, 2, 3, 3, 4, 4, 5, 5, 5, 6, 7]))
        baris.append((kode, pid, m, float(v), tgl, tgl))
    con.executemany(
        "INSERT INTO isian (kode_unit,id_parameter,periode,nilai,tanggal_isi,tanggal_ubah) VALUES (?,?,?,?,?,?)",
        baris,
    )

    def id_isian(kode, pid, m):
        return con.execute(
            "SELECT id_isian FROM isian WHERE kode_unit=? AND id_parameter=? AND periode=?", (kode, pid, m)
        ).fetchone()[0]

    con.executemany(
        "INSERT INTO penanda (id_isian,jenis,nilai_awal,status,nilai_koreksi,tanggal_tinjau) VALUES (?,?,?,?,?,?)",
        [
            (id_isian("P03", 1, OKT), "Lebih dari 3 kali", 40380.0, "Terbuka", None, None),
            (id_isian("H05", 2, OKT), "Kurang dari sepertiga", float(nilai[("H05", 2, OKT)]), "Terbuka", None, None),
            (id_isian("R01", 4, OKT), "Nol", 0.0, "Terbuka", None, None),
            (id_isian("H02", 1, "2026-08"), "Lebih dari 3 kali", float(nilai[("H02", 1, "2026-08")]), "Diterima", None, "2026-09-04"),
            (id_isian("H06", 3, "2026-07"), "Lebih dari 3 kali", float(awal_koreksi), "Dikoreksi", float(nilai_koreksi), "2026-08-05"),
        ],
    )

    # Log pengingat untuk unit yang belum lengkap pada Oktober
    sisa = {"H03": "Listrik, Air Tanah, PDAM", "H08": "Listrik", "P06": "Listrik", "P05": "Air Tanah, PDAM"}
    tahap = [("Akhir Bulan", "2026-10-31"), ("Tanggal 3", "2026-11-03"), ("Tanggal 5", "2026-11-05"), ("Harian", "2026-11-06")]
    gagal = {("H03", "Tanggal 3"), ("H08", "Tanggal 5")}
    ping = []
    for kode, daftar in sisa.items():
        for nama, tgl in tahap:
            ping.append((kode, OKT, nama, tgl, daftar, "Aplikasi", "Terkirim"))
            ping.append((kode, OKT, nama, tgl, daftar, "Email", "Gagal" if (kode, nama) in gagal else "Terkirim"))
    con.executemany(
        "INSERT INTO pengingat (kode_unit,periode,tahap,tanggal,parameter_belum,saluran,status_kirim) VALUES (?,?,?,?,?,?,?)",
        ping,
    )

    # Akun demo (email dikosongkan, isi dengan alamat milik tim)
    akun = [(f"unit_{k.lower()}", hash_sandi(SANDI_DEMO), "Unit", k, None) for k, _, _ in UNITS]
    akun += [
        ("sustainability", hash_sandi(SANDI_DEMO), "Sustainability", None, None),
        ("manajemen", hash_sandi(SANDI_DEMO), "Manajemen", None, None),
    ]
    con.executemany("INSERT INTO pengguna (nama_pengguna,kata_sandi,peran,kode_unit,email) VALUES (?,?,?,?,?)", akun)

    con.commit()
    con.close()
    print("Selesai:", DB)


if __name__ == "__main__":
    main()
