"""PANDU (Pantau Data Utilitas). Jalankan:  streamlit run app.py"""
from datetime import date

import streamlit as st

import db
import logic
import views_isian

st.set_page_config(page_title="PANDU", layout="wide")

CSS = """
<style>
:root{--hijau:#1E5E45;--hijau2:#2C7656;--kanvas:#DCEDE3;--garis:#CFE3D8;--teks:#17342A;--teks2:#5B7A6B}
header[data-testid="stHeader"]{background:transparent}
.block-container{padding-top:1.2rem;max-width:1200px}
[data-testid="stSidebar"]{background:var(--hijau)}
[data-testid="stSidebar"] *{color:#E4F3EA}
[data-testid="stSidebar"] [data-testid="stRadio"] label{padding:6px 8px;border-radius:8px}
[data-testid="stSidebar"] .stButton button{background:#fff;color:var(--hijau);border-radius:16px;border:none;font-weight:500;width:100%}
[data-testid="stSidebar"] .stButton button p{color:var(--hijau)}
[data-testid="stSidebar"] input,[data-testid="stSidebar"] [data-baseweb="input"] input{color:#17342A!important;-webkit-text-fill-color:#17342A!important}
[data-testid="stSidebar"] [data-baseweb="input"],[data-testid="stSidebar"] [data-baseweb="base-input"]{background:#EAF3EE!important}
[data-testid="stSidebar"] [data-baseweb="input"] svg{fill:#17342A}
[data-testid="stSidebar"] label[data-baseweb="radio"]>div:first-child{display:none}
[data-testid="stSidebar"] label[data-baseweb="radio"]{width:100%;margin:2px 0}
[data-testid="stSidebar"] label[data-baseweb="radio"]:has(input:checked){background:var(--hijau2);font-weight:600}
[data-testid="stSidebar"] [data-testid="stRadioOption"]{width:100%;padding:7px 10px;border-radius:8px;margin:2px 0}
[data-testid="stSidebar"] [data-testid="stRadioOption"]>div>div:first-child{display:none}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"]{background:var(--hijau2)}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p{font-weight:600}
[data-testid="stSidebar"] [data-testid="stDateInputField"]{background:#EAF3EE!important;border-radius:8px}
[data-testid="stSidebar"] [data-testid="stDateInputField"] *{color:#17342A!important;-webkit-text-fill-color:#17342A!important}
.logo{font-weight:600;font-size:18px;line-height:1.1}
.logo small{display:block;font-weight:400;font-size:11px;color:#B8DCC7}
.ttl{font-size:20px;font-weight:600;color:var(--teks)}
.sub,.lbl{color:var(--teks2);font-size:12px}
.av{width:34px;height:34px;border-radius:50%;background:var(--hijau);color:#fff;display:flex;
    align-items:center;justify-content:center;font-weight:600;font-size:12px;margin-top:2px}
.kartu-judul{font-weight:600;margin:8px 0 6px;color:var(--teks)}
.chip{display:inline-block;border-radius:10px;padding:1px 9px;font-size:12px;font-weight:500}
.c-t{background:#CBE8D6;color:#14532D}.c-b{background:#E8EEEA;color:#4B6357}.c-l{background:#F6D9D0;color:#7A2E1B}
.banner{background:#FBEBC8;color:#6E4A00;border:1px solid #EBD79A;border-radius:10px;padding:8px 12px;margin:4px 0 10px}
div[data-testid="stForm"]{background:#fff;border:0.5px solid var(--garis);border-radius:12px;padding:12px}
button[kind="primaryFormSubmit"],button[kind="primary"]{background:var(--hijau);border-color:var(--hijau);border-radius:16px}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

MENU = {
    "Unit": ["Isian Bulanan", "Riwayat Pengingat"],
    "Sustainability": ["Status Kelengkapan", "Grafik", "Riwayat Pengingat"],
    "Manajemen": ["Status Kelengkapan", "Grafik"],
}


def halaman_masuk():
    _, tengah, _ = st.columns([1.2, 1, 1.2])
    with tengah:
        st.markdown("<div class='logo' style='color:#1E5E45;margin:60px 0 10px'>PANDU"
                    "<small style='color:#5B7A6B'>Pantau Data Utilitas</small></div>", unsafe_allow_html=True)
        with st.form("masuk"):
            nama = st.text_input("Nama Pengguna", placeholder="nama pengguna")
            sandi = st.text_input("Kata Sandi", type="password", placeholder="kata sandi")
            kirim = st.form_submit_button("Masuk", type="primary", use_container_width=True)
        st.caption("Akun contoh untuk demo lokal")
    if kirim:
        pengguna = db.masuk(nama, sandi)
        if pengguna:
            st.session_state["pengguna"] = pengguna
            st.session_state["halaman"] = MENU[pengguna["peran"]][0]
            st.rerun()
        else:
            tengah.error("Nama pengguna atau kata sandi salah")


def inisial(p: dict) -> str:
    return p["kode_unit"] if p["peran"] == "Unit" else {"Sustainability": "SU", "Manajemen": "MJ"}[p["peran"]]


def kerangka(p: dict):
    """Sidebar dan bilah atas. Mengembalikan (hari_ini, periode)."""
    with st.sidebar:
        st.markdown("<div class='logo'>PANDU<small>Pantau Data Utilitas</small></div>", unsafe_allow_html=True)
        st.write("")
        st.radio("Menu", MENU[p["peran"]], key="halaman", label_visibility="collapsed")
        st.write("")
        hari_ini = st.date_input("Tanggal Simulasi (Demo)", value=date(2026, 11, 6),
                                 key="tanggal_sim", format="DD/MM/YYYY")
        st.caption("Masuk Sebagai")
        st.write(db.nama_unit(p["kode_unit"]) if p["peran"] == "Unit" else p["peran"])
        if st.button("Keluar"):
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun()

    bawaan = logic.bulan_acuan_default(hari_ini)
    if st.session_state.get("_bawaan") != bawaan:
        st.session_state["_bawaan"] = bawaan
        st.session_state["periode"] = bawaan
    opsi = sorted(set(db.periode_tersedia()) | {bawaan}, reverse=True)

    kiri, tengah, kanan = st.columns([5, 2.2, 0.6])
    kiri.markdown(f"<div class='ttl'>{st.session_state['halaman']}</div>"
                  + (f"<div class='sub'>{db.nama_unit(p['kode_unit'])}</div>" if p["peran"] == "Unit" else ""),
                  unsafe_allow_html=True)
    periode = tengah.selectbox("Periode", opsi, key="periode", format_func=logic.nama_bulan,
                               label_visibility="collapsed")
    kanan.markdown(f"<div class='av'>{inisial(p)}</div>", unsafe_allow_html=True)
    return hari_ini, periode


def main():
    p = st.session_state.get("pengguna")
    if not p:
        halaman_masuk()
        return
    hari_ini, periode = kerangka(p)
    halaman = st.session_state["halaman"]
    if halaman == "Isian Bulanan":
        views_isian.render(p, periode, hari_ini)
    else:
        st.info("Layar ini dibuat pada tahap berikutnya")


main()
