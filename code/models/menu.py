from abc import ABC, abstractmethod


class StokHabisError(Exception):
    pass


class Menu(ABC):
    def __init__(self, id_menu=None, nama=None, harga=None, stok=None):
        if harga is not None and harga < 0:
            raise ValueError("Harga tidak boleh negatif.")
        if stok is not None and stok < 0:
            raise ValueError("Stok tidak boleh negatif.")
        self.__id_menu = id_menu
        self.__nama = nama
        self.__harga = harga
        self.__stok = stok

    @property
    def id_menu(self):
        return self.__id_menu

    @property
    def nama(self):
        return self.__nama

    @property
    def harga(self):
        return self.__harga

    @property
    def stok(self):
        return self.__stok

    def cek_stok(self, jumlah):
        return self.__stok >= jumlah

    def kurangi_stok(self, jumlah):
        if jumlah <= 0:
            raise ValueError("Jumlah harus lebih dari 0.")
        if not self.cek_stok(jumlah):
            raise StokHabisError(
                f"Stok {self.__nama} tidak mencukupi (sisa {self.__stok})."
            )
        self.__stok -= jumlah

    def tambah_stok(self, jumlah):
        if jumlah <= 0:
            raise ValueError("Jumlah harus lebih dari 0.")
        self.__stok += jumlah

    @abstractmethod
    def hitung_harga(self):
        raise NotImplementedError

    @abstractmethod
    def info(self):
        raise NotImplementedError


class Makanan(Menu):
    def __init__(self, id_menu=None, nama=None, harga=None,
                 stok=None, tingkat_pedas=0):
        super().__init__(id_menu, nama, harga, stok)
        if tingkat_pedas not in (0, 1, 2, 3):
            raise ValueError("Tingkat pedas hanya 0-3.")
        self.__tingkat_pedas = tingkat_pedas

    @property
    def tingkat_pedas(self):
        return self.__tingkat_pedas

    def hitung_harga(self):
        return self.harga

    def info(self):
        return (
            f"{self.id_menu}. {self.nama} "
            f"- Rp{self.harga:,} "
            f"(Stok: {self.stok})"
        )


class Minuman(Menu):
    def __init__(self, id_menu=None, nama=None, harga=None,
                 stok=None, ukuran="M", dingin=False):
        super().__init__(id_menu, nama, harga, stok)
        if ukuran not in ("S", "M", "L"):
            raise ValueError("Ukuran harus S, M, atau L.")
        self.__ukuran = ukuran
        self.__dingin = dingin

    @property
    def ukuran(self):
        return self.__ukuran

    @property
    def dingin(self):
        return self.__dingin

    def harga_ukuran(self, ukuran=None):
        if ukuran is None:
            ukuran = self.__ukuran
        if ukuran == "S":
            return self.harga - 2000
        elif ukuran == "L":
            return self.harga + 3000
        elif ukuran == "M":
            return self.harga
        raise ValueError("Ukuran harus S, M, atau L.")

    def hitung_harga(self):
        return self.harga_ukuran(self.__ukuran)

    def info(self):
        return (
            f"{self.id_menu}. {self.nama} "
            f"- Rp{self.harga:,} "
            f"(Stok: {self.stok})"
        )
