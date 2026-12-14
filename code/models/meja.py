class MejaTerpakaiError(Exception):
    pass


class Meja:
    def __init__(self, nomor=None, kapasitas=None):
        if nomor is not None:
            if (
                not isinstance(nomor, int)
                or isinstance(nomor, bool)
                or nomor < 1
            ):
                raise ValueError("Nomor meja harus bilangan bulat minimal 1.")

        if kapasitas is not None:
            if (
                not isinstance(kapasitas, int)
                or isinstance(kapasitas, bool)
                or kapasitas < 1
            ):
                raise ValueError("Kapasitas meja harus bilangan bulat minimal 1.")

        self.__nomor = nomor
        self.__kapasitas = kapasitas
        self.__status = "Tersedia"

    @property
    def nomor(self):
        return self.__nomor

    @property
    def kapasitas(self):
        return self.__kapasitas

    @property
    def status(self):
        return self.__status

    def pesan_meja(self):
        if self.__status != "Tersedia":
            raise MejaTerpakaiError(
                f"Meja {self.__nomor} sudah terisi."
            )

        self.__status = "Terisi"

    def kosongkan_meja(self):
        self.__status = "Tersedia"

    def is_tersedia(self):
        return self.__status == "Tersedia"
