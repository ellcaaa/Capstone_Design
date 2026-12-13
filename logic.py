"""Aturan bisnis PANDU yang tidak bergantung pada Streamlit (mudah diuji)."""
from datetime import date

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]


def nama_bulan(periode: str) -> str:
    """'2026-10' -> 'Oktober 2026'."""
    return f"{BULAN[int(periode[5:]) - 1]} {int(periode[:4])}"


def bulan_sebelum(periode: str) -> str:
    t, b = int(periode[:4]), int(periode[5:])
    t, b = (t - 1, 12) if b == 1 else (t, b - 1)
    return f"{t}-{b:02d}"


def bulan_acuan_default(hari_ini: date) -> str:
    """Periode bawaan: bulan sebelum bulan kalender saat ini."""
    return bulan_sebelum(f"{hari_ini.year}-{hari_ini.month:02d}")


def tenggat(periode: str) -> date:
    """Batas isi: tanggal 5 bulan berikutnya."""
    t, b = int(periode[:4]), int(periode[5:])
    t, b = (t + 1, 1) if b == 12 else (t, b + 1)
    return date(t, b, 5)


def tgl_pendek(d: date) -> str:
    return f"{d.day} {BULAN[d.month - 1]}"


def tgl_panjang(d: date) -> str:
    return f"{d.day} {BULAN[d.month - 1]} {d.year}"


def fmt_angka(x) -> str:
    """Titik ribuan, koma desimal: 412300 -> '412.300', 12.5 -> '12,5'."""
    if x is None:
        return ""
    if float(x).is_integer():
        return f"{int(x):,}".replace(",", ".")
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def cek_penanda(nilai: float, riwayat: list) -> list:
    """Jenis penanda untuk satu nilai bulanan.

    Aturan: nol; lebih dari 3 kali rata rata historis; kurang dari sepertiga rata rata historis.
    Dua aturan terakhir hanya berlaku bila riwayat minimal 3 bulan.
    """
    if nilai == 0:
        return ["Nol"]
    if len(riwayat) < 3:
        return []
    rata = sum(riwayat) / len(riwayat)
    if rata <= 0:
        return []
    if nilai > 3 * rata:
        return ["Lebih dari 3 kali"]
    if nilai < rata / 3:
        return ["Kurang dari sepertiga"]
    return []


def status_isian(tanggal_isi, periode: str, hari_ini: date) -> str:
    """Terisi, Terlambat, atau Belum untuk satu parameter berlaku."""
    batas = tenggat(periode)
    if tanggal_isi is not None:
        return "Terlambat" if date.fromisoformat(tanggal_isi) > batas else "Terisi"
    return "Terlambat" if hari_ini > batas else "Belum"
