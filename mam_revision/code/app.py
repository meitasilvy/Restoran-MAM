
import html
from datetime import datetime

import streamlit as st

from auth import (
    cek_login,
    cek_login_pelanggan,
    tampilkan_login,
    logout_admin,
)

from halaman_pelanggan import (
    halaman_pelanggan,
    simpan_transaksi_dan_stok,
)

from database.spreadsheet import (
    muat_menu_excel,
    muat_meja_excel,
    tambah_menu_excel,
    ubah_menu_excel,
    hapus_menu_excel,
    pulihkan_menu_excel,
    simpan_transaksi_excel,
    buat_id_transaksi_berikutnya,
    muat_riwayat_transaksi_excel,
    muat_detail_transaksi_excel,
    muat_ringkasan_dashboard_excel,
    muat_penjualan_harian_excel,
    simpan_status_meja_excel,
    simpan_stok_menu_excel,
    buat_backup_excel,
    pulihkan_backup_excel,
    muat_pesanan_masuk_excel,
    hapus_pesanan_masuk_excel,
)

from models.menu import Makanan, Minuman, StokHabisError
from models.pelanggan import Pelanggan
from models.meja import Meja
from models.pesanan import (
    Pesanan,
    PesananError,
    ItemTidakDitemukanError,
)
from models.pembayaran import (
    PembayaranTunai,
    PembayaranQRIS,
    PembayaranDebit,
    UangKurangError,
)


# =========================================================
# KONFIGURASI APLIKASI
# =========================================================

st.set_page_config(
    page_title="Restoran MAM",
    page_icon="🍽️",
    layout="wide",
)


# =========================================================
# MEMUAT CSS
# =========================================================

with open("assets/style.css", encoding="utf-8") as file:
    css = file.read()

st.markdown(
    f"<style>{css}</style>",
    unsafe_allow_html=True
)


# =========================================================
# PEMERIKSAAN HAK AKSES
# =========================================================

if cek_login_pelanggan():
    halaman_pelanggan()
    st.stop()

if not cek_login():
    tampilkan_login()
    st.stop()


# =========================================================
# FORMAT DATA
# =========================================================

LABEL_PEDAS = {
    0: "Tidak pedas",
    1: "Pedas level 1",
    2: "Pedas level 2",
    3: "Pedas level 3",
}

LABEL_UKURAN = {
    "S": "S (kecil)",
    "M": "M (sedang)",
    "L": "L (besar)",
}


def format_rupiah(nilai):
    return f"Rp{nilai:,.0f}".replace(",", ".")


def semua_menu():
    return (
        st.session_state.daftar_menu["Makanan"]
        + st.session_state.daftar_menu["Minuman"]
    )


def muat_ulang_menu():
    st.session_state.daftar_menu = muat_menu_excel()


def muat_daftar_meja():
    return muat_meja_excel()


def deskripsi_item(detail):
    nama = detail.menu.nama

    if isinstance(detail.menu, Minuman):
        return f"{nama} (Ukuran {detail.ukuran})"

    return (
        f"{nama} "
        f"({LABEL_PEDAS.get(detail.tingkat_pedas, '-')})"
    )


def tampilkan_notifikasi():
    if st.session_state.get("notif"):
        ikon, pesan = st.session_state.notif
        st.toast(pesan, icon=ikon)
        st.session_state.notif = None


# =========================================================
# INISIALISASI SESSION STATE ADMIN
# =========================================================

if "daftar_menu" not in st.session_state:
    st.session_state.daftar_menu = muat_menu_excel()

if "pesanan_aktif" not in st.session_state:
    st.session_state.pesanan_aktif = None

if "pesanan_selesai" not in st.session_state:
    st.session_state.pesanan_selesai = None

if "nomor_pelanggan" not in st.session_state:
    st.session_state.nomor_pelanggan = 1

if "nomor_pembayaran" not in st.session_state:
    st.session_state.nomor_pembayaran = 1

if "tanggal_pembayaran" not in st.session_state:
    st.session_state.tanggal_pembayaran = None

if "notif" not in st.session_state:
    st.session_state.notif = None

if "menu_dihapus" not in st.session_state:
    st.session_state.menu_dihapus = None

if "penghuni_meja" not in st.session_state:
    st.session_state.penghuni_meja = {}

if "uang_tunai" not in st.session_state:
    st.session_state.uang_tunai = 0


# =========================================================
# NAVIGASI ADMIN
# =========================================================

st.sidebar.title("🍽️ Restoran MAM")
peran_staf = st.session_state.get("peran_staf", "manager")
st.sidebar.caption("KASIR" if peran_staf == "kasir" else "MANAGER RESTAURANT")
st.sidebar.divider()

# Menu navigasi berdasarkan peran pengguna
if peran_staf == "manager":
    menu_navigasi = [
        "Dashboard",
        "Manajemen Menu",
        "Laporan & Riwayat"
    ]
else:
    menu_navigasi = [
        "Dashboard",
        "Kasir",
        "Manajemen Menu",
        "Laporan & Riwayat"
    ]

halaman = st.sidebar.radio(
    "MENU UTAMA",
    menu_navigasi,
    key=f"navigasi_{peran_staf}"
)

st.sidebar.divider()

st.sidebar.caption("Sistem Manajemen Restoran")

st.sidebar.button(
    "Keluar",
    use_container_width=True,
    on_click=logout_admin
)
# =========================================================
# STATUS MEJA
# =========================================================

def tampilkan_header(tahap):
    st.title("🍽️ Sistem Manajemen Restoran")

    st.caption(
        f"Tahap {tahap} dari 4 — Pemesanan dan Pembayaran"
    )

    tampilkan_notifikasi()


# =========================================================
# AKSI PESANAN
# =========================================================

def aksi_tambah(
    menu,
    kunci_jumlah,
    kunci_ukuran=None,
    kunci_pedas=None
):
    pesanan = st.session_state.pesanan_aktif
    jumlah = st.session_state[kunci_jumlah]

    if pesanan is None:
        st.session_state.notif = (
            "⚠️",
            "Tidak ada pesanan aktif."
        )
        return

    try:
        if kunci_ukuran:
            pesanan.tambah_item(
                menu,
                jumlah,
                ukuran=st.session_state[kunci_ukuran]
            )

        else:
            pesanan.tambah_item(
                menu,
                jumlah,
                tingkat_pedas=st.session_state[kunci_pedas]
            )

        st.session_state[kunci_jumlah] = 1

        st.session_state.notif = (
            "✅",
            f"{menu.nama} sebanyak {jumlah} berhasil ditambahkan."
        )

    except (
        ValueError,
        StokHabisError,
        PesananError
    ) as error:
        st.session_state.notif = (
            "⚠️",
            str(error)
        )


def aksi_hapus(menu):
    pesanan = st.session_state.pesanan_aktif

    if pesanan is None:
        return

    try:
        pesanan.hapus_item(menu)

        st.session_state.notif = (
            "🗑️",
            f"{menu.nama} dihapus dari keranjang."
        )

    except (
        ItemTidakDitemukanError,
        PesananError,
        ValueError
    ) as error:
        st.session_state.notif = (
            "⚠️",
            str(error)
        )


# =========================================================
# PEMBATALAN PESANAN ADMIN
# =========================================================

def aksi_batal():
    pesanan = st.session_state.pesanan_aktif

    if pesanan is None:
        return

    daftar_detail = pesanan.detail_pesanan

    if not daftar_detail:
        pesanan.batalkan()

        st.session_state.pesanan_aktif = None
        st.session_state.uang_tunai = 0

        st.session_state.notif = (
            "✅",
            "Pesanan dibatalkan. Meja tetap terisi sampai admin mengosongkannya."
        )
        return

    try:
        jumlah_per_menu = {}

        for detail in daftar_detail:
            id_menu = str(detail.menu.id_menu)

            if id_menu not in jumlah_per_menu:
                jumlah_per_menu[id_menu] = {
                    "jumlah": 0,
                    "menu": detail.menu,
                }

            jumlah_per_menu[id_menu]["jumlah"] += detail.jumlah

        menu_database = {}

        for daftar in muat_menu_excel().values():
            for menu in daftar:
                menu_database[str(menu.id_menu)] = menu

        stok_lama = {}
        stok_baru = {}

        for id_menu, data in jumlah_per_menu.items():
            menu_db = menu_database.get(id_menu)

            if menu_db is None:
                raise ValueError(
                    f"Menu {id_menu} tidak ditemukan."
                )

            stok_lama[id_menu] = menu_db.stok
            stok_baru[id_menu] = (
                menu_db.stok + data["jumlah"]
            )

        berhasil_disimpan = []

        try:
            for id_menu, stok in stok_baru.items():
                simpan_stok_menu_excel(
                    id_menu,
                    stok
                )

                berhasil_disimpan.append(id_menu)

        except Exception as error:
            for id_menu in reversed(berhasil_disimpan):
                try:
                    simpan_stok_menu_excel(
                        id_menu,
                        stok_lama[id_menu]
                    )
                except Exception:
                    st.error(
                        f"Pemulihan stok menu {id_menu} gagal."
                    )

            raise error

        pesanan.batalkan()

        st.session_state.pesanan_aktif = None
        st.session_state.uang_tunai = 0

        st.session_state.notif = (
            "✅",
            "Pesanan dibatalkan dan stok dikembalikan. "
            "Meja tetap terisi sampai admin mengosongkannya."
        )

        muat_ulang_menu()

    except Exception as error:
        st.session_state.notif = (
            "⚠️",
            f"Gagal membatalkan pesanan: {error}"
        )


def aksi_uang_pas(total):
    st.session_state.uang_tunai = int(total)


def aksi_pesanan_baru():
    st.session_state.pesanan_selesai = None
    st.session_state.tanggal_pembayaran = None
    st.session_state.uang_tunai = 0


# =========================================================
# DASHBOARD
# =========================================================

def halaman_dashboard():
    st.title("📊 Dashboard Restoran MAM")

    st.caption(
        f"Ringkasan aktivitas restoran "
        f"({datetime.now().strftime('%d-%m-%Y')})."
    )

    laporan = muat_ringkasan_dashboard_excel()
    daftar_harian = muat_penjualan_harian_excel()

    st.subheader("Ringkasan Penjualan Hari Ini")

    kolom = st.columns(4)

    kolom[0].metric(
        "Transaksi Hari Ini",
        laporan["jumlah_transaksi"]
    )

    kolom[1].metric(
        "Pendapatan Hari Ini",
        format_rupiah(laporan["total_pendapatan"])
    )

    kolom[2].metric(
        "Menu Terjual Hari Ini",
        laporan["total_menu_terjual"]
    )

    kolom[3].metric(
        "Rata-rata Transaksi",
        format_rupiah(laporan["rata_rata_transaksi"])
    )

    st.divider()

    st.subheader("🏆 Menu Terlaris Hari Ini")

    st.write(
        f"Menu paling banyak terjual hari ini: "
        f"**{laporan['menu_terlaris']}**"
    )

    st.divider()

    st.subheader("📈 Grafik Pendapatan Harian")

    if daftar_harian:
        data_grafik = [
            {
                "Tanggal": data["tanggal"],
                "Pendapatan": data["pendapatan"]
            }
            for data in daftar_harian
        ]

        st.line_chart(
            data_grafik,
            x="Tanggal",
            y="Pendapatan",
            x_label="Tanggal",
            y_label="Pendapatan (Rp)"
        )

    else:
        st.info("Belum ada data penjualan.")

    st.divider()



# =========================================================
# LAPORAN DAN RIWAYAT
# =========================================================

def halaman_laporan():
    st.title("📚 Laporan & Riwayat Transaksi")

    daftar_harian = muat_penjualan_harian_excel()
    daftar_transaksi = muat_riwayat_transaksi_excel()

    st.subheader("Detail Penjualan Harian")

    if daftar_harian:
        data_tabel = [
            {
                "Tanggal": data["tanggal"],
                "Jumlah Transaksi": data["jumlah_transaksi"],
                "Pendapatan": format_rupiah(data["pendapatan"])
            }
            for data in daftar_harian
        ]

        st.dataframe(
            data_tabel,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("Belum ada data penjualan.")

    st.divider()
    st.subheader("Riwayat Transaksi")

    if not daftar_transaksi:
        st.info("Belum ada transaksi yang tercatat.")
        return

    st.write(
        f"Jumlah transaksi: **{len(daftar_transaksi)}**"
    )

    data_riwayat = []

    for transaksi in daftar_transaksi:
        data_riwayat.append({
            "ID Transaksi": transaksi["id"],
            "Tanggal": transaksi["tanggal"],
            "Pelanggan": transaksi["pelanggan"],
            "Meja": transaksi["meja"],
            "Metode": transaksi["metode"].split("\n")[0],
            "Total": format_rupiah(transaksi["total"])
        })

    st.dataframe(
        data_riwayat,
        use_container_width=True,
        hide_index=True
    )

    pilihan = st.selectbox(
        "Pilih transaksi untuk melihat detail",
        daftar_transaksi,
        index=None,
        placeholder="Pilih transaksi...",
        format_func=lambda data: (
            f"{data['id']} | {data['tanggal']} | "
            f"{data['pelanggan']} | "
            f"{format_rupiah(data['total'])}"
        )
    )

    if pilihan is None:
        return

    st.divider()
    st.subheader("Informasi Transaksi")

    kiri, kanan = st.columns(2)

    with kiri:
        st.write(f"**ID Transaksi:** {pilihan['id']}")
        st.write(f"**Tanggal:** {pilihan['tanggal']}")
        st.write(f"**Pelanggan:** {pilihan['pelanggan']}")

        if pilihan["no_hp"]:
            st.write(f"**Nomor HP:** {pilihan['no_hp']}")

    with kanan:
        st.write(f"**Nomor Meja:** {pilihan['meja']}")
        st.write("**Metode Pembayaran:**")
        st.text(pilihan["metode"])

    st.divider()
    st.subheader("Rincian Menu")

    detail_transaksi = muat_detail_transaksi_excel(
        pilihan["id"]
    )

    if detail_transaksi:
        tabel_detail = []

        for detail in detail_transaksi:
            nama = detail["nama_menu"]

            if detail["ukuran"]:
                nama += f" (Ukuran {detail['ukuran']})"

            elif detail["tingkat_pedas"] != "":
                nama += (
                    f" ({LABEL_PEDAS.get(detail['tingkat_pedas'], '-')})"
                )

            tabel_detail.append({
                "Menu": nama,
                "Jumlah": detail["jumlah"],
                "Harga": format_rupiah(detail["harga"]),
                "Subtotal": format_rupiah(detail["subtotal"])
            })

        st.dataframe(
            tabel_detail,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("Rincian menu belum tersedia.")

    st.divider()

    kiri, kanan = st.columns([3, 2])

    with kiri:
        st.write("Subtotal")
        st.write("Pajak")
        st.markdown("**Total Bayar**")

    with kanan:
        st.write(format_rupiah(pilihan["subtotal"]))
        st.write(format_rupiah(pilihan["pajak"]))
        st.markdown(
            f"**{format_rupiah(pilihan['total'])}**"
        )


# =========================================================
# MANAJEMEN MENU
# =========================================================

def halaman_manajemen_menu():
    st.title("📋 Manajemen Menu")
    st.caption("Kelola daftar menu Restoran MAM.")

    tampilkan_notifikasi()

    daftar = semua_menu()

    # Kasir hanya dapat melihat daftar menu. Seluruh perubahan data
    # (tambah, edit, dan hapus) hanya boleh dilakukan Manager Restaurant.
    if st.session_state.get("peran_staf") == "kasir":
        st.info("Mode kasir: daftar menu hanya dapat dilihat. Hubungi Manager Restaurant untuk mengubah data menu.")
        pencarian = st.text_input(
            "Cari menu",
            placeholder="Masukkan nama atau ID menu...",
            key="cari_menu_kasir"
        )
        kategori_filter = st.selectbox(
            "Filter kategori",
            ["Semua", "Makanan", "Minuman"],
            key="filter_kategori_kasir"
        )
        hasil_filter = []
        for menu in daftar:
            cocok_pencarian = (
                pencarian.lower() in menu.nama.lower()
                or pencarian.lower() in str(menu.id_menu).lower()
            )
            cocok_kategori = (
                kategori_filter == "Semua"
                or (kategori_filter == "Makanan" and isinstance(menu, Makanan))
                or (kategori_filter == "Minuman" and isinstance(menu, Minuman))
            )
            if cocok_pencarian and cocok_kategori:
                hasil_filter.append(menu)

        if hasil_filter:
            st.dataframe([
                {
                    "ID Menu": menu.id_menu,
                    "Nama Menu": menu.nama,
                    "Kategori": "Makanan" if isinstance(menu, Makanan) else "Minuman",
                    "Harga": format_rupiah(menu.harga),
                    "Stok": menu.stok,
                    "Status": "Habis" if menu.stok <= 0 else "Tersedia",
                }
                for menu in hasil_filter
            ], use_container_width=True, hide_index=True)
        else:
            st.info("Menu tidak ditemukan.")
        return

    tab_daftar, tab_tambah, tab_edit, tab_hapus = st.tabs([
        "Daftar Menu",
        "Tambah Menu",
        "Edit Menu",
        "Hapus Menu"
    ])

    with tab_daftar:
        st.subheader("Daftar Menu")

        pencarian = st.text_input(
            "Cari menu",
            placeholder="Masukkan nama atau ID menu..."
        )

        kategori_filter = st.selectbox(
            "Filter kategori",
            ["Semua", "Makanan", "Minuman"]
        )

        hasil_filter = []

        for menu in daftar:
            cocok_pencarian = (
                pencarian.lower() in menu.nama.lower()
                or pencarian.lower() in str(menu.id_menu).lower()
            )

            cocok_kategori = (
                kategori_filter == "Semua"
                or (
                    kategori_filter == "Makanan"
                    and isinstance(menu, Makanan)
                )
                or (
                    kategori_filter == "Minuman"
                    and isinstance(menu, Minuman)
                )
            )

            if cocok_pencarian and cocok_kategori:
                hasil_filter.append(menu)

        if hasil_filter:
            tabel_menu = []

            for menu in hasil_filter:
                tabel_menu.append({
                    "ID Menu": menu.id_menu,
                    "Nama Menu": menu.nama,
                    "Kategori": (
                        "Makanan"
                        if isinstance(menu, Makanan)
                        else "Minuman"
                    ),
                    "Harga": format_rupiah(menu.harga),
                    "Stok": menu.stok,
                    "Status": (
                        "Habis" if menu.stok <= 0 else "Tersedia"
                    )
                })

            st.dataframe(
                tabel_menu,
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info("Menu tidak ditemukan.")

    with tab_tambah:
        st.subheader("Tambah Menu Baru")

        with st.form("form_tambah_menu"):
            id_menu = st.text_input("ID Menu")
            nama = st.text_input("Nama Menu")

            kategori = st.selectbox(
                "Kategori",
                ["Makanan", "Minuman"]
            )

            harga = st.number_input(
                "Harga",
                min_value=0,
                step=1000
            )

            stok = st.number_input(
                "Stok",
                min_value=0,
                step=1
            )

            deskripsi = st.text_area("Deskripsi")

            simpan = st.form_submit_button(
                "Simpan Menu",
                type="primary"
            )

        if simpan:
            id_menu = id_menu.strip().upper()
            nama = nama.strip()

            if not id_menu or not nama:
                st.error("ID dan nama menu harus diisi.")

            elif harga <= 0:
                st.error("Harga harus lebih dari 0.")

            elif any(
                str(menu.id_menu).upper() == id_menu
                for menu in semua_menu()
            ):
                st.error("ID menu sudah digunakan.")

            else:
                try:
                    tambah_menu_excel(
                        id_menu,
                        nama,
                        kategori,
                        int(harga),
                        int(stok),
                        deskripsi.strip()
                    )

                    muat_ulang_menu()

                    st.success("Menu berhasil ditambahkan.")
                    st.rerun()

                except Exception as error:
                    st.error(
                        f"Gagal menambahkan menu: {error}"
                    )

    with tab_edit:
        st.subheader("Edit Menu")

        if daftar:
            pilihan = st.selectbox(
                "Pilih menu",
                daftar,
                format_func=lambda menu: (
                    f"{menu.id_menu} - {menu.nama}"
                ),
                key="menu_edit"
            )

            with st.form("form_edit_menu"):
                nama_baru = st.text_input(
                    "Nama Menu",
                    value=pilihan.nama
                )

                kategori_baru = st.selectbox(
                    "Kategori",
                    ["Makanan", "Minuman"],
                    index=(
                        0 if isinstance(pilihan, Makanan) else 1
                    )
                )

                harga_baru = st.number_input(
                    "Harga",
                    min_value=1,
                    value=int(pilihan.harga),
                    step=1000
                )

                stok_baru = st.number_input(
                    "Stok",
                    min_value=0,
                    value=int(pilihan.stok),
                    step=1
                )

                simpan_edit = st.form_submit_button(
                    "Simpan Perubahan",
                    type="primary"
                )

            if simpan_edit:
                if not nama_baru.strip():
                    st.error("Nama menu harus diisi.")

                else:
                    try:
                        ubah_menu_excel(
                            pilihan.id_menu,
                            nama_baru.strip(),
                            kategori_baru,
                            int(harga_baru),
                            int(stok_baru)
                        )

                        muat_ulang_menu()

                        st.success("Menu berhasil diperbarui.")
                        st.rerun()

                    except Exception as error:
                        st.error(
                            f"Gagal mengubah menu: {error}"
                        )

        else:
            st.info("Belum ada menu.")

    with tab_hapus:
        st.subheader("Hapus Menu")

        if daftar:
            pilihan_hapus = st.selectbox(
                "Pilih menu yang akan dihapus",
                daftar,
                format_func=lambda menu: (
                    f"{menu.id_menu} - {menu.nama}"
                ),
                key="menu_hapus"
            )

            if st.button(
                "Hapus Menu",
                type="primary",
                use_container_width=True
            ):
                try:
                    nomor_baris, data_menu = hapus_menu_excel(
                        pilihan_hapus.id_menu
                    )

                    st.session_state.menu_dihapus = (
                        nomor_baris,
                        data_menu
                    )

                    muat_ulang_menu()

                    st.success("Menu berhasil dihapus.")
                    st.rerun()

                except Exception as error:
                    st.error(
                        f"Gagal menghapus menu: {error}"
                    )

        else:
            st.info("Belum ada menu.")

        if st.session_state.menu_dihapus:
            st.warning(
                "Menu terakhir dihapus masih bisa dipulihkan."
            )

            if st.button(
                "↩️ Urungkan Penghapusan",
                use_container_width=True
            ):
                try:
                    nomor_baris, data_menu = (
                        st.session_state.menu_dihapus
                    )

                    pulihkan_menu_excel(
                        nomor_baris,
                        data_menu
                    )

                    st.session_state.menu_dihapus = None
                    muat_ulang_menu()

                    st.success("Menu berhasil dipulihkan.")
                    st.rerun()

                except Exception as error:
                    st.error(
                        f"Gagal memulihkan menu: {error}"
                    )

    st.divider()
    st.subheader("🗄️ Backup dan Pemulihan Database")

    st.write(
        "Buat salinan database Excel atau pulihkan database "
        "menggunakan file backup sebelumnya."
    )

    backup = buat_backup_excel()

    st.download_button(
        "⬇️ Download Backup Database",
        data=backup,
        file_name=(
            f"backup_restoran_mam_"
            f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        ),
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        use_container_width=True
    )

    st.divider()
    st.write("**Pemulihan Database**")

    file_backup = st.file_uploader(
        "Pilih file backup Excel",
        type=["xlsx"],
        key="file_backup"
    )

    if file_backup is not None:
        st.warning(
            "Pemulihan akan mengganti database saat ini "
            "dengan isi file backup yang dipilih."
        )

        konfirmasi = st.checkbox(
            "Saya memahami bahwa data database saat ini akan diganti."
        )

        if st.button(
            "Pulihkan Database",
            type="primary",
            disabled=not konfirmasi,
            use_container_width=True
        ):
            try:
                pulihkan_backup_excel(
                    file_backup.getvalue()
                )

                muat_ulang_menu()

                st.session_state.pesanan_aktif = None
                st.session_state.pesanan_selesai = None
                st.session_state.penghuni_meja = {}

                st.success("Database berhasil dipulihkan.")
                st.rerun()

            except Exception as error:
                st.error(
                    f"Gagal memulihkan database: {error}"
                )


# =========================================================
# MEMULAI PESANAN KASIR
# =========================================================

def halaman_mulai():
    tampilkan_header(1)

    kiri, kanan = st.columns(
        [3, 2],
        gap="large"
    )

    with kiri:
        with st.container(border=True):
            st.subheader("Data Pelanggan")

            nama = st.text_input(
                "Nama pelanggan",
                placeholder="Contoh: Budi"
            )

            no_hp = st.text_input(
                "Nomor HP (Opsional)",
                placeholder="08xxxxxxxxxx"
            )

            kolom1, kolom2 = st.columns([1, 2])

            with kolom1:
                jumlah_tamu = st.number_input(
                    "Jumlah pengunjung",
                    min_value=1,
                    max_value=20,
                    value=1
                )

            st.info("Jenis layanan: Take Away. Pesanan ini tidak menggunakan nomor meja.")
            meja_pilihan = None
            mulai = st.button(
                "Mulai Pesanan Take Away",
                type="primary",
                use_container_width=True
            )

        if mulai:
            if not nama.strip():
                st.error("Nama pelanggan harus diisi.")

            elif no_hp and (
                not no_hp.isdigit()
                or not no_hp.startswith("08")
            ):
                st.error(
                    "Jika diisi, nomor HP harus berupa angka "
                    "dan diawali 08."
                )

            else:
                try:
                    # Pesanan Take Away dibuat kasir tanpa memilih atau memvalidasi meja.
                    meja_terbaru = None

                    pelanggan = Pelanggan(
                        f"P{st.session_state.nomor_pelanggan:03d}",
                        nama.strip(),
                        no_hp.strip() or None
                    )

                    pesanan = Pesanan(
                        buat_id_transaksi_berikutnya(),
                        pelanggan,
                        meja_terbaru
                    )

                    st.session_state.pesanan_aktif = pesanan

                    st.session_state.nomor_pelanggan += 1

                    st.rerun()

                except Exception as error:
                    st.error(str(error))

    with kanan:
        with st.container(border=True):
            st.subheader("Daftar Menu")

            for menu in semua_menu():
                status = (
                    "Stok habis"
                    if menu.stok <= 0
                    else f"Stok {menu.stok}"
                )

                st.write(
                    f"**{menu.nama}** — "
                    f"{format_rupiah(menu.harga)}"
                )

                st.caption(status)


# =========================================================
# KARTU MENU
# =========================================================

def kartu_menu(menu):
    adalah_minuman = isinstance(menu, Minuman)

    kunci_jumlah = f"jumlah_{menu.id_menu}"
    kunci_ukuran = f"ukuran_{menu.id_menu}"
    kunci_pedas = f"pedas_{menu.id_menu}"

    habis = menu.stok <= 0

    with st.container(border=True):
        st.write(f"**{menu.nama}**")

        if adalah_minuman:
            ukuran = st.selectbox(
                "Ukuran",
                ["S", "M", "L"],
                index=1,
                key=kunci_ukuran,
                format_func=LABEL_UKURAN.get,
                disabled=habis
            )

            harga = menu.harga_ukuran(ukuran)

        else:
            st.selectbox(
                "Tingkat pedas",
                [0, 1, 2, 3],
                key=kunci_pedas,
                format_func=LABEL_PEDAS.get,
                disabled=habis
            )

            harga = menu.hitung_harga()

        st.write(
            f"Harga: **{format_rupiah(harga)}**"
        )

        if habis:
            st.error("Stok habis")
        else:
            st.caption(
                f"Stok tersedia: {menu.stok}"
            )

        st.number_input(
            "Jumlah",
            min_value=1,
            max_value=max(menu.stok, 1),
            value=1,
            key=kunci_jumlah,
            disabled=habis
        )

        st.button(
            "Tambah ke Keranjang",
            key=f"tambah_{menu.id_menu}",
            type="primary",
            use_container_width=True,
            disabled=habis,
            on_click=aksi_tambah,
            args=(menu, kunci_jumlah),
            kwargs=(
                {"kunci_ukuran": kunci_ukuran}
                if adalah_minuman
                else {"kunci_pedas": kunci_pedas}
            )
        )


# =========================================================
# KERANJANG PESANAN
# =========================================================

def panel_keranjang(pesanan):
    with st.container(border=True):
        st.subheader("🛒 Keranjang")

        daftar_detail = pesanan.detail_pesanan

        if not daftar_detail:
            st.info(
                "Keranjang masih kosong. "
                "Silakan pilih menu terlebih dahulu."
            )
            return

        for indeks, detail in enumerate(daftar_detail):
            kolom1, kolom2 = st.columns(
                [3, 1],
                vertical_alignment="center"
            )

            with kolom1:
                st.write(
                    f"**{deskripsi_item(detail)}** "
                    f"x{detail.jumlah}"
                )

                st.caption(
                    format_rupiah(detail.get_total())
                )

            with kolom2:
                st.button(
                    "Hapus",
                    key=f"hapus_item_{indeks}",
                    on_click=aksi_hapus,
                    args=(detail.menu,),
                    use_container_width=True
                )

        st.divider()

        st.write(
            f"Subtotal: "
            f"{format_rupiah(pesanan.hitung_subtotal())}"
        )

        st.write(
            f"Pajak 11%: "
            f"{format_rupiah(pesanan.hitung_pajak())}"
        )

        st.markdown(
            f"### Total: "
            f"{format_rupiah(pesanan.hitung_total())}"
        )


# =========================================================
# PEMBAYARAN ADMIN
# =========================================================

def panel_pembayaran(pesanan):
    total = pesanan.hitung_total()

    with st.container(border=True):
        st.subheader("💳 Pembayaran")

        metode = st.radio(
            "Metode pembayaran",
            ["Tunai", "QRIS", "Debit"],
            horizontal=True
        )

        nominal = None
        provider = "QRIS"
        bank = None
        nomor_kartu = None

        if metode == "Tunai":
            nominal = st.number_input(
                "Uang diterima (Rp)",
                min_value=0,
                step=5000,
                key="uang_tunai"
            )

            st.button(
                "Uang Pas",
                on_click=aksi_uang_pas,
                args=(total,)
            )

            if nominal >= total:
                st.success(
                    f"Kembalian: "
                    f"{format_rupiah(nominal - total)}"
                )

            elif nominal > 0:
                st.warning(
                    f"Uang kurang: "
                    f"{format_rupiah(total - nominal)}"
                )

        elif metode == "QRIS":
            provider = st.selectbox(
                "Provider",
                ["QRIS", "DANA", "GoPay", "OVO"]
            )

            st.info(
                "Pembayaran QRIS masih berupa simulasi."
            )

        else:
            bank = st.selectbox(
                "Bank",
                ["BCA", "BRI", "BNI", "Mandiri", "BSI"]
            )

            isi_nomor = st.checkbox(
                "Masukkan nomor kartu (opsional)"
            )

            if isi_nomor:
                nomor_kartu = st.text_input(
                    "Nomor kartu",
                    max_chars=19,
                    placeholder="12-19 digit angka"
                ).strip() or None

            st.info(
                "Pembayaran debit masih berupa simulasi."
            )

        bayar = st.button(
            f"Bayar {format_rupiah(total)}",
            type="primary",
            use_container_width=True
        )

    if bayar:
        id_bayar = (
            f"B{st.session_state.nomor_pembayaran:03d}"
        )

        try:
            if metode == "Tunai":
                pembayaran = PembayaranTunai(id_bayar)

            elif metode == "QRIS":
                pembayaran = PembayaranQRIS(
                    id_bayar,
                    provider
                )

            else:
                pembayaran = PembayaranDebit(
                    id_bayar,
                    nomor_kartu=nomor_kartu,
                    bank=bank
                )

            kembalian = pesanan.bayar(
                pembayaran,
                nominal
            )

        except (
            ValueError,
            UangKurangError,
            PesananError
        ) as error:
            st.error(str(error))
            return

        try:
            simpan_transaksi_dan_stok(pesanan)

        except Exception as error:
            try:
                pesanan.batalkan_pembayaran_gagal()
            except Exception as error_pemulihan:
                st.error(
                    f"Gagal menyimpan transaksi: {error}. "
                    f"Status pembayaran juga gagal dipulihkan: "
                    f"{error_pemulihan}"
                )
                return

            st.error(
                f"Gagal menyimpan transaksi: {error}. "
                "Pesanan dikembalikan ke status Belum Dibayar."
            )
            return

        st.session_state.tanggal_pembayaran = datetime.now()
        st.session_state.nomor_pembayaran += 1

        st.session_state.pesanan_selesai = (
            pesanan,
            kembalian
        )

        st.session_state.pesanan_aktif = None

        try:
            muat_ulang_menu()
        except Exception as error:
            st.warning(
                f"Transaksi tersimpan, tetapi menu gagal dimuat ulang: {error}"
            )

        st.rerun()


# =========================================================
# HALAMAN PEMESANAN KASIR
# =========================================================

def halaman_pesan(pesanan):
    tampilkan_header(
        3 if pesanan.detail_pesanan else 2
    )

    kiri, kanan = st.columns(
        [3, 2],
        gap="large"
    )

    with kiri:
        st.info(
            f"Pelanggan: **{pesanan.pelanggan.nama}** | "
            f"Layanan: **Take Away**"
        )

        if pesanan.pelanggan.no_hp:
            st.caption(
                f"Nomor HP: {pesanan.pelanggan.no_hp}"
            )

        tab_makanan, tab_minuman = st.tabs([
            "🍛 Makanan",
            "🥤 Minuman"
        ])

        with tab_makanan:
            menu_makanan = (
                st.session_state.daftar_menu["Makanan"]
            )

            if menu_makanan:
                kolom = st.columns(2)

                for indeks, menu in enumerate(menu_makanan):
                    with kolom[indeks % 2]:
                        kartu_menu(menu)

            else:
                st.info("Belum ada menu makanan.")

        with tab_minuman:
            menu_minuman = (
                st.session_state.daftar_menu["Minuman"]
            )

            if menu_minuman:
                kolom = st.columns(2)

                for indeks, menu in enumerate(menu_minuman):
                    with kolom[indeks % 2]:
                        kartu_menu(menu)

            else:
                st.info("Belum ada menu minuman.")

    with kanan:
        panel_keranjang(pesanan)

        if pesanan.detail_pesanan:
            panel_pembayaran(pesanan)

        st.button(
            "Batalkan Pesanan",
            on_click=aksi_batal,
            use_container_width=True
        )


# =========================================================
# STRUK PEMBAYARAN ADMIN
# =========================================================

def buat_html_struk(pesanan, kembalian, tanggal):
    daftar_item = ""

    for detail in pesanan.detail_pesanan:
        daftar_item += f"""
        <tr>
            <td>{html.escape(deskripsi_item(detail))}</td>
            <td>{detail.jumlah}</td>
            <td>{format_rupiah(detail.get_total())}</td>
        </tr>
        """

    nomor_hp = (
        html.escape(pesanan.pelanggan.no_hp)
        if pesanan.pelanggan.no_hp
        else "-"
    )

    informasi_pembayaran = html.escape(
        pesanan.pembayaran.info()
    ).replace("\n", "<br>")

    informasi_kembalian = ""

    if kembalian is not None and kembalian > 0:
        informasi_kembalian = (
            f"<p><b>Kembalian:</b> "
            f"{format_rupiah(kembalian)}</p>"
        )

    return f"""
    <!DOCTYPE html>
    <html lang="id">
    <head>
        <meta charset="UTF-8">
        <title>Struk Restoran MAM</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                max-width: 650px;
                margin: 30px auto;
                padding: 20px;
                color: #222;
            }}
            h2, .tengah {{
                text-align: center;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 15px;
            }}
            th, td {{
                border-bottom: 1px solid #ddd;
                padding: 9px 5px;
                text-align: left;
            }}
            .total {{
                font-size: 20px;
                font-weight: bold;
            }}
            .garis {{
                border-top: 1px dashed #777;
                margin: 15px 0;
            }}
            button {{
                padding: 10px 18px;
                cursor: pointer;
            }}
            @media print {{
                button {{
                    display: none;
                }}
                body {{
                    margin: 0 auto;
                }}
            }}
        </style>
    </head>
    <body>
        <div class="tengah">
            <h2>RESTORAN MAM</h2>
            <p>Struk Pembayaran</p>
        </div>

        <div class="garis"></div>

        <p><b>ID Transaksi:</b> {html.escape(str(pesanan.id_pesanan))}</p>
        <p><b>Tanggal:</b> {tanggal.strftime('%d-%m-%Y')}</p>
        <p><b>Waktu:</b> {tanggal.strftime('%H:%M:%S')}</p>
        <p><b>Pelanggan:</b> {html.escape(pesanan.pelanggan.nama)}</p>
        <p><b>Nomor HP:</b> {nomor_hp}</p>
        <p><b>Layanan:</b> Take Away</p>

        <div class="garis"></div>

        <h3>Rincian Pesanan</h3>

        <table>
            <thead>
                <tr>
                    <th>Menu</th>
                    <th>Jumlah</th>
                    <th>Subtotal</th>
                </tr>
            </thead>
            <tbody>
                {daftar_item}
            </tbody>
        </table>

        <div class="garis"></div>

        <p>Subtotal: {format_rupiah(pesanan.hitung_subtotal())}</p>
        <p>Pajak 11%: {format_rupiah(pesanan.hitung_pajak())}</p>
        <p class="total">Total: {format_rupiah(pesanan.hitung_total())}</p>

        <div class="garis"></div>

        <h3>Informasi Pembayaran</h3>
        <p>{informasi_pembayaran}</p>
        {informasi_kembalian}

        <p><b>Status:</b> {html.escape(pesanan.status)}</p>

        <div class="garis"></div>

        <div class="tengah">
            <p>Terima kasih telah berkunjung.</p>
            <button onclick="window.print()">Cetak Struk</button>
        </div>
    </body>
    </html>
    """


def halaman_struk():
    tampilkan_header(4)

    pesanan, kembalian = st.session_state.pesanan_selesai
    tanggal = st.session_state.tanggal_pembayaran

    if tanggal is None:
        tanggal = datetime.now()

    _, tengah, _ = st.columns([1, 2, 1])

    with tengah:
        with st.container(border=True):
            st.success("Pembayaran berhasil!")
            st.title("🧾 Struk Pembayaran")
            st.caption("RESTORAN MAM")

            st.divider()

            st.write(
                f"**ID Transaksi:** {pesanan.id_pesanan}"
            )

            st.write(
                f"**Tanggal:** {tanggal.strftime('%d-%m-%Y')}"
            )

            st.write(
                f"**Waktu:** {tanggal.strftime('%H:%M:%S')}"
            )

            st.write(
                f"**Pelanggan:** {pesanan.pelanggan.nama}"
            )

            if pesanan.pelanggan.no_hp:
                st.write(
                    f"**Nomor HP:** {pesanan.pelanggan.no_hp}"
                )

            st.write(
                f"**Layanan:** Take Away"
            )

            st.divider()
            st.subheader("Rincian Pesanan")

            for detail in pesanan.detail_pesanan:
                kolom1, kolom2 = st.columns([3, 2])

                with kolom1:
                    st.write(
                        f"**{deskripsi_item(detail)}** "
                        f"x{detail.jumlah}"
                    )

                with kolom2:
                    st.write(
                        format_rupiah(detail.get_total())
                    )

            st.divider()

            st.write(
                f"Subtotal: "
                f"{format_rupiah(pesanan.hitung_subtotal())}"
            )

            st.write(
                f"Pajak 11%: "
                f"{format_rupiah(pesanan.hitung_pajak())}"
            )

            st.markdown(
                f"### Total: "
                f"{format_rupiah(pesanan.hitung_total())}"
            )

            st.divider()
            st.subheader("Informasi Pembayaran")
            st.text(pesanan.pembayaran.info())

            if kembalian is not None and kembalian > 0:
                st.write(
                    f"**Kembalian:** "
                    f"{format_rupiah(kembalian)}"
                )

            st.caption(
                f"Status: {pesanan.status}"
            )

            html_struk = buat_html_struk(
                pesanan,
                kembalian,
                tanggal
            )

            st.download_button(
                "⬇️ Download Struk untuk Dicetak",
                data=html_struk,
                file_name=f"struk_{pesanan.id_pesanan}.html",
                mime="text/html",
                use_container_width=True
            )

            st.caption(
                "Buka file HTML yang diunduh, lalu tekan "
                "tombol Cetak Struk."
            )

            st.divider()

            st.button(
                "Buat Pesanan Baru",
                type="primary",
                use_container_width=True,
                on_click=aksi_pesanan_baru
            )


# =========================================================
# KASIR: PESANAN TAKE AWAY DARI PELANGGAN
# =========================================================

def halaman_kasir_pesanan_masuk():
    st.title("🧾 Kasir — Antrean Pesanan")
    st.caption("Pesanan Dine In dari meja pelanggan dan Take Away dari kasir diproses di sini.")

    try:
        daftar_pesanan = muat_pesanan_masuk_excel()
    except Exception as error:
        st.error(f"Gagal membaca antrean pesanan: {error}")
        return

    st.metric("Pesanan Menunggu", len(daftar_pesanan))
    if not daftar_pesanan:
        st.success("Belum ada pesanan baru. Pesanan pelanggan akan muncul di sini.")
        return

    for data in daftar_pesanan:
        with st.container(border=True):
            kiri, kanan = st.columns([3, 1])
            with kiri:
                st.subheader(f"{data['id']} — {data['nama']}")
                label_layanan = data.get("layanan", "Take Away")
                info_meja = f" • Meja {data.get('meja')}" if label_layanan == "Dine In" and data.get("meja") else ""
                st.caption(f"{data['tanggal']} • {label_layanan}{info_meja} • Pembayaran: {data['metode']}")
                if data.get("no_hp"):
                    st.caption(f"No. HP: {data['no_hp']}")
            with kanan:
                st.markdown(f"### {format_rupiah(data['total'] or 0)}")

            baris_detail = []
            for item in data["items"]:
                nama = item.get("nama", "Menu")
                if item.get("ukuran"):
                    nama += f" (Ukuran {item['ukuran']})"
                elif item.get("tingkat_pedas") is not None:
                    nama += f" (Pedas {item['tingkat_pedas']})"
                baris_detail.append({
                    "Menu": nama,
                    "Jumlah": item.get("jumlah", 0),
                    "Harga": format_rupiah(item.get("harga", 0)),
                    "Subtotal": format_rupiah(item.get("subtotal", 0)),
                })
            st.dataframe(baris_detail, use_container_width=True, hide_index=True)

            # Struk khusus Kitchen dicetak dari antrean kasir.
            # Bagian pelanggan dan alur pembayaran tidak diubah.
            rincian_struk = "".join(
                f"<tr><td>{html.escape(str(item.get('nama', 'Menu')))}"
                f"{(' - ' + html.escape(str(item.get('ukuran')))) if item.get('ukuran') else ''}"
                f"{(' - Pedas ' + str(item.get('tingkat_pedas'))) if item.get('tingkat_pedas') is not None else ''}</td>"
                f"<td style='text-align:right'>x{int(item.get('jumlah', 0))}</td></tr>"
                for item in data["items"]
            )
            meja_struk = (
                f"<p><b>Nomor Meja: {html.escape(str(data.get('meja')))}</b></p>"
                if label_layanan == "Dine In" and data.get("meja") else ""
            )
            struk_kitchen = f"""
            <html><head><meta charset='utf-8'><style>
            body {{ font-family: Arial, sans-serif; width: 280px; margin: 8px auto; color:#000; }}
            h3, .center {{ text-align:center; }} table {{ width:100%; border-collapse:collapse; }}
            td {{ padding:5px 0; border-bottom:1px dashed #777; }}
            .print {{ width:100%; padding:8px; margin-top:12px; }}
            @media print {{ .print {{ display:none; }} body {{ margin:0; }} }}
            </style></head><body>
            <h3>RESTORAN MAM</h3><p class='center'><b>STRUK KITCHEN</b></p>
            <hr><p><b>No. Pesanan:</b> {html.escape(str(data['id']))}</p>
            <p><b>Tanggal:</b> {html.escape(str(data['tanggal']))}</p>
            <p><b>Layanan:</b> {html.escape(str(label_layanan).upper())}</p>
            {meja_struk}<p><b>Pelanggan:</b> {html.escape(str(data['nama']))}</p>
            <hr><table>{rincian_struk}</table><hr>
            <p class='center'>--- MOHON DIPROSES ---</p>
            <button class='print' onclick='window.print()'>Cetak Struk Kitchen</button>
            </body></html>
            """
            st.components.v1.html(struk_kitchen, height=390, scrolling=False)

            st.write(
                f"Subtotal: {format_rupiah(data['subtotal'] or 0)}  |  "
                f"Pajak: {format_rupiah(data['pajak'] or 0)}  |  "
                f"**Total: {format_rupiah(data['total'] or 0)}**"
            )

            nominal = None
            qris_sudah_lunas = (
                data["metode"] == "QRIS"
                and data.get("status") == "Menunggu Cetak Kitchen"
            )
            if data["metode"] == "Tunai":
                nominal = st.number_input(
                    "Uang tunai diterima (Rp)", min_value=0, step=1000,
                    key=f"uang_masuk_{data['id']}"
                )
            elif qris_sudah_lunas:
                st.success(
                    "Pembayaran QRIS sudah otomatis tercatat Lunas. "
                    "Kasir tidak perlu mengonfirmasi pembayaran."
                )

            label_tombol = (
                "Selesaikan Antrean Kitchen"
                if qris_sudah_lunas
                else "Konfirmasi Pembayaran Tunai & Selesaikan Pesanan"
            )
            if st.button(
                label_tombol,
                key=f"selesaikan_{data['id']}",
                type="primary",
                use_container_width=True,
            ):
                try:
                    if qris_sudah_lunas:
                        # Transaksi dan stok sudah diproses saat pelanggan mengirim QRIS.
                        # Di sini hanya menghapus antrean cetak kitchen, tanpa transaksi ulang.
                        hapus_pesanan_masuk_excel(data["id"])
                        st.success(
                            f"Antrean kitchen {data['id']} selesai. "
                            "Transaksi QRIS tidak dibuat ulang."
                        )
                        st.rerun()
                    else:
                        daftar_menu = muat_menu_excel()
                        peta_menu = {
                            str(menu.id_menu): menu
                            for daftar in daftar_menu.values()
                            for menu in daftar
                        }
                        pelanggan = Pelanggan(
                            "P-" + data["id"], data["nama"], data.get("no_hp") or None
                        )
                        id_transaksi = buat_id_transaksi_berikutnya()

                        # Pertahankan jenis layanan dan nomor meja dari antrean.
                        if data.get("layanan") == "Dine In" and data.get("meja"):
                            meja_pesanan = Meja(int(data["meja"]), None)
                        else:
                            meja_pesanan = None

                        pesanan = Pesanan(id_transaksi, pelanggan, meja_pesanan)
                        for item in data["items"]:
                            menu = peta_menu.get(str(item["id_menu"]))
                            if menu is None:
                                raise ValueError(
                                    f"Menu {item.get('nama')} sudah tidak tersedia."
                                )
                            if isinstance(menu, Minuman):
                                pesanan.tambah_item(
                                    menu, int(item["jumlah"]),
                                    ukuran=item.get("ukuran") or "M"
                                )
                            else:
                                pesanan.tambah_item(
                                    menu, int(item["jumlah"]),
                                    tingkat_pedas=int(item.get("tingkat_pedas") or 0)
                                )

                        id_bayar = f"BYR-{id_transaksi}"
                        pembayaran = PembayaranTunai(id_bayar)
                        kembalian = pesanan.bayar(pembayaran, nominal)

                        simpan_transaksi_dan_stok(pesanan)
                        hapus_pesanan_masuk_excel(data["id"])
                        st.session_state.pesanan_selesai = (pesanan, kembalian)
                        st.session_state.tanggal_pembayaran = datetime.now()
                        muat_ulang_menu()
                        st.success(f"Pesanan {data['id']} berhasil diselesaikan.")
                        st.rerun()
                except Exception as error:
                    st.error(f"Belum dapat menyelesaikan pesanan: {error}")


# =========================================================
# NAVIGASI HALAMAN ADMIN
# =========================================================

if halaman == "Dashboard":
    halaman_dashboard()

elif halaman == "Laporan & Riwayat":
    halaman_laporan()

elif halaman == "Manajemen Menu":
    halaman_manajemen_menu()

else:
    if st.session_state.pesanan_selesai is not None:
        halaman_struk()
    elif st.session_state.pesanan_aktif is not None:
        # Kasir sedang menginput pesanan Take Away secara langsung.
        halaman_pesan(st.session_state.pesanan_aktif)
    else:
        # Kasir dapat menerima pesanan Take Away baru atau memproses
        # antrean pesanan Dine In dari halaman pelanggan.
        st.title("🧾 Kasir")
        tab_takeaway, tab_antrean = st.tabs([
            "Input Pesanan Take Away",
            "Antrean Pesanan Pelanggan"
        ])

        with tab_takeaway:
            st.caption(
                "Masukkan pesanan pelanggan yang datang langsung ke kasir. "
                "Pesanan ini tidak menggunakan nomor meja."
            )
            halaman_mulai()

        with tab_antrean:
            halaman_kasir_pesanan_masuk()
