"""Layar Isian Bulanan (peran Unit)."""
import streamlit as st

import db
import logic

KOLOM = [2.2, 1.5, 2.0, 0.8, 1.3]


def chip(teks: str) -> str:
    kelas = {"Terisi": "c-t", "Belum": "c-b", "Terlambat": "c-l"}.get(teks, "c-b")
    return f"<span class='chip {kelas}'>{teks}</span>"


def render(user: dict, periode: str, hari_ini):
    kode = user["kode_unit"]
    semua = db.parameter_unit(kode)
    berlaku = [p for p in semua if p["berlaku"]]
    if not berlaku:
        st.info("Tidak ada parameter yang berlaku untuk unit ini")
        return

    isian = db.isian_unit(kode, periode)
    sebelum = logic.bulan_sebelum(periode)
    isian_lalu = db.isian_unit(kode, sebelum)
    boleh_ubah = periode >= logic.bulan_acuan_default(hari_ini)
    batas = logic.tenggat(periode)

    if pesan := st.session_state.pop("pesan_isian", None):
        st.success(pesan)

    # Banner pengingat aktif
    kurang = [p["nama_parameter"] for p in berlaku if p["id_parameter"] not in isian]
    ping = db.pengingat_terakhir(kode, periode, hari_ini) if kurang else None
    if ping:
        daftar = ", ".join(n.lower() for n in kurang[:-1])
        daftar = f"{daftar}, dan {kurang[-1].lower()}" if daftar else kurang[0].lower()
        daftar = daftar.replace("pdam", "PDAM")
        tgl = logic.tgl_pendek(__import__("datetime").date.fromisoformat(ping["tanggal"]))
        teks = f"Pengingat {ping['tahap'].lower()} {tgl}: {daftar} belum diisi."
        if hari_ini > batas:
            teks += f" Batas isi {logic.tgl_pendek(batas)} sudah lewat."
        st.markdown(f"<div class='banner'>{teks}</div>", unsafe_allow_html=True)

    st.markdown(
        f"<div class='kartu-judul'>Data Utilitas<span class='chip c-b' style='float:right'>"
        f"Batas Isi {logic.tgl_panjang(batas)}</span></div>", unsafe_allow_html=True)
    if not boleh_ubah:
        st.caption("Periode ini hanya dapat dibaca. Hubungi Sustainability untuk koreksi.")

    masukan = {}
    with st.form(f"form_isian_{periode}", border=False):
        kep = st.columns(KOLOM)
        for k, t in zip(kep, ["Parameter", logic.nama_bulan(sebelum).split()[0],
                              logic.nama_bulan(periode).split()[0], "Satuan", "Status"]):
            k.markdown(f"<span class='lbl'>{t}</span>", unsafe_allow_html=True)

        def baris_air_bersih():
            k = st.columns(KOLOM)
            tanah, pdam = 2, 3
            lalu = (isian_lalu[tanah]["nilai"] + isian_lalu[pdam]["nilai"]
                    if tanah in isian_lalu and pdam in isian_lalu else None)
            kini = (isian[tanah]["nilai"] + isian[pdam]["nilai"]
                    if tanah in isian and pdam in isian else None)
            k[0].write("Air Bersih (Otomatis)")
            k[1].write(logic.fmt_angka(lalu) if lalu is not None else "-")
            k[2].markdown(f"<span class='lbl'>{logic.fmt_angka(kini) if kini is not None else 'otomatis'}</span>",
                          unsafe_allow_html=True)
            k[3].write("m³")
            k[4].markdown("<span class='lbl'>Air tanah + PDAM</span>", unsafe_allow_html=True)

        ada_bersih = {2, 3} <= {p["id_parameter"] for p in berlaku}
        for p in berlaku:
            pid = p["id_parameter"]
            k = st.columns(KOLOM)
            k[0].write(p["nama_parameter"])
            lalu = isian_lalu.get(pid)
            k[1].write(logic.fmt_angka(lalu["nilai"]) if lalu else "-")
            awal = isian[pid]["nilai"] if pid in isian else None
            masukan[pid] = k[2].number_input(
                p["nama_parameter"], min_value=0.0, value=awal, step=1.0, format="%g",
                placeholder="isi angka", key=f"nilai_{pid}_{periode}",
                label_visibility="collapsed", disabled=not boleh_ubah)
            k[3].write("kWh" if p["satuan"] == "kWh" else "m³")
            st_ = logic.status_isian(isian[pid]["tanggal_isi"] if pid in isian else None, periode, hari_ini)
            k[4].markdown(chip(st_), unsafe_allow_html=True)
            if pid == 3 and ada_bersih:
                baris_air_bersih()

        tb = [p["indikator"] for p in semua if not p["berlaku"]]
        tb = sorted(set(tb))
        if tb:
            st.caption(f"{' dan '.join(t.lower() for t in tb).capitalize()} tidak tampil karena tidak berlaku untuk unit ini.")
        kiri, kanan = st.columns([6, 1])
        kirim = kanan.form_submit_button("Simpan", type="primary", disabled=not boleh_ubah)

    if kirim:
        terisi = {pid: v for pid, v in masukan.items() if v is not None}
        if not terisi:
            st.warning("Isi angka pada minimal satu parameter")
            return
        try:
            for pid, v in terisi.items():
                db.simpan_isian(kode, pid, periode, float(v), hari_ini)
        except ValueError as e:
            st.error(str(e))
            return
        st.session_state["pesan_isian"] = "Data tersimpan"
        st.rerun()
