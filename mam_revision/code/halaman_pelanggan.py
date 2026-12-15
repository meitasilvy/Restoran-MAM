"""Halaman pelanggan: melihat menu dan mengirim pesanan take away."""
import secrets
from datetime import datetime

import streamlit as st

from models.pelanggan import Pelanggan
from models.pesanan import Pesanan
from models.meja import Meja
from models.menu import Makanan, Minuman
from models.pembayaran import PembayaranQRIS
from database.spreadsheet import (
    muat_menu_excel,
    muat_meja_excel,
    tambah_pesanan_masuk_excel,
    simpan_stok_menu_excel,
    simpan_transaksi_excel,
    buat_id_transaksi_berikutnya,
)


def format_rupiah(nilai):
    return f"Rp{nilai:,.0f}".replace(",", ".")


def simpan_transaksi_dan_stok(pesanan):
    """Simpan transaksi lunas dan perubahan stok ke workbook Excel."""
    stok_lama = {}
    daftar_menu = muat_menu_excel()
    menu_db = {
        str(menu.id_menu): menu
        for daftar in daftar_menu.values()
        for menu in daftar
    }
    for detail in pesanan.detail_pesanan:
        key = str(detail.menu.id_menu)
        if key not in stok_lama:
            stok_lama[key] = menu_db[key].stok

    berhasil = []
    try:
        for detail in pesanan.detail_pesanan:
            key = str(detail.menu.id_menu)
            # Stok objek pesanan sudah berkurang saat item dimasukkan.
            menu_asli = menu_db[key]
            if key not in berhasil:
                jumlah = sum(
                    d.jumlah for d in pesanan.detail_pesanan
                    if str(d.menu.id_menu) == key
                )
                if menu_asli.stok < jumlah:
                    raise ValueError(
                        f"Stok {menu_asli.nama} tidak cukup. Sisa stok: {menu_asli.stok}."
                    )
                simpan_stok_menu_excel(key, menu_asli.stok - jumlah)
                berhasil.append(key)
        # Pesanan yang dibangun kasir memakai menu dari Excel; sesuaikan objek
        # menu agar data transaksi tetap mencatat harga dan rincian yang benar.
        simpan_transaksi_excel(pesanan)
    except Exception:
        for key in berhasil:
            try:
                simpan_stok_menu_excel(key, stok_lama[key])
            except Exception:
                pass
        raise


def halaman_pelanggan():
    data = st.session_state.get("data_pelanggan") or {}
    if not data:
        st.error("Data pelanggan tidak ditemukan. Silakan mulai kembali.")
        return

    pelanggan = Pelanggan(
        data.get("id_pelanggan"), data.get("nama"), data.get("no_hp")
    )
    if "keranjang_takeaway" not in st.session_state:
        st.session_state.keranjang_takeaway = []

    st.sidebar.title("🍽️ Restoran MAM")
    st.sidebar.caption("HALAMAN PELANGGAN")
    st.sidebar.write(f"Halo, **{pelanggan.nama}**")
    st.sidebar.caption("Pemesanan Dine In dari meja pelanggan.")
    if st.sidebar.button("Keluar", use_container_width=True):
        from auth import logout_pelanggan
        logout_pelanggan()
        st.rerun()

    st.title("🍽️ Menu Restoran MAM")
    st.caption("Pelanggan yang makan di tempat dapat memesan langsung dari meja.")
    daftar_meja = muat_meja_excel()
    nomor_meja = st.selectbox(
        "Pilih nomor meja",
        [meja.nomor for meja in daftar_meja],
        format_func=lambda nomor: f"Meja {nomor}",
        key="pilihan_meja_dinein"
    )
    st.info("Mode Dine In: pesanan dikirim dari meja pelanggan. Tidak ada validasi status meja.")

    daftar = muat_menu_excel()
    menu_semua = daftar["Makanan"] + daftar["Minuman"]
    if not menu_semua:
        st.warning("Menu belum tersedia. Silakan hubungi kasir.")
        return

    tab_makanan, tab_minuman = st.tabs(["🍛 Makanan", "🥤 Minuman"])
    for tab, kategori in [(tab_makanan, "Makanan"), (tab_minuman, "Minuman")]:
        with tab:
            menu_kategori = daftar[kategori]
            if not menu_kategori:
                st.info(f"Belum ada menu {kategori.lower()}.")
            else:
                kolom = st.columns(2)
                for i, menu in enumerate(menu_kategori):
                    with kolom[i % 2]:
                        with st.container(border=True):
                            st.subheader(menu.nama)
                            st.write(f"**{format_rupiah(menu.harga)}**")
                            st.caption(f"Stok tersedia: {menu.stok}")
                            ukuran = None
                            pedas = None
                            if isinstance(menu, Minuman):
                                ukuran = st.selectbox(
                                    "Ukuran", ["S", "M", "L"], index=1,
                                    key=f"cust_size_{menu.id_menu}"
                                )
                                harga = menu.harga_ukuran(ukuran)
                                st.write(f"Harga ukuran {ukuran}: **{format_rupiah(harga)}**")
                            else:
                                pedas = st.selectbox(
                                    "Tingkat pedas", [0, 1, 2, 3],
                                    format_func=lambda x: "Tidak pedas" if x == 0 else f"Level {x}",
                                    key=f"cust_spicy_{menu.id_menu}"
                                )
                            jumlah = st.number_input(
                                "Jumlah", min_value=1, max_value=max(1, menu.stok),
                                value=1, key=f"cust_qty_{menu.id_menu}",
                                disabled=menu.stok <= 0
                            )
                            if st.button(
                                "Tambah ke Keranjang", key=f"cust_add_{menu.id_menu}",
                                type="primary", use_container_width=True,
                                disabled=menu.stok <= 0
                            ):
                                st.session_state.keranjang_takeaway.append({
                                    "id_menu": str(menu.id_menu),
                                    "nama": menu.nama,
                                    "kategori": kategori,
                                    "jumlah": int(jumlah),
                                    "ukuran": ukuran,
                                    "tingkat_pedas": pedas,
                                })
                                st.toast(f"{menu.nama} ditambahkan ke keranjang.")
                                st.rerun()

    st.divider()
    st.header("🛒 Keranjang dan Pembayaran")
    keranjang = st.session_state.keranjang_takeaway
    if not keranjang:
        st.info("Keranjang masih kosong. Silakan pilih menu terlebih dahulu.")
        return

    # Ambil harga terbaru dari Excel untuk menghitung total pesanan.
    menu_map = {str(m.id_menu): m for m in menu_semua}
    subtotal = 0
    rincian = []
    for item in keranjang:
        menu = menu_map.get(item["id_menu"])
        if menu is None:
            st.error(f"Menu {item['nama']} sudah tidak tersedia.")
            continue
        harga = menu.harga_ukuran(item["ukuran"]) if isinstance(menu, Minuman) else menu.harga
        jumlah = item["jumlah"]
        total_item = harga * jumlah
        subtotal += total_item
        rincian.append({**item, "harga": harga, "subtotal": total_item})
        st.write(f"**{item['nama']}** x{jumlah} — {format_rupiah(total_item)}")
        if isinstance(menu, Minuman):
            st.caption(f"Ukuran {item['ukuran']}")
        else:
            st.caption("Tidak pedas" if item["tingkat_pedas"] == 0 else f"Pedas level {item['tingkat_pedas']}")

    pajak = round(subtotal * 0.11)
    total = subtotal + pajak
    st.write(f"Subtotal: {format_rupiah(subtotal)}")
    st.write(f"Pajak 11%: {format_rupiah(pajak)}")
    st.subheader(f"Total: {format_rupiah(total)}")

    metode = st.radio(
        "Pilih metode pembayaran",
        ["QRIS", "Tunai (bayar langsung ke kasir)"],
        horizontal=False,
        key="metode_bayar_takeaway"
    )
    if metode == "QRIS":
        st.info("Pembayaran QRIS pada aplikasi ini disimulasikan otomatis lunas. Pesanan langsung masuk ke riwayat; kasir hanya perlu mencetak struk kitchen.")
    else:
        st.info("Silakan tunjukkan pesanan kepada kasir dan lakukan pembayaran tunai di kasir.")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Kosongkan Keranjang", use_container_width=True):
            st.session_state.keranjang_takeaway = []
            st.rerun()
    with col2:
        if st.button("Kirim Pesanan ke Kasir", type="primary", use_container_width=True):
            try:
                # Periksa ulang stok saat pesanan dikirim.
                daftar_terbaru = muat_menu_excel()
                terbaru = {
                    str(m.id_menu): m
                    for d in daftar_terbaru.values() for m in d
                }
                kebutuhan = {}
                for item in rincian:
                    kebutuhan[item["id_menu"]] = kebutuhan.get(item["id_menu"], 0) + item["jumlah"]
                for id_menu, jumlah in kebutuhan.items():
                    if id_menu not in terbaru or terbaru[id_menu].stok < jumlah:
                        raise ValueError(f"Stok {rincian[0]['nama']} tidak mencukupi. Silakan periksa keranjang.")

                id_pesanan = "TA-" + secrets.token_hex(4).upper()
                data_pesanan = {
                    "id": id_pesanan,
                    "tanggal": datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
                    "nama": pelanggan.nama,
                    "no_hp": pelanggan.no_hp or "",
                    "metode": "QRIS" if metode == "QRIS" else "Tunai",
                    "items": rincian,
                    "subtotal": subtotal,
                    "pajak": pajak,
                    "total": total,
                    "layanan": "Dine In",
                    "meja": str(nomor_meja),
                }

                if metode == "QRIS":
                    # QRIS simulasi dianggap lunas saat pesanan dikirim.
                    # Catat transaksi dan kurangi stok tepat satu kali.
                    daftar_menu = muat_menu_excel()
                    peta_menu = {
                        str(menu.id_menu): menu
                        for daftar in daftar_menu.values()
                        for menu in daftar
                    }
                    pelanggan_transaksi = Pelanggan(
                        "P-" + id_pesanan, pelanggan.nama, pelanggan.no_hp or None
                    )
                    id_transaksi = buat_id_transaksi_berikutnya()
                    meja_transaksi = Meja(int(nomor_meja), None)
                    pesanan = Pesanan(id_transaksi, pelanggan_transaksi, meja_transaksi)
                    for item in rincian:
                        menu = peta_menu.get(str(item["id_menu"]))
                        if menu is None:
                            raise ValueError(f"Menu {item.get('nama')} sudah tidak tersedia.")
                        if isinstance(menu, Minuman):
                            pesanan.tambah_item(menu, int(item["jumlah"]), ukuran=item.get("ukuran") or "M")
                        else:
                            pesanan.tambah_item(menu, int(item["jumlah"]), tingkat_pedas=int(item.get("tingkat_pedas") or 0))
                    pesanan.bayar(PembayaranQRIS(f"BYR-{id_transaksi}"))
                    simpan_transaksi_dan_stok(pesanan)
                    # Tetap tampilkan di antrean hanya untuk kebutuhan cetak kitchen.
                    data_pesanan["status"] = "Menunggu Cetak Kitchen"
                else:
                    data_pesanan["status"] = "Menunggu Kasir"

                tambah_pesanan_masuk_excel(data_pesanan)
                st.session_state.keranjang_takeaway = []
                if metode == "QRIS":
                    st.success(f"Pesanan {id_pesanan} berhasil dikirim. Pembayaran otomatis tercatat Lunas dan pesanan meja {nomor_meja} masuk antrean cetak kitchen.")
                else:
                    st.success(f"Pesanan {id_pesanan} berhasil dikirim. Silakan lakukan pembayaran tunai kepada kasir untuk pesanan meja {nomor_meja}.")
            except Exception as error:
                st.error(f"Pesanan gagal dikirim: {error}")
