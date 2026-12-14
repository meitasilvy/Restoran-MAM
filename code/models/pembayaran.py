from abc import ABC, abstractmethod


class UangKurangError(Exception):
    pass


class Pembayaran(ABC):
    def __init__(self, id_bayar=None):
        self.__id_bayar = id_bayar
        self.__total = 0
        self.__status = "Belum Lunas"

    @property
    def id_bayar(self):
        return self.__id_bayar

    @property
    def total(self):
        return self.__total

    @property
    def status(self):
        return self.__status

    def _pastikan_belum_lunas(self):
        if self.__status == "Lunas":
            raise ValueError("Pembayaran ini sudah lunas.")

    def _cek_total(self, total):
        if (
            not isinstance(total, (int, float))
            or isinstance(total, bool)
            or total < 0
        ):
            raise ValueError("Total pembayaran tidak valid.")

    def _cek_nominal(self, nominal):
        if (
            not isinstance(nominal, (int, float))
            or isinstance(nominal, bool)
            or nominal < 0
        ):
            raise ValueError("Nominal pembayaran tidak valid.")

    def _set_total(self, total):
        self.__total = total

    def _get_total(self):
        return self.__total

    def _set_lunas(self):
        self.__status = "Lunas"

    @abstractmethod
    def proses_bayar(self, total, nominal=None):
        raise NotImplementedError

    def info(self):
        return f"Status Pembayaran: {self.__status}"


class PembayaranTunai(Pembayaran):
    def __init__(self, id_bayar=None):
        super().__init__(id_bayar)
        self.__uang_diterima = 0

    @property
    def uang_diterima(self):
        return self.__uang_diterima

    def proses_bayar(self, total, nominal=None):
        self._pastikan_belum_lunas()
        self._cek_total(total)

        if nominal is None:
            raise ValueError("Nominal uang harus diisi.")

        self._cek_nominal(nominal)

        if nominal < total:
            raise UangKurangError(
                f"Uang kurang: total Rp{total:,}, dibayar Rp{nominal:,}."
            )

        self._set_total(total)
        self.__uang_diterima = nominal
        self._set_lunas()

        return self.hitung_kembalian()

    def hitung_kembalian(self):
        return self.__uang_diterima - self._get_total()

    def info(self):
        return (
            f"Metode Pembayaran : Tunai\n"
            f"Uang Diterima     : Rp{self.__uang_diterima:,}\n"
            f"Kembalian         : Rp{self.hitung_kembalian():,}\n"
            f"{super().info()}"
        )


class PembayaranQRIS(Pembayaran):
    def __init__(self, id_bayar=None, provider="QRIS"):
        super().__init__(id_bayar)

        if not isinstance(provider, str) or not provider.strip():
            raise ValueError("Provider tidak boleh kosong.")

        self.__provider = provider.strip()
        self.__kode_qr = f"QR-{self.__provider.upper()}-{id_bayar}"

    @property
    def provider(self):
        return self.__provider

    @property
    def kode_qr(self):
        return self.__kode_qr

    def proses_bayar(self, total, nominal=None):
        self._pastikan_belum_lunas()
        self._cek_total(total)

        if nominal is not None:
            self._cek_nominal(nominal)

            if nominal < total:
                raise UangKurangError(
                    f"Uang kurang: total Rp{total:,}, dibayar Rp{nominal:,}."
                )

        self._set_total(total)
        self._set_lunas()

        return 0

    def info(self):
        return (
            f"Metode Pembayaran : QRIS\n"
            f"Provider          : {self.__provider}\n"
            f"Kode QR           : {self.__kode_qr}\n"
            f"{super().info()}"
        )


class PembayaranDebit(Pembayaran):
    def __init__(self, id_bayar=None, nomor_kartu=None, bank=None):
        super().__init__(id_bayar)

        if nomor_kartu is not None:
            if (
                not isinstance(nomor_kartu, str)
                or not nomor_kartu.isdigit()
                or not 12 <= len(nomor_kartu) <= 19
            ):
                raise ValueError("Nomor kartu harus 12-19 digit angka.")

        if bank is not None:
            if not isinstance(bank, str) or not bank.strip():
                raise ValueError("Bank tidak boleh kosong.")

        self.__nomor_kartu = nomor_kartu
        self.__bank = bank.strip() if bank else None

    @property
    def bank(self):
        return self.__bank

    @property
    def nomor_kartu_tersamar(self):
        if self.__nomor_kartu is None:
            return "-"

        return (
            "*" * (len(self.__nomor_kartu) - 4)
            + self.__nomor_kartu[-4:]
        )

    def proses_bayar(self, total, nominal=None):
        self._pastikan_belum_lunas()
        self._cek_total(total)

        if nominal is not None:
            self._cek_nominal(nominal)

            if nominal < total:
                raise UangKurangError(
                    f"Uang kurang: total Rp{total:,}, dibayar Rp{nominal:,}."
                )

        self._set_total(total)
        self._set_lunas()

        return 0

    def info(self):
        return (
            f"Metode Pembayaran : Debit\n"
            f"Bank              : {self.__bank or '-'}\n"
            f"Nomor Kartu       : {self.nomor_kartu_tersamar}\n"
            f"{super().info()}"
        )
