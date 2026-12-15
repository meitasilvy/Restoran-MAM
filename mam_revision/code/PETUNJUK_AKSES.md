# Petunjuk Akses Restoran MAM

## Pelanggan
- Pilih akses **Pelanggan**.
- Pelanggan hanya dapat melihat menu, mengisi keranjang, dan memilih pembayaran QRIS atau tunai di kasir.
- Semua pesanan pelanggan menggunakan layanan **Take Away**.
- Pesanan dikirim ke sheet **Pesanan Masuk** di file `database/restoran.xlsx` dan akan tampil di halaman Kasir.

## Kasir
- Username: `kasir`
- Password awal: `kasir12345`
- Kasir dapat mengakses Dashboard, Kasir, Manajemen Menu, serta Laporan & Riwayat.
- Pada Manajemen Menu, kasir hanya dapat melihat, mencari, dan memfilter daftar menu.
- Kasir tidak dapat menambah, mengedit, atau menghapus menu.
- Setelah pembayaran diterima/dikonfirmasi, kasir menekan tombol konfirmasi untuk menyimpan transaksi dan memperbarui stok.

## Manager Restaurant
- Username: `admin`
- Password awal: `mam12345`
- Manager Restaurant memiliki akses penuh ke Dashboard, Kasir, Manajemen Menu, serta Laporan & Riwayat.
- Hanya Manager Restaurant yang dapat menambah, mengedit, dan menghapus menu.

## Catatan pembayaran
- Tunai: pelanggan membayar langsung kepada kasir.
- QRIS: alur saat ini masih simulasi. Kasir harus memeriksa pembayaran QRIS secara langsung sebelum menekan tombol konfirmasi. Aplikasi belum terhubung ke penyedia QRIS/payment gateway.

Ganti password awal pada `.streamlit/secrets.toml` sebelum aplikasi digunakan di lingkungan produksi.
