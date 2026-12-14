
class Pelanggan:
    def __init__(self, id_pelanggan=None, nama=None, no_hp=None):
        if nama is not None:
            if not isinstance(nama, str) or not nama.strip():
                raise ValueError("Nama pelanggan tidak boleh kosong.")

        if no_hp is not None:
            if not isinstance(no_hp, str) or not no_hp.strip():
                raise ValueError("Nomor HP tidak valid.")

        self.__id_pelanggan = id_pelanggan
        self.__nama = nama.strip() if isinstance(nama, str) else nama
        self.__no_hp = no_hp.strip() if isinstance(no_hp, str) else no_hp
        self.__riwayat_pesanan = []

    @property
    def id_pelanggan(self):
        return self.__id_pelanggan

    @property
    def nama(self):
        return self.__nama

    @property
    def no_hp(self):
        return self.__no_hp

    def tambah_riwayat(self, pesanan):
        if pesanan is None:
            raise ValueError("Pesanan tidak boleh kosong.")

        if pesanan not in self.__riwayat_pesanan:
            self.__riwayat_pesanan.append(pesanan)

    def hapus_riwayat(self, pesanan):
        if pesanan in self.__riwayat_pesanan:
            self.__riwayat_pesanan.remove(pesanan)

    def lihat_riwayat(self):
        return list(self.__riwayat_pesanan)
