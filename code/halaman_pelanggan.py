import html
import streamlit as st

from models.pelanggan import Pelanggan
from models.pesanan import (
    Pesanan,
    PesananError,
    ItemTidakDitemukanError,
)
from models.pembayaran import (
    PembayaranTunai,
    PembayaranQRIS,
    PembayaranDebit,
)
from models.menu import Makanan, Minuman, StokHabisError

from database.spreadsheet import (
    muat_menu_excel,
    muat_meja_excel,
    simpan_status_meja_excel,
    simpan_stok_menu_excel,
    simpan_transaksi_excel,
    buat_id_transaksi_berikutnya,
)


# =========================================================
# FORMAT RUPIAH
# =========================================================

def format_rupiah(nilai):
    return f"Rp{nilai:,.0f}".replace(",", ".")


# =========================================================
# PENYIMPANAN TRANSAKSI DAN STOK
# =========================================================

def simpan_transaksi_dan_stok(pesanan):
    if pesanan is None:
        raise ValueError("Pesanan tidak ditemukan.")

    if pesanan.status != "Lunas":
        raise ValueError("Pesanan belum dibayar.")

    daftar_stok = {}

    for detail in pesanan.detail_pesanan:
        menu = detail.menu

        if menu.id_menu not in daftar_stok:
            daftar_stok[menu.id_menu] = {
                "menu": menu,
                "jumlah": 0,
                "stok_sebelum": menu.stok + detail.jumlah,
            }
        else:
            daftar_stok[menu.id_menu]["stok_sebelum"] += detail.jumlah

        daftar_stok[menu.id_menu]["jumlah"] += detail.jumlah

    stok_berhasil_disimpan = []

    try:
        for id_menu, data in daftar_stok.items():
            menu = data["menu"]

            simpan_stok_menu_excel(
                id_menu,
                menu.stok
            )

            stok_berhasil_disimpan.append(id_menu)

        simpan_transaksi_excel(pesanan)

    except Exception:
        for id_menu in stok_berhasil_disimpan:
            data = daftar_stok[id_menu]

            try:
                simpan_stok_menu_excel(
                    id_menu,
                    data["stok_sebelum"]
                )
            except Exception:
                st.error(
                    f"Pemulihan stok menu {id_menu} gagal. "
                    "Periksa kembali data stok di Excel."
                )

        raise


# =========================================================
# SINKRONISASI STATUS MEJA DENGAN EXCEL
# =========================================================

def _sinkronisasi_status_meja_pelanggan():
    """
    Excel menjadi sumber utama status meja.

    Jika admin sudah mengubah status meja menjadi Tersedia,
    sesi pelanggan melepaskan nomor meja tersebut.
    """

    nomor_meja = st.session_state.get(
        "nomor_meja_pelanggan"
    )

    if nomor_meja is None:
        return

    pesanan_aktif = st.session_state.get(
        "pesanan_pelanggan_aktif"
    )

    # Jangan melepaskan meja ketika pesanan masih berlangsung.
    if pesanan_aktif is not None:
        return

    daftar_meja = muat_meja_excel()

    for meja in daftar_meja:
        if meja.nomor == nomor_meja:
            if meja.is_tersedia():
                st.session_state["nomor_meja_pelanggan"] = None
            return

    # Jika nomor meja tidak ditemukan di Excel,
    # jangan menghapus status sesi secara otomatis.



# =========================================================
# SIDEBAR PELANGGAN
# =========================================================

def _tampilkan_sidebar_pelanggan(pelanggan):
    from auth import logout_pelanggan

    nomor_meja = st.session_state.get(
        "nomor_meja_pelanggan"
    )

    pesanan_aktif = st.session_state.get(
        "pesanan_pelanggan_aktif"
    )

    st.sidebar.title("🍽️ Restoran MAM")
    st.sidebar.caption("CUSTOMER")
    st.sidebar.divider()

    st.sidebar.markdown(
        f"**Selamat datang, {pelanggan.nama}!**"
    )

    st.sidebar.caption(
        pelanggan.no_hp
        if pelanggan.no_hp
        else "Nomor HP tidak diisi"
    )

    halaman = st.sidebar.radio(
        "MENU UTAMA",
        [
            "Beranda",
            "Transaksi Terakhir",
            "Riwayat Pesanan",
        ],
        key="navigasi_pelanggan"
    )

    st.sidebar.divider()

    if nomor_meja is not None:
        st.sidebar.info(
            f"Meja {nomor_meja}\n\n"
            + (
                "Pesanan sedang berlangsung."
                if pesanan_aktif
                else "Meja masih menunggu dibersihkan admin."
            )
        )
    else:
        st.sidebar.success("Siap memilih meja")

    st.sidebar.divider()
    st.sidebar.caption("Sistem Pemesanan Restoran")

    # Logout tidak bergantung pada status meja.
    if st.sidebar.button(
        "Keluar dari Pelanggan",
        key="logout_sidebar_pelanggan",
        use_container_width=True
    ):
        logout_pelanggan()
        st.rerun()

    return halaman


# =========================================================
# KOMPONEN TAMPILAN
# =========================================================

def _tampilkan_header_pelanggan(pelanggan):
    nomor_hp = html.escape(
        pelanggan.no_hp
        if pelanggan.no_hp
        else "Tidak diisi"
    )

    nama = html.escape(pelanggan.nama)

    st.markdown(
        f"""
        <div class="customer-page-marker" id="customer-beranda"></div>

        <div class="customer-hero">
            <div class="customer-hero-label">WELCOME TO</div>
            <div class="customer-hero-title">RESTORAN MAM</div>
            <div class="customer-hero-greeting">
                Hai, {nama}!
            </div>
            <div class="customer-hero-description">
                Selamat datang di Restoran MAM.
                Pilih meja, temukan menu favorit, dan nikmati hidanganmu.
            </div>
            <div class="customer-hero-info">
                <span>PELANGGAN</span>
                <span>{nomor_hp}</span>
            </div>
            <div class="customer-hero-decoration">★ ♥ ★</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def _tampilkan_judul_bagian(
    label,
    deskripsi=None,
    anchor_id=None
):
    teks_deskripsi = ""

    if deskripsi:
        teks_deskripsi = (
            f'<p class="customer-section-description">'
            f'{html.escape(deskripsi)}</p>'
        )

    id_html = (
        f'id="{anchor_id}"'
        if anchor_id
        else ""
    )

    st.markdown(
        f"""
        <div class="customer-section-heading" {id_html}>
            <div class="customer-section-title">
                {html.escape(label)}
            </div>
            {teks_deskripsi}
        </div>
        """,
        unsafe_allow_html=True
    )


# =========================================================
# INISIALISASI DATA PELANGGAN
# =========================================================

def _inisialisasi_pelanggan():
    data = st.session_state.get("data_pelanggan")

    if not data:
        return None

    if "objek_pelanggan" not in st.session_state:
        st.session_state["objek_pelanggan"] = Pelanggan(
            data.get("id_pelanggan"),
            data.get("nama"),
            data.get("no_hp")
        )

    if "menu_pelanggan" not in st.session_state:
        daftar_menu = muat_menu_excel()

        st.session_state["menu_pelanggan"] = (
            daftar_menu["Makanan"]
            + daftar_menu["Minuman"]
        )

    if "riwayat_pelanggan_sesi" not in st.session_state:
        st.session_state["riwayat_pelanggan_sesi"] = []

    if "pesanan_pelanggan_aktif" not in st.session_state:
        st.session_state["pesanan_pelanggan_aktif"] = None

    if "nomor_meja_pelanggan" not in st.session_state:
        st.session_state["nomor_meja_pelanggan"] = None

    if "pesanan_pelanggan_selesai" not in st.session_state:
        st.session_state["pesanan_pelanggan_selesai"] = None

    if "tampilkan_struk_pelanggan" not in st.session_state:
        st.session_state["tampilkan_struk_pelanggan"] = False

    return st.session_state["objek_pelanggan"]


# =========================================================
# DATA MENU
# =========================================================

def _ambil_menu_pelanggan():
    return st.session_state.get(
        "menu_pelanggan",
        []
    )


def _cari_menu(id_menu):
    for menu in _ambil_menu_pelanggan():
        if menu.id_menu == id_menu:
            return menu

    return None


# =========================================================
# PEMILIHAN MEJA
# =========================================================

def _tampilkan_pemilihan_meja(pelanggan):
    _tampilkan_judul_bagian(
        "Pilih Meja",
        "Pilih tempat duduk sebelum mulai memesan.",
        "customer-meja"
    )

    with st.container(border=True):
        st.markdown(
            """
            <div class="customer-card-heading">
                <span class="customer-card-icon">▦</span>
                <span>AREA PEMILIHAN MEJA</span>
            </div>
            <p class="customer-card-description">
                Pilih meja yang tersedia sesuai kebutuhanmu.
            </p>
            """,
            unsafe_allow_html=True
        )

        daftar_meja = muat_meja_excel()

        daftar_tersedia = [
            meja for meja in daftar_meja
            if meja.is_tersedia()
        ]

        if not daftar_tersedia:
            st.warning(
                "Saat ini tidak ada meja yang tersedia. "
                "Silakan tunggu sampai admin mengosongkan meja."
            )
            return

        pilihan_meja = st.selectbox(
            "Nomor Meja",
            options=daftar_tersedia,
            format_func=lambda meja: (
                f"Meja {meja.nomor} "
                f"({meja.kapasitas} orang)"
            ),
            key="pilihan_meja_pelanggan"
        )

        st.caption(
            f"Kapasitas meja: {pilihan_meja.kapasitas} orang."
        )

        if st.button(
            "Gunakan Meja",
            type="primary",
            use_container_width=True
        ):
            try:
                # Periksa ulang status terbaru dari Excel
                # sebelum meja digunakan.
                daftar_meja_terbaru = muat_meja_excel()

                meja_terbaru = next(
                    (
                        meja for meja in daftar_meja_terbaru
                        if meja.nomor == pilihan_meja.nomor
                    ),
                    None
                )

                if meja_terbaru is None:
                    raise ValueError(
                        "Meja tidak ditemukan di database."
                    )

                if not meja_terbaru.is_tersedia():
                    raise ValueError(
                        "Meja sudah digunakan pelanggan lain. "
                        "Silakan pilih meja yang tersedia."
                    )

                meja_terbaru.pesan_meja()

                simpan_status_meja_excel(
                    meja_terbaru.nomor,
                    "Terisi"
                )

                pesanan = Pesanan(
                    buat_id_transaksi_berikutnya(),
                    pelanggan,
                    meja_terbaru
                )

                st.session_state["pesanan_pelanggan_aktif"] = pesanan

                st.session_state["nomor_meja_pelanggan"] = (
                    meja_terbaru.nomor
                )

                st.session_state["tampilkan_struk_pelanggan"] = False

                st.success(
                    f"Meja {meja_terbaru.nomor} berhasil dipilih."
                )

                st.rerun()

            except Exception as error:
                st.error(
                    f"Gagal memilih meja: {error}"
                )


# =========================================================
# KARTU MENU DAN TAMBAH KE KERANJANG
# =========================================================

def _tampilkan_kartu_menu_pelanggan(menu):
    adalah_minuman = isinstance(menu, Minuman)
    habis = menu.stok <= 0

    kunci_jumlah = f"pelanggan_jumlah_{menu.id_menu}"
    kunci_ukuran = f"pelanggan_ukuran_{menu.id_menu}"
    kunci_pedas = f"pelanggan_pedas_{menu.id_menu}"

    with st.container(border=True):
        st.markdown(f"**{menu.nama}**")

        if adalah_minuman:
            ukuran = st.selectbox(
                "Ukuran",
                ["S", "M", "L"],
                index=1,
                format_func=lambda nilai: {
                    "S": "Small",
                    "M": "Medium",
                    "L": "Large"
                }.get(nilai, nilai),
                key=kunci_ukuran,
                disabled=habis
            )

            harga = menu.harga_ukuran(ukuran)

        else:
            st.selectbox(
                "Tingkat Pedas",
                [0, 1, 2, 3],
                format_func=lambda nilai: (
                    "Tidak Pedas"
                    if nilai == 0
                    else f"Level {nilai}"
                ),
                key=kunci_pedas,
                disabled=habis
            )

            harga = menu.hitung_harga()

        st.write(
            f"Harga: **{format_rupiah(harga)}**"
        )

        st.caption(
            "Stok habis"
            if habis
            else f"Stok tersedia: {menu.stok}"
        )

        jumlah = st.number_input(
            "Jumlah",
            min_value=1,
            max_value=max(menu.stok, 1),
            value=1,
            step=1,
            key=kunci_jumlah,
            disabled=habis
        )

        if st.button(
            "Tambah",
            key=f"pelanggan_tambah_{menu.id_menu}",
            type="primary",
            use_container_width=True,
            disabled=habis
        ):
            pesanan = st.session_state.get(
                "pesanan_pelanggan_aktif"
            )

            if pesanan is None:
                st.error(
                    "Pesanan aktif tidak ditemukan."
                )
                return

            try:
                if adalah_minuman:
                    pesanan.tambah_item(
                        menu,
                        int(jumlah),
                        ukuran=st.session_state[kunci_ukuran]
                    )
                else:
                    pesanan.tambah_item(
                        menu,
                        int(jumlah),
                        tingkat_pedas=st.session_state[kunci_pedas]
                    )

                st.session_state["notif_pelanggan"] = (
                    f"{menu.nama} x{jumlah} berhasil ditambahkan."
                )

                st.rerun()

            except (
                ValueError,
                StokHabisError,
                PesananError
            ) as error:
                st.error(str(error))


# =========================================================
# MENAMPILKAN DAFTAR MENU
# =========================================================

def _tampilkan_daftar_menu(pesanan):
    _tampilkan_judul_bagian(
        "Menu Favorit",
        "Pilih makanan atau minuman untuk ditambahkan ke keranjang.",
        "customer-menu"
    )

    daftar_menu = _ambil_menu_pelanggan()

    if not daftar_menu:
        st.warning("Belum ada menu tersedia.")
        return

    tab_makanan, tab_minuman = st.tabs(
        ["🍛 Makanan", "🥤 Minuman"]
    )

    with tab_makanan:
        daftar_makanan = [
            menu for menu in daftar_menu
            if isinstance(menu, Makanan)
        ]

        if not daftar_makanan:
            st.info("Belum ada menu makanan.")
        else:
            kolom = st.columns(2)

            for indeks, menu in enumerate(daftar_makanan):
                with kolom[indeks % 2]:
                    _tampilkan_kartu_menu_pelanggan(menu)

    with tab_minuman:
        daftar_minuman = [
            menu for menu in daftar_menu
            if isinstance(menu, Minuman)
        ]

        if not daftar_minuman:
            st.info("Belum ada menu minuman.")
        else:
            kolom = st.columns(2)

            for indeks, menu in enumerate(daftar_minuman):
                with kolom[indeks % 2]:
                    _tampilkan_kartu_menu_pelanggan(menu)


# =========================================================
# RINGKASAN PESANAN / KERANJANG
# =========================================================

def _tampilkan_ringkasan_pesanan(pesanan):
    _tampilkan_judul_bagian(
        "Keranjang",
        "Periksa menu yang sudah kamu pilih.",
        "customer-pesanan"
    )

    with st.container(border=True):
        daftar_detail = pesanan.detail_pesanan

        if not daftar_detail:
            st.info(
                "Keranjang masih kosong. Silakan pilih menu."
            )
            return

        for indeks, detail in enumerate(daftar_detail):
            nama = detail.menu.nama

            if isinstance(detail.menu, Minuman):
                nama += f" (Ukuran {detail.ukuran})"

            elif isinstance(detail.menu, Makanan):
                nama += f" (Pedas {detail.tingkat_pedas})"

            kolom_info, kolom_hapus = st.columns([3, 1])

            with kolom_info:
                st.write(
                    f"**{nama}** x{detail.jumlah}"
                )

                st.caption(
                    format_rupiah(detail.get_total())
                )

            with kolom_hapus:
                if st.button(
                    "Hapus",
                    key=f"pelanggan_hapus_{indeks}",
                    use_container_width=True
                ):
                    try:
                        pesanan.hapus_item(detail.menu)
                        st.rerun()

                    except (
                        ItemTidakDitemukanError,
                        PesananError,
                        ValueError
                    ) as error:
                        st.error(str(error))

        st.divider()

        st.write(
            f"Subtotal: {format_rupiah(pesanan.hitung_subtotal())}"
        )

        st.write(
            f"Pajak 11%: {format_rupiah(pesanan.hitung_pajak())}"
        )

        st.markdown(
            f"""
            <div class="customer-total">
                <span>TOTAL PEMBAYARAN</span>
                <strong>{format_rupiah(pesanan.hitung_total())}</strong>
            </div>
            """,
            unsafe_allow_html=True
        )


# =========================================================
# PEMBAYARAN
# =========================================================

def _tampilkan_pembayaran(pesanan):
    if not pesanan.detail_pesanan:
        _tampilkan_judul_bagian(
            "Pembayaran",
            "Pembayaran akan tersedia setelah kamu memilih menu."
        )

        with st.container(border=True):
            st.info("Tambahkan menu ke keranjang terlebih dahulu.")

        return

    _tampilkan_judul_bagian(
        "Pembayaran",
        "Pilih metode pembayaran yang tersedia.",
        "customer-pembayaran"
    )

    with st.container(border=True):
        st.markdown(
            f"**Total: {format_rupiah(pesanan.hitung_total())}**"
        )

        metode = st.radio(
            "Pilih Metode Pembayaran",
            ["Tunai", "QRIS", "Debit"],
            horizontal=True,
            key="metode_pembayaran_pelanggan"
        )

        nominal = None
        bank = None

        if metode == "Tunai":
            nominal = st.number_input(
                "Uang Diterima",
                min_value=0,
                value=0,
                step=1000,
                key="uang_tunai_pelanggan"
            )

        elif metode == "Debit":
            bank = st.selectbox(
                "Pilih Bank",
                ["BCA", "BRI", "BNI", "Mandiri", "Lainnya"],
                key="bank_debit_pelanggan"
            )

        if st.button(
            "Bayar Sekarang",
            type="primary",
            use_container_width=True,
            key="bayar_sekarang_pelanggan"
        ):
            id_bayar = f"BYR-{pesanan.id_pesanan}"

            if metode == "Tunai":
                pembayaran = PembayaranTunai(id_bayar)

            elif metode == "QRIS":
                pembayaran = PembayaranQRIS(id_bayar)

            else:
                pembayaran = PembayaranDebit(
                    id_bayar,
                    bank=bank
                )

            try:
                kembalian = pesanan.bayar(
                    pembayaran,
                    nominal
                )

                try:
                    simpan_transaksi_dan_stok(pesanan)

                except Exception:
                    pesanan.batalkan_pembayaran_gagal()
                    raise

                st.session_state["riwayat_pelanggan_sesi"].append(
                    pesanan
                )

                st.session_state["pesanan_pelanggan_selesai"] = pesanan
                st.session_state["pesanan_pelanggan_aktif"] = None

                if metode == "Tunai":
                    st.session_state["kembalian_pelanggan"] = kembalian
                else:
                    st.session_state.pop(
                        "kembalian_pelanggan",
                        None
                    )

                st.session_state["tampilkan_struk_pelanggan"] = True

                st.rerun()

            except Exception as error:
                st.error(
                    f"Pembayaran gagal: {error}"
                )


# =========================================================
# PEMBATALAN PESANAN
# =========================================================

def _batalkan_pesanan(pesanan):
    try:
        pesanan.batalkan()

        st.session_state["pesanan_pelanggan_aktif"] = None

        st.session_state.pop(
            "menu_dipilih_pelanggan",
            None
        )

        st.success(
            "Pesanan dibatalkan. Meja tetap terisi sampai admin membersihkannya."
        )

        st.rerun()

    except Exception as error:
        st.error(
            f"Gagal membatalkan pesanan: {error}"
        )


# =========================================================
# RIWAYAT PESANAN
# =========================================================

def _tampilkan_riwayat_pelanggan():
    _tampilkan_judul_bagian(
        "Riwayat Pesanan",
        "Daftar transaksi yang telah kamu selesaikan pada sesi ini.",
        "customer-riwayat"
    )

    daftar_riwayat = st.session_state.get(
        "riwayat_pelanggan_sesi",
        []
    )

    if not daftar_riwayat:
        with st.container(border=True):
            st.info(
                "Belum ada riwayat pesanan pada sesi ini."
            )
        return

    for pesanan in reversed(daftar_riwayat):
        with st.container(border=True):
            kolom_info, kolom_total = st.columns([3, 2])

            with kolom_info:
                st.markdown(
                    f"**TRANSAKSI {pesanan.id_pesanan}**"
                )

                st.caption(
                    f"Meja {pesanan.meja.nomor} • {pesanan.status}"
                )

            with kolom_total:
                st.markdown(
                    f"**{format_rupiah(pesanan.hitung_total())}**"
                )

            with st.expander("Lihat Detail Pesanan"):
                for detail in pesanan.detail_pesanan:
                    st.write(
                        f"{detail.menu.nama} x{detail.jumlah} — "
                        f"{format_rupiah(detail.get_total())}"
                    )

                st.write(
                    f"Metode pembayaran: "
                    f"{pesanan.pembayaran.__class__.__name__}"
                )


# =========================================================
# STRUK TRANSAKSI TERAKHIR
# =========================================================

def _tampilkan_transaksi_terakhir():
    pesanan = st.session_state.get(
        "pesanan_pelanggan_selesai"
    )

    if pesanan is None:
        st.info(
            "Belum ada transaksi yang diselesaikan."
        )
        return

    _tampilkan_judul_bagian(
        "Struk Pembayaran",
        "Terima kasih telah melakukan transaksi di Restoran MAM."
    )

    with st.container(border=True):
        st.markdown(
            """
            <div style="text-align:center; padding:10px;">
                <h2>🍽️ RESTORAN MAM</h2>
                <p>STRUK PEMBAYARAN</p>
                <p>Terima kasih telah berkunjung!</p>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.divider()

        st.write(
            f"**ID TRANSAKSI:** {pesanan.id_pesanan}"
        )

        st.write(
            f"**Nama Pelanggan:** {pesanan.pelanggan.nama}"
        )

        st.write(
            f"**Nomor Meja:** {pesanan.meja.nomor}"
        )

        st.write(
            f"**Status:** {pesanan.status}"
        )

        st.divider()

        st.markdown("**DETAIL PESANAN**")

        for detail in pesanan.detail_pesanan:
            nama = detail.menu.nama

            if isinstance(detail.menu, Minuman):
                nama += f" (Ukuran {detail.ukuran})"

            elif isinstance(detail.menu, Makanan):
                nama += f" (Pedas {detail.tingkat_pedas})"

            st.write(
                f"{nama} x{detail.jumlah}"
            )

            st.caption(
                format_rupiah(detail.get_total())
            )

        st.divider()

        st.write(
            f"Subtotal: {format_rupiah(pesanan.hitung_subtotal())}"
        )

        st.write(
            f"Pajak 11%: {format_rupiah(pesanan.hitung_pajak())}"
        )

        st.markdown(
            f"""
            <div class="customer-total">
                <span>TOTAL PEMBAYARAN</span>
                <strong>{format_rupiah(pesanan.hitung_total())}</strong>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.divider()

        st.markdown("**INFORMASI PEMBAYARAN**")

        st.write(
            pesanan.pembayaran.info()
        )

        if "kembalian_pelanggan" in st.session_state:
            st.write(
                f"Kembalian: "
                f"{format_rupiah(st.session_state['kembalian_pelanggan'])}"
            )

        st.divider()

        st.markdown(
            """
            <div style="text-align:center; padding:10px;">
                <p>Semoga puas dengan pelayanan kami.</p>
                <strong>RESTORAN MAM</strong>
            </div>
            """,
            unsafe_allow_html=True
        )


# =========================================================
# HALAMAN UTAMA PELANGGAN
# =========================================================

def halaman_pelanggan():
    pelanggan = _inisialisasi_pelanggan()

    if pelanggan is None:
        st.error(
            "Data pelanggan tidak ditemukan."
        )
        return

    # Periksa perubahan status meja dari halaman admin.
    _sinkronisasi_status_meja_pelanggan()

    halaman = _tampilkan_sidebar_pelanggan(pelanggan)

    pesanan = st.session_state.get(
        "pesanan_pelanggan_aktif"
    )

    nomor_meja = st.session_state.get(
        "nomor_meja_pelanggan"
    )

    # -----------------------------------------------------
    # BERANDA
    # -----------------------------------------------------

    if halaman == "Beranda":
        _tampilkan_header_pelanggan(pelanggan)

        # Struk ditampilkan setelah pembayaran berhasil.
        if st.session_state.get(
            "tampilkan_struk_pelanggan",
            False
        ):
            _tampilkan_transaksi_terakhir()

            st.success(
                "Pembayaran berhasil! Transaksi sudah tersimpan."
            )

            if nomor_meja is not None:
                st.info(
                    f"Meja {nomor_meja} masih berstatus Terisi. "
                    "Admin akan mengosongkan meja setelah selesai dibersihkan."
                )
            else:
                st.success(
                    "Meja sudah dikosongkan oleh admin. "
                    "Kamu sudah bisa membuat pesanan baru."
                )

                if st.button(
                    "Pesan Lagi",
                    type="primary",
                    use_container_width=True,
                    key="pesan_lagi_pelanggan"
                ):
                    st.session_state["tampilkan_struk_pelanggan"] = False
                    st.rerun()

        # Belum memilih meja.
        elif pesanan is None and nomor_meja is None:
            _tampilkan_pemilihan_meja(pelanggan)

        # Pesanan dibatalkan, tetapi meja masih terisi.
        elif pesanan is None and nomor_meja is not None:
            _tampilkan_judul_bagian(
                "Status Meja",
                "Meja akan tersedia kembali setelah dibersihkan admin."
            )

            st.info(
                f"Kamu menggunakan Meja {nomor_meja}. "
                "Status meja masih Terisi."
            )

            st.warning(
                "Silakan hubungi admin setelah selesai menggunakan meja. "
                "Admin akan mengubah status meja menjadi Tersedia."
            )

        # Sudah memilih meja dan memiliki pesanan aktif.
        else:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div class="customer-active-order">
                        <span>STATUS PESANAN</span>
                        <strong>MEJA {pesanan.meja.nomor}</strong>
                        <p>
                            Meja berhasil dipilih.
                            Pilih menu, periksa keranjang,
                            lalu lakukan pembayaran.
                        </p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            notif = st.session_state.pop(
                "notif_pelanggan",
                None
            )

            if notif:
                st.success(notif)

            _tampilkan_daftar_menu(pesanan)

            st.divider()

            kolom_keranjang, kolom_pembayaran = st.columns(
                [1.2, 1],
                gap="large"
            )

            with kolom_keranjang:
                _tampilkan_ringkasan_pesanan(pesanan)

            with kolom_pembayaran:
                _tampilkan_pembayaran(pesanan)

            st.divider()

            st.caption(
                "Pesanan hanya dapat dibatalkan sebelum pembayaran selesai. "
                "Meja tetap terisi sampai admin mengosongkannya."
            )

            if st.button(
                "Batalkan Pesanan",
                key="batalkan_pesanan_pelanggan",
                use_container_width=True
            ):
                _batalkan_pesanan(pesanan)

    # -----------------------------------------------------
    # TRANSAKSI TERAKHIR
    # -----------------------------------------------------

    elif halaman == "Transaksi Terakhir":
        _tampilkan_transaksi_terakhir()

    # -----------------------------------------------------
    # RIWAYAT PESANAN
    # -----------------------------------------------------

    elif halaman == "Riwayat Pesanan":
        _tampilkan_riwayat_pelanggan()