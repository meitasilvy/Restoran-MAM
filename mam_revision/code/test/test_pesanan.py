import io
import unittest
from contextlib import redirect_stdout

from models.meja import Meja
from models.menu import Makanan, Minuman, StokHabisError
from models.pelanggan import Pelanggan
from models.pembayaran import PembayaranDebit, PembayaranTunai, UangKurangError
from models.pesanan import ItemTidakDitemukanError, Pesanan, PesananError


class TestPesanan(unittest.TestCase):
    def setUp(self):
        self.nasi = Makanan(1, "Nasi Goreng", 15000, 5)
        self.teh = Minuman(4, "Es Teh", 5000, 5)
        self.pelanggan = Pelanggan("P001", "Meita", "0812")
        self.meja = Meja(1, 4)
        self.meja.pesan_meja()
        self.pesanan = Pesanan("PES001", self.pelanggan, self.meja)

    def test_pesanan_baru(self):
        self.assertEqual(self.pesanan.status, "Belum Dibayar")
        self.assertEqual(self.pesanan.detail_pesanan, [])
        self.assertEqual(self.pesanan.hitung_subtotal(), 0)

    def test_tambah_item_mengurangi_stok(self):
        self.pesanan.tambah_item(self.nasi, 2, None, 1)
        self.assertEqual(self.nasi.stok, 3)
        self.assertEqual(len(self.pesanan.detail_pesanan), 1)

    def test_item_sama_digabung(self):
        self.pesanan.tambah_item(self.nasi, 1, None, 1)
        self.pesanan.tambah_item(self.nasi, 2, None, 1)
        self.assertEqual(len(self.pesanan.detail_pesanan), 1)
        self.assertEqual(self.pesanan.detail_pesanan[0].jumlah, 3)

    def test_pilihan_berbeda_tidak_digabung(self):
        self.pesanan.tambah_item(self.nasi, 1, None, 0)
        self.pesanan.tambah_item(self.nasi, 1, None, 3)
        self.assertEqual(len(self.pesanan.detail_pesanan), 2)

    def test_stok_tidak_cukup(self):
        with self.assertRaises(StokHabisError):
            self.pesanan.tambah_item(self.nasi, 99, None, 0)
        self.assertEqual(self.pesanan.detail_pesanan, [])
        self.assertEqual(self.nasi.stok, 5)

    def test_jumlah_tidak_valid(self):
        with self.assertRaises(ValueError):
            self.pesanan.tambah_item(self.nasi, 0, None, 0)

    def test_hapus_item_mengembalikan_stok(self):
        self.pesanan.tambah_item(self.nasi, 2, None, 0)
        self.pesanan.hapus_item(self.nasi)
        self.assertEqual(self.nasi.stok, 5)
        self.assertEqual(self.pesanan.detail_pesanan, [])

    def test_hapus_item_yang_tidak_ada(self):
        with self.assertRaises(ItemTidakDitemukanError):
            self.pesanan.hapus_item(self.teh)

    def test_subtotal_pajak_total(self):
        self.pesanan.tambah_item(self.nasi, 2, None, 0)
        self.pesanan.tambah_item(self.teh, 1, "L")
        self.assertEqual(self.pesanan.hitung_subtotal(), 38000)
        self.assertEqual(self.pesanan.hitung_pajak(), 4180)
        self.assertEqual(self.pesanan.hitung_total(), 42180)

    def test_bayar_tunai_alur_lengkap(self):
        self.pesanan.tambah_item(self.nasi, 1, None, 0)
        kembalian = self.pesanan.bayar(PembayaranTunai("B1"), 20000)
        self.assertEqual(kembalian, 20000 - 16650)
        self.assertEqual(self.pesanan.status, "Lunas")
        self.assertTrue(self.meja.is_tersedia())
        self.assertEqual(self.pelanggan.lihat_riwayat(), [self.pesanan])

    def test_bayar_uang_kurang_pesanan_tetap_belum_dibayar(self):
        self.pesanan.tambah_item(self.nasi, 1, None, 0)
        with self.assertRaises(UangKurangError):
            self.pesanan.bayar(PembayaranTunai("B1"), 5000)
        self.assertEqual(self.pesanan.status, "Belum Dibayar")
        self.assertFalse(self.meja.is_tersedia())
        self.assertEqual(self.pelanggan.lihat_riwayat(), [])

    def test_bayar_pesanan_kosong(self):
        with self.assertRaises(PesananError):
            self.pesanan.bayar(PembayaranTunai("B1"), 1000)

    def test_pesanan_lunas_tidak_bisa_diubah(self):
        self.pesanan.tambah_item(self.nasi, 1, None, 0)
        self.pesanan.bayar(PembayaranDebit("B1", "1234567890123456", "BCA"))
        with self.assertRaises(PesananError):
            self.pesanan.tambah_item(self.teh, 1, "M")
        with self.assertRaises(PesananError):
            self.pesanan.hapus_item(self.nasi)
        with self.assertRaises(PesananError):
            self.pesanan.bayar(PembayaranTunai("B2"), 99999)

    def test_cetak_struk(self):
        self.pesanan.tambah_item(self.nasi, 1, None, 2)
        keluaran = io.StringIO()
        with redirect_stdout(keluaran):
            self.pesanan.cetak_struk()
        teks = keluaran.getvalue()
        self.assertIn("STRUK PESANAN", teks)
        self.assertIn("Nasi Goreng", teks)
        self.assertIn("Pajak 11%", teks)


if __name__ == "__main__":
    unittest.main()
