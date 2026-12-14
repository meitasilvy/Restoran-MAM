
from models.detail_pesanan import DetailPesanan
from models.menu import Menu, Makanan, Minuman
from models.pembayaran import Pembayaran


class PesananError(Exception):
    pass


class ItemTidakDitemukanError(Exception):
    pass


class Pesanan:
    TARIF_PAJAK = 0.11

    def __init__(self, id_pesanan=None, pelanggan=None, meja=None):
        self.__id_pesanan = id_pesanan
        self.__pelanggan = pelanggan
        self.__meja = meja
        self.__detail_pesanan = []
        self.__pembayaran = None
        self.__status = "Belum Dibayar"

    @property
    def id_pesanan(self):
        return self.__id_pesanan

    @property
    def pelanggan(self):
        return self.__pelanggan

    @property
    def meja(self):
        return self.__meja

    @property
    def detail_pesanan(self):
        return list(self.__detail_pesanan)

    @property
    def pembayaran(self):
        return self.__pembayaran

    @property
    def status(self):
        return self.__status

    def _pastikan_belum_lunas(self):
        if self.__status == "Lunas":
            raise PesananError("Pesanan sudah dibayar.")

        if self.__status == "Dibatalkan":
            raise PesananError("Pesanan sudah dibatalkan.")

    def _cari_detail(self, menu, ukuran=None, tingkat_pedas=None):
        for detail in self.__detail_pesanan:
            if (
                detail.menu is menu
                and detail.ukuran == ukuran
                and detail.tingkat_pedas == tingkat_pedas
            ):
                return detail

        return None

    def _validasi_item(self, menu, jumlah, ukuran, tingkat_pedas):
        if not isinstance(menu, Menu):
            raise ValueError("Menu yang dipilih tidak valid.")

        if (
            not isinstance(jumlah, int)
            or isinstance(jumlah, bool)
            or jumlah < 1
        ):
            raise ValueError(
                "Jumlah harus bilangan bulat lebih dari 0."
            )

        if isinstance(menu, Minuman):
            if ukuran is None:
                ukuran = "M"

            if ukuran not in ("S", "M", "L"):
                raise ValueError(
                    "Ukuran minuman harus S, M, atau L."
                )

            if tingkat_pedas is not None:
                raise ValueError(
                    "Minuman tidak memiliki tingkat pedas."
                )

            menu.harga_ukuran(ukuran)

        elif isinstance(menu, Makanan):
            if ukuran is not None:
                raise ValueError(
                    "Makanan tidak memiliki pilihan ukuran."
                )

            if tingkat_pedas is None:
                tingkat_pedas = 0

            if (
                not isinstance(tingkat_pedas, int)
                or isinstance(tingkat_pedas, bool)
                or tingkat_pedas not in (0, 1, 2, 3)
            ):
                raise ValueError(
                    "Tingkat pedas harus 0-3."
                )

        return ukuran, tingkat_pedas

    def tambah_item(
        self,
        menu,
        jumlah,
        ukuran=None,
        tingkat_pedas=None
    ):
        self._pastikan_belum_lunas()

        ukuran, tingkat_pedas = self._validasi_item(
            menu,
            jumlah,
            ukuran,
            tingkat_pedas
        )

        # Periksa stok sebelum mengubah pesanan.
        if not menu.cek_stok(jumlah):
            raise ValueError(
                f"Stok {menu.nama} tidak mencukupi. "
                f"Stok tersedia: {menu.stok}, "
                f"jumlah diminta: {jumlah}."
            )

        detail = self._cari_detail(
            menu,
            ukuran,
            tingkat_pedas
        )

        detail_baru = None

        if detail is None:
            detail_baru = DetailPesanan(
                menu,
                jumlah,
                ukuran,
                tingkat_pedas
            )

        # Kurangi stok hanya satu kali.
        menu.kurangi_stok(jumlah)

        if detail is not None:
            detail.jumlah += jumlah
        else:
            self.__detail_pesanan.append(detail_baru)

    def hapus_item(self, menu):
        self._pastikan_belum_lunas()

        if not isinstance(menu, Menu):
            raise ValueError("Menu yang dipilih tidak valid.")

        ditemukan = [
            detail
            for detail in self.__detail_pesanan
            if detail.menu is menu
        ]

        if not ditemukan:
            raise ItemTidakDitemukanError(
                f"{menu.nama} tidak ada di pesanan."
            )

        jumlah_dikembalikan = sum(
            detail.jumlah for detail in ditemukan
        )

        menu.tambah_stok(jumlah_dikembalikan)

        self.__detail_pesanan = [
            detail
            for detail in self.__detail_pesanan
            if detail.menu is not menu
        ]

    def batalkan(self):
        self._pastikan_belum_lunas()

        for detail in self.__detail_pesanan:
            if detail.menu.stok is None:
                raise PesananError(
                    f"Stok {detail.menu.nama} belum ditentukan."
                )

        for detail in self.__detail_pesanan:
            detail.menu.tambah_stok(detail.jumlah)

        self.__detail_pesanan.clear()
        self.__status = "Dibatalkan"

    def hitung_subtotal(self):
        return sum(
            detail.get_total()
            for detail in self.__detail_pesanan
        )

    def hitung_pajak(self):
        return round(
            self.hitung_subtotal() * self.TARIF_PAJAK
        )

    def hitung_total(self):
        return (
            self.hitung_subtotal()
            + self.hitung_pajak()
        )

    def bayar(self, pembayaran, nominal=None):
        self._pastikan_belum_lunas()

        if not self.__detail_pesanan:
            raise PesananError("Pesanan masih kosong.")

        if not isinstance(pembayaran, Pembayaran):
            raise ValueError(
                "Metode pembayaran tidak valid."
            )

        hasil = pembayaran.proses_bayar(
            self.hitung_total(),
            nominal
        )

        self.__pembayaran = pembayaran
        self.__status = "Lunas"

        if self.__pelanggan is not None:
            self.__pelanggan.tambah_riwayat(self)

        return hasil

    def batalkan_pembayaran_gagal(self):
        if self.__status != "Lunas":
            raise PesananError(
                "Pesanan belum berada dalam status Lunas."
            )

        if self.__pelanggan is not None:
            self.__pelanggan.hapus_riwayat(self)

        self.__pembayaran = None
        self.__status = "Belum Dibayar"

    def cetak_struk(self):
        print("\n" + "=" * 42)
        print("              STRUK PESANAN")
        print("=" * 42)

        nama_pelanggan = (
            self.__pelanggan.nama
            if self.__pelanggan is not None
            else "-"
        )

        nomor_meja = (
            self.__meja.nomor
            if self.__meja is not None
            else "-"
        )

        print(f"Nama Pelanggan : {nama_pelanggan}")
        print(f"Nomor Meja     : {nomor_meja}")
        print("-" * 42)

        for detail in self.__detail_pesanan:
            nama = detail.menu.nama

            if isinstance(detail.menu, Minuman):
                nama += f" (Ukuran {detail.ukuran})"

            elif isinstance(detail.menu, Makanan):
                nama += (
                    f" (Pedas Level {detail.tingkat_pedas})"
                )

            print(
                f"{nama} x{detail.jumlah} "
                f"= Rp{detail.get_total():,}"
            )

        print("-" * 42)
        print(
            f"Subtotal       : Rp{self.hitung_subtotal():,}"
        )
        print(
            f"Pajak 11%      : Rp{self.hitung_pajak():,}"
        )
        print(
            f"Total          : Rp{self.hitung_total():,}"
        )
        print("-" * 42)

        if self.__pembayaran is not None:
            print(self.__pembayaran.info())

        print(f"Status Pesanan : {self.__status}")
        print("=" * 42)
