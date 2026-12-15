import unittest

from models.pembayaran import (
    Pembayaran,
    PembayaranDebit,
    PembayaranQRIS,
    PembayaranTunai,
    UangKurangError,
)


class TestPembayaran(unittest.TestCase):
    def test_pembayaran_adalah_abstract(self):
        with self.assertRaises(TypeError):
            Pembayaran("B1")

    def test_tunai_dengan_kembalian(self):
        bayar = PembayaranTunai("B1")
        self.assertEqual(bayar.status, "Belum Lunas")
        self.assertEqual(bayar.proses_bayar(40000, 50000), 10000)
        self.assertEqual(bayar.status, "Lunas")
        self.assertEqual(bayar.total, 40000)
        self.assertEqual(bayar.hitung_kembalian(), 10000)

    def test_tunai_uang_pas(self):
        bayar = PembayaranTunai("B1")
        self.assertEqual(bayar.proses_bayar(40000, 40000), 0)

    def test_tunai_uang_kurang(self):
        bayar = PembayaranTunai("B1")
        with self.assertRaises(UangKurangError):
            bayar.proses_bayar(40000, 30000)
        self.assertEqual(bayar.status, "Belum Lunas")
        self.assertEqual(bayar.uang_diterima, 0)

    def test_tunai_nominal_kosong(self):
        with self.assertRaises(ValueError):
            PembayaranTunai("B1").proses_bayar(40000)

    def test_total_negatif(self):
        with self.assertRaises(ValueError):
            PembayaranTunai("B1").proses_bayar(-1, 0)

    def test_qris(self):
        bayar = PembayaranQRIS("B2", "GoPay")
        self.assertIn("GOPAY", bayar.kode_qr)
        self.assertEqual(bayar.proses_bayar(25000), 0)
        self.assertEqual(bayar.status, "Lunas")
        self.assertIn("GoPay", bayar.info())

    def test_qris_uang_kurang(self):
        bayar = PembayaranQRIS("B2", "OVO")
        with self.assertRaises(UangKurangError):
            bayar.proses_bayar(25000, 1000)
        self.assertEqual(bayar.status, "Belum Lunas")

    def test_qris_provider_kosong(self):
        with self.assertRaises(ValueError):
            PembayaranQRIS("B2", "  ")

    def test_debit_nomor_kartu_tersamar(self):
        bayar = PembayaranDebit("B3", "1234567890123456", "BCA")
        self.assertEqual(bayar.proses_bayar(30000), 0)
        self.assertEqual(bayar.status, "Lunas")
        self.assertTrue(bayar.nomor_kartu_tersamar.endswith("3456"))
        self.assertNotIn("1234567890", bayar.info())

    def test_debit_data_tidak_valid(self):
        with self.assertRaises(ValueError):
            PembayaranDebit("B3", "123", "BCA")
        with self.assertRaises(ValueError):
            PembayaranDebit("B3", "1234567890123456", "  ")

    def test_polimorfisme_proses_bayar_dan_info(self):
        semua = [
            PembayaranTunai("1"),
            PembayaranQRIS("2", "Dana"),
            PembayaranDebit("3", "1234567890123456", "BNI"),
        ]
        for bayar in semua:
            bayar.proses_bayar(1000, 1000)
            self.assertEqual(bayar.status, "Lunas")
            self.assertIsInstance(bayar.info(), str)


if __name__ == "__main__":
    unittest.main()
