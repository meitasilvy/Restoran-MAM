import unittest

from models.pelanggan import Pelanggan


class TestPelanggan(unittest.TestCase):
    def setUp(self):
        self.pelanggan = Pelanggan("P001", "Meita", "0812")

    def test_atribut(self):
        self.assertEqual(self.pelanggan.id_pelanggan, "P001")
        self.assertEqual(self.pelanggan.nama, "Meita")
        self.assertEqual(self.pelanggan.no_hp, "0812")

    def test_riwayat_awal_kosong(self):
        self.assertEqual(self.pelanggan.lihat_riwayat(), [])

    def test_tambah_riwayat(self):
        self.pelanggan.tambah_riwayat("PES001")
        self.pelanggan.tambah_riwayat("PES002")
        self.assertEqual(self.pelanggan.lihat_riwayat(), ["PES001", "PES002"])

    def test_lihat_riwayat_mengembalikan_salinan(self):
        self.pelanggan.tambah_riwayat("PES001")
        self.pelanggan.lihat_riwayat().clear()
        self.assertEqual(len(self.pelanggan.lihat_riwayat()), 1)


if __name__ == "__main__":
    unittest.main()