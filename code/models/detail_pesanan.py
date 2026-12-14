from models.menu import Menu, Makanan, Minuman


class DetailPesanan:
    def __init__(
        self,
        menu=None,
        jumlah=1,
        ukuran=None,
        tingkat_pedas=None
    ):
        if not isinstance(menu, Menu):
            raise ValueError(
                "Menu harus berupa objek Menu."
            )

        self.__menu = menu
        self.__jumlah = None
        self.jumlah = jumlah

        if isinstance(menu, Minuman):
            if ukuran not in ("S", "M", "L"):
                raise ValueError(
                    "Ukuran minuman harus S, M, atau L."
                )

            if tingkat_pedas is not None:
                raise ValueError(
                    "Minuman tidak memiliki tingkat pedas."
                )

            self.__harga_satuan = menu.harga_ukuran(ukuran)

        elif isinstance(menu, Makanan):
            if ukuran is not None:
                raise ValueError(
                    "Makanan tidak memiliki pilihan ukuran."
                )

            if tingkat_pedas not in (0, 1, 2, 3):
                raise ValueError(
                    "Tingkat pedas harus 0 sampai 3."
                )

            self.__harga_satuan = menu.hitung_harga()

        else:
            raise ValueError(
                "Jenis menu tidak valid."
            )

        if self.__harga_satuan is None or self.__harga_satuan < 0:
            raise ValueError(
                "Harga satuan tidak valid."
            )

        self.__ukuran = ukuran
        self.__tingkat_pedas = tingkat_pedas

    @property
    def menu(self):
        return self.__menu

    @property
    def jumlah(self):
        return self.__jumlah

    @jumlah.setter
    def jumlah(self, nilai):
        if (
            not isinstance(nilai, int)
            or isinstance(nilai, bool)
            or nilai < 1
        ):
            raise ValueError(
                "Jumlah pesanan harus bilangan bulat minimal 1."
            )

        self.__jumlah = nilai

    @property
    def ukuran(self):
        return self.__ukuran

    @property
    def tingkat_pedas(self):
        return self.__tingkat_pedas

    @property
    def harga_satuan(self):
        return self.__harga_satuan

    def get_total(self):
        return self.__harga_satuan * self.__jumlah
