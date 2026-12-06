from models.detail_pesanan import DetailPesanan
from models.menu import Makanan, Minuman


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

    def _cari_detail(self, menu, ukuran=None, tingkat_pedas=None):
        for detail in self.__detail_pesanan:
            if (
                detail.menu == menu
                and detail.ukuran == ukuran
                and detail.tingkat_pedas == tingkat_pedas
            ):
                return detail
        return None

    def tambah_item(self, menu, jumlah, ukuran=None, tingkat_pedas=None):
        self._pastikan_belum_lunas()

        if jumlah <= 0:
            raise ValueError("Jumlah harus lebih dari 0.")

        menu.kurangi_stok(jumlah)

        detail = self._cari_detail(menu, ukuran, tingkat_pedas)

        if detail:
            detail.jumlah += jumlah
        else:
            self.__detail_pesanan.append(
                DetailPesanan(menu, jumlah, ukuran, tingkat_pedas)
            )

    def hapus_item(self, menu):
        self._pastikan_belum_lunas()

        ditemukan = [d for d in self.__detail_pesanan if d.menu == menu]

        if not ditemukan:
            raise ItemTidakDitemukanError(
                f"{menu.nama} tidak ada di pesanan."
            )

        for detail in ditemukan:
            menu.tambah_stok(detail.jumlah)
            self.__detail_pesanan.remove(detail)

    def hitung_subtotal(self):
        return sum(
            detail.get_total()
            for detail in self.__detail_pesanan
        )

    def hitung_pajak(self):
        return round(self.hitung_subtotal() * self.TARIF_PAJAK)

    def hitung_total(self):
        return self.hitung_subtotal() + self.hitung_pajak()

    def bayar(self, pembayaran, nominal=None):
        self._pastikan_belum_lunas()

        if not self.__detail_pesanan:
            raise PesananError("Pesanan masih kosong.")

        hasil = pembayaran.proses_bayar(self.hitung_total(), nominal)

        self.__pembayaran = pembayaran
        self.__status = "Lunas"
        self.__meja.kosongkan_meja()
        self.__pelanggan.tambah_riwayat(self)

        return hasil

    def cetak_struk(self):
        print("\n" + "=" * 42)
        print("              STRUK PESANAN")
        print("=" * 42)
        print(f"Nama Pelanggan : {self.__pelanggan.nama}")
        print(f"Nomor Meja     : {self.__meja.nomor}")
        print("-" * 42)

        for detail in self.__detail_pesanan:
            nama = detail.menu.nama

            if isinstance(detail.menu, Minuman):
                nama += f" (Ukuran {detail.ukuran})"

            elif isinstance(detail.menu, Makanan):
                nama += f" (Pedas Level {detail.tingkat_pedas})"

            print(
                f"{nama} x{detail.jumlah} "
                f"= Rp{detail.get_total():,}"
            )

        print("-" * 42)
        print(f"Subtotal       : Rp{self.hitung_subtotal():,}")
        print(f"Pajak 11%      : Rp{self.hitung_pajak():,}")
        print(f"Total          : Rp{self.hitung_total():,}")
        print("-" * 42)

        if self.__pembayaran:
            print(self.__pembayaran.info())

        print(f"Status Pesanan : {self.__status}")
        print("=" * 42)
