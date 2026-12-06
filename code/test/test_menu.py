import unittest

from models.menu import Makanan, Menu, Minuman, StokHabisError


class TestMenu(unittest.TestCase):
    def setUp(self):
        self.nasi = Makanan(1, "Nasi Goreng", 15000, 10, 2)
        self.teh = Minuman(4, "Es Teh", 5000, 20, "M", True)

    def test_menu_adalah_abstract(self):
        with self.assertRaises(TypeError):
            Menu(1, "x", 1000, 1)

    def test_atribut_makanan(self):
        self.assertEqual(self.nasi.nama, "Nasi Goreng")
        self.assertEqual(self.nasi.tingkat_pedas, 2)
        self.assertEqual(self.nasi.hitung_harga(), 15000)

    def test_cek_stok(self):
        self.assertTrue(self.nasi.cek_stok(10))
        self.assertFalse(self.nasi.cek_stok(11))

    def test_kurangi_dan_tambah_stok(self):
        self.nasi.kurangi_stok(4)
        self.assertEqual(self.nasi.stok, 6)
        self.nasi.tambah_stok(2)
        self.assertEqual(self.nasi.stok, 8)

    def test_kurangi_stok_melebihi_stok(self):
        with self.assertRaises(StokHabisError):
            self.nasi.kurangi_stok(11)
        self.assertEqual(self.nasi.stok, 10)

    def test_jumlah_stok_tidak_valid(self):
        with self.assertRaises(ValueError):
            self.nasi.kurangi_stok(0)
        with self.assertRaises(ValueError):
            self.nasi.tambah_stok(-1)

    def test_data_tidak_valid(self):
        with self.assertRaises(ValueError):
            Makanan(9, "x", -1, 1)
        with self.assertRaises(ValueError):
            Makanan(9, "x", 1000, -1)
        with self.assertRaises(ValueError):
            Makanan(9, "x", 1000, 1, 5)

    def test_harga_minuman_per_ukuran(self):
        self.assertEqual(self.teh.harga_ukuran("S"), 3000)
        self.assertEqual(self.teh.harga_ukuran("M"), 5000)
        self.assertEqual(self.teh.harga_ukuran("L"), 8000)
        self.assertEqual(self.teh.hitung_harga(), 5000)
        with self.assertRaises(ValueError):
            self.teh.harga_ukuran("XL")

    def test_ukuran_minuman_tidak_valid(self):
        with self.assertRaises(ValueError):
            Minuman(9, "x", 1000, 1, "XL")

    def test_info_berisi_nama(self):
        self.assertIn("Nasi Goreng", self.nasi.info())
        self.assertIn("Es Teh", self.teh.info())


if __name__ == "__main__":
    unittest.main()
