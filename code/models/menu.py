from abc import ABC, abstractmethod


class StokHabisError(Exception):
    """Error ketika stok menu tidak mencukupi."""
    pass


class Menu(ABC):
    def __init__(
        self,
        id_menu=None,
        nama=None,
        harga=None,
        stok=None
    ):
        if harga is not None:
            if (
                not isinstance(harga, (int, float))
                or isinstance(harga, bool)
            ):
                raise ValueError("Harga harus berupa angka.")

            if harga < 0:
                raise ValueError("Harga tidak boleh negatif.")

        if stok is not None:
            if (
                not isinstance(stok, int)
                or isinstance(stok, bool)
                or stok < 0
            ):
                raise ValueError(
                    "Stok harus bilangan bulat lebih dari atau sama dengan 0."
                )

        if nama is not None:
            if not isinstance(nama, str) or not nama.strip():
                raise ValueError("Nama menu tidak boleh kosong.")

        self.__id_menu = id_menu
        self.__nama = nama.strip() if isinstance(nama, str) else nama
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
        if (
            not isinstance(jumlah, int)
            or isinstance(jumlah, bool)
            or jumlah < 1
            or self.__stok is None
        ):
            return False

        return self.__stok >= jumlah

    def kurangi_stok(self, jumlah):
        if (
            not isinstance(jumlah, int)
            or isinstance(jumlah, bool)
            or jumlah <= 0
        ):
            raise ValueError(
                "Jumlah harus bilangan bulat lebih dari 0."
            )

        if self.__stok is None:
            raise StokHabisError(
                f"Stok {self.__nama} belum ditentukan."
            )

        if not self.cek_stok(jumlah):
            raise StokHabisError(
                f"Stok {self.__nama} tidak mencukupi. "
                f"Stok tersedia: {self.__stok}."
            )

        self.__stok -= jumlah

    def tambah_stok(self, jumlah):
        if (
            not isinstance(jumlah, int)
            or isinstance(jumlah, bool)
            or jumlah <= 0
        ):
            raise ValueError(
                "Jumlah harus bilangan bulat lebih dari 0."
            )

        if self.__stok is None:
            raise ValueError("Stok menu belum ditentukan.")

        self.__stok += jumlah

    @abstractmethod
    def hitung_harga(self):
        pass

    @abstractmethod
    def info(self):
        pass


# =========================================================
# KELAS MAKANAN
# =========================================================

class Makanan(Menu):
    def __init__(
        self,
        id_menu=None,
        nama=None,
        harga=None,
        stok=None,
        tingkat_pedas=0
    ):
        super().__init__(
            id_menu,
            nama,
            harga,
            stok
        )

        if (
            not isinstance(tingkat_pedas, int)
            or isinstance(tingkat_pedas, bool)
            or tingkat_pedas not in (0, 1, 2, 3)
        ):
            raise ValueError(
                "Tingkat pedas harus bilangan bulat 0 sampai 3."
            )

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


# =========================================================
# KELAS MINUMAN
# =========================================================

class Minuman(Menu):
    def __init__(
        self,
        id_menu=None,
        nama=None,
        harga=None,
        stok=None,
        ukuran="M",
        dingin=False
    ):
        super().__init__(
            id_menu,
            nama,
            harga,
            stok
        )

        if ukuran not in ("S", "M", "L"):
            raise ValueError(
                "Ukuran harus S, M, atau L."
            )

        if not isinstance(dingin, bool):
            raise ValueError(
                "Status dingin harus True atau False."
            )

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
            harga = self.harga - 2000

        elif ukuran == "M":
            harga = self.harga

        elif ukuran == "L":
            harga = self.harga + 3000

        else:
            raise ValueError(
                "Ukuran harus S, M, atau L."
            )

        if harga < 0:
            raise ValueError(
                "Harga minuman terlalu rendah untuk ukuran tersebut."
            )

        return harga

    def hitung_harga(self):
        return self.harga_ukuran(self.__ukuran)

    def info(self):
        return (
            f"{self.id_menu}. {self.nama} "
            f"- Rp{self.harga:,} "
            f"(Stok: {self.stok})"
        )
