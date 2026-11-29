class Pelanggan:
    def __init__(self, id_pelanggan=None, nama=None, no_hp=None):
        self.__id_pelanggan = id_pelanggan
        self.__nama = nama
        self.__no_hp = no_hp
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
        self.__riwayat_pesanan.append(pesanan)

    def lihat_riwayat(self):
        return list(self.__riwayat_pesanan)
