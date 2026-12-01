import unittest

from models.meja import Meja, MejaTerpakaiError


class TestMeja(unittest.TestCase):
    def setUp(self):
        self.meja = Meja(1, 4)

    def test_awal_tersedia(self):
        self.assertTrue(self.meja.is_tersedia())
        self.assertEqual(self.meja.nomor, 1)
        self.assertEqual(self.meja.kapasitas, 4)

    def test_pesan_meja(self):
        self.meja.pesan_meja()
        self.assertFalse(self.meja.is_tersedia())
        self.assertEqual(self.meja.status, "Terisi")

    def test_pesan_meja_yang_terisi(self):
        self.meja.pesan_meja()
        with self.assertRaises(MejaTerpakaiError):
            self.meja.pesan_meja()

    def test_kosongkan_meja(self):
        self.meja.pesan_meja()
        self.meja.kosongkan_meja()
        self.assertTrue(self.meja.is_tersedia())

    def test_data_tidak_valid(self):
        with self.assertRaises(ValueError):
            Meja(0, 4)
        with self.assertRaises(ValueError):
            Meja(1, 0)


if __name__ == "__main__":
    unittest.main()
