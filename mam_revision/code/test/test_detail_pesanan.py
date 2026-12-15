import unittest

from models.detail_pesanan import DetailPesanan
from models.menu import Makanan, Minuman


class TestDetailPesanan(unittest.TestCase):
    def setUp(self):
        self.nasi = Makanan(1, "Nasi Goreng", 15000, 10)
        self.teh = Minuman(4, "Es Teh", 5000, 10)

    def test_total_makanan(self):
        detail = DetailPesanan(self.nasi, 3, None, 1)
        self.assertEqual(detail.get_total(), 45000)

    def test_total_minuman_per_ukuran(self):
        self.assertEqual(DetailPesanan(self.teh, 2, "S").get_total(), 6000)
        self.assertEqual(DetailPesanan(self.teh, 2, "M").get_total(), 10000)
        self.assertEqual(DetailPesanan(self.teh, 2, "L").get_total(), 16000)

    def test_ubah_jumlah(self):
        detail = DetailPesanan(self.nasi, 1)
        detail.jumlah = 4
        self.assertEqual(detail.get_total(), 60000)

    def test_jumlah_tidak_valid(self):
        with self.assertRaises(ValueError):
            DetailPesanan(self.nasi, 0)
        with self.assertRaises(ValueError):
            DetailPesanan(self.nasi, 1).jumlah = -2


if __name__ == "__main__":
    unittest.main()
