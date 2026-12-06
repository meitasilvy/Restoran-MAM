from models.menu import Minuman


class DetailPesanan:
    def __init__(self, menu=None, jumlah=None,
                 ukuran=None, tingkat_pedas=None):
        self.__menu = menu
        self.__jumlah = None
        if jumlah is not None:
            self.jumlah = jumlah
        self.__ukuran = ukuran
        self.__tingkat_pedas = tingkat_pedas

    @property
    def menu(self):
        return self.__menu

    @property
    def jumlah(self):
        return self.__jumlah

    @jumlah.setter
    def jumlah(self, jumlah):
        if not isinstance(jumlah, int) or jumlah < 1:
            raise ValueError("Jumlah harus bilangan bulat >= 1.")
        self.__jumlah = jumlah

    @property
    def ukuran(self):
        return self.__ukuran

    @property
    def tingkat_pedas(self):
        return self.__tingkat_pedas

    def get_total(self):
        if isinstance(self.__menu, Minuman):
            harga = self.__menu.harga_ukuran(self.__ukuran)
        else:
            harga = self.__menu.hitung_harga()

        return harga * self.__jumlah
