import os
import json
import time
import tempfile
import threading
from datetime import datetime
from io import BytesIO
from zipfile import BadZipFile

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from models.menu import Makanan, Minuman
from models.meja import Meja


FOLDER_DATABASE = os.path.dirname(os.path.abspath(__file__))
FILE_DATABASE = os.path.join(FOLDER_DATABASE, "restoran.xlsx")

NAMA_SHEET_MENU = "Menu"
NAMA_SHEET_MEJA = "Meja"
NAMA_SHEET_TRANSAKSI = "Transaksi"
NAMA_SHEET_DETAIL = "Detail Transaksi"
NAMA_SHEET_PESANAN_MASUK = "Pesanan Masuk"

# Pengaman proses baca dan simpan dalam satu proses aplikasi.
KUNCI_DATABASE = threading.RLock()


def format_worksheet(worksheet):
    warna_header = PatternFill(fill_type="solid", fgColor="718B72")

    for cell in worksheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = warna_header
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions

    for kolom in worksheet.columns:
        panjang = max(
            len(str(cell.value or ""))
            for cell in kolom
        )

        huruf = get_column_letter(kolom[0].column)

        worksheet.column_dimensions[huruf].width = min(
            max(panjang + 4, 12),
            35
        )


def simpan_workbook_aman(workbook):
    """
    Menyimpan workbook ke file sementara terlebih dahulu.
    File utama hanya diganti setelah file sementara berhasil dibuat.
    """
    file_sementara = None

    with KUNCI_DATABASE:
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                suffix=".xlsx",
                prefix="restoran_",
                dir=FOLDER_DATABASE,
                delete=False
            ) as file:
                file_sementara = file.name

            workbook.save(file_sementara)
            os.replace(file_sementara, FILE_DATABASE)

        except Exception:
            if file_sementara and os.path.exists(file_sementara):
                os.remove(file_sementara)

            raise


def buat_database():
    with KUNCI_DATABASE:
        if os.path.exists(FILE_DATABASE):
            return

        workbook = Workbook()

        sheet_menu = workbook.active
        sheet_menu.title = NAMA_SHEET_MENU
        sheet_menu.append([
            "ID Menu",
            "Nama Menu",
            "Kategori",
            "Harga",
            "Stok",
            "Deskripsi"
        ])

        sheet_meja = workbook.create_sheet(NAMA_SHEET_MEJA)
        sheet_meja.append([
            "Nomor Meja",
            "Kapasitas",
            "Status"
        ])

        sheet_transaksi = workbook.create_sheet(NAMA_SHEET_TRANSAKSI)
        sheet_transaksi.append([
            "ID Transaksi",
            "Tanggal",
            "Pelanggan",
            "Nomor HP",
            "Nomor Meja",
            "Metode Pembayaran",
            "Subtotal",
            "Pajak",
            "Total"
        ])

        sheet_detail = workbook.create_sheet(NAMA_SHEET_DETAIL)
        sheet_detail.append([
            "ID Transaksi",
            "ID Menu",
            "Nama Menu",
            "Jumlah",
            "Harga",
            "Subtotal",
            "Ukuran",
            "Tingkat Pedas"
        ])

        sheet_masuk = workbook.create_sheet(NAMA_SHEET_PESANAN_MASUK)
        sheet_masuk.append([
            "ID Pesanan", "Tanggal", "Nama Pelanggan", "Nomor HP",
            "Metode Pembayaran", "Status", "Daftar Item JSON",
            "Subtotal", "Pajak", "Total"
        ])

        for worksheet in workbook.worksheets:
            format_worksheet(worksheet)

        try:
            simpan_workbook_aman(workbook)
        finally:
            workbook.close()


def buat_database_jika_belum_ada():
    if not os.path.exists(FILE_DATABASE):
        buat_database()


def buka_database():
    buat_database_jika_belum_ada()

    # Memberi kesempatan jika file sedang disinkronkan.
    error_terakhir = None

    for percobaan in range(3):
        try:
            with KUNCI_DATABASE:
                return load_workbook(FILE_DATABASE)

        except (BadZipFile, PermissionError, OSError) as error:
            error_terakhir = error

            if percobaan < 2:
                time.sleep(0.3)

    raise error_terakhir


def inisialisasi_data_awal():
    buat_database_jika_belum_ada()

    workbook = buka_database()
    ada_perubahan = False

    try:
        sheet_menu = workbook[NAMA_SHEET_MENU]
        sheet_meja = workbook[NAMA_SHEET_MEJA]

        if NAMA_SHEET_PESANAN_MASUK not in workbook.sheetnames:
            sheet_masuk = workbook.create_sheet(NAMA_SHEET_PESANAN_MASUK)
            sheet_masuk.append([
                "ID Pesanan", "Tanggal", "Nama Pelanggan", "Nomor HP",
                "Metode Pembayaran", "Status", "Daftar Item JSON",
                "Subtotal", "Pajak", "Total"
            ])
            ada_perubahan = True

        if sheet_menu.max_row <= 1:
            daftar_menu = [
                ["M01", "Nasi Goreng", "Makanan", 25000, 20, "Nasi goreng spesial"],
                ["M02", "Ayam Geprek", "Makanan", 22000, 20, "Ayam geprek sambal"],
                ["M03", "Mie Goreng", "Makanan", 20000, 20, "Mie goreng spesial"],
                ["M04", "Kentang Goreng", "Makanan", 15000, 20, "Kentang goreng"],
                ["D01", "Es Teh", "Minuman", 8000, 30, "Es teh manis"],
                ["D02", "Es Jeruk", "Minuman", 10000, 30, "Es jeruk segar"],
                ["D03", "Air Mineral", "Minuman", 5000, 30, "Air mineral"],
            ]

            for data in daftar_menu:
                sheet_menu.append(data)

            ada_perubahan = True

        if sheet_meja.max_row <= 1:
            daftar_meja = [
                [1, 2, "Tersedia"],
                [2, 4, "Tersedia"],
                [3, 6, "Tersedia"],
                [4, 8, "Tersedia"],
                [5, 10, "Tersedia"],
            ]

            for data in daftar_meja:
                sheet_meja.append(data)

            ada_perubahan = True

        # Tidak menyimpan ulang Excel jika tidak ada perubahan.
        if ada_perubahan:
            for worksheet in workbook.worksheets:
                format_worksheet(worksheet)

            simpan_workbook_aman(workbook)

    finally:
        workbook.close()


def muat_menu_excel():
    inisialisasi_data_awal()

    workbook = buka_database()

    try:
        sheet = workbook[NAMA_SHEET_MENU]

        daftar_menu = {
            "Makanan": [],
            "Minuman": []
        }

        for data in sheet.iter_rows(min_row=2, values_only=True):
            if not data or len(data) < 5:
                continue

            id_menu = data[0]
            nama = data[1]
            kategori = data[2]
            harga = data[3]
            stok = data[4]

            if not id_menu or not nama:
                continue

            if str(kategori).lower() == "makanan":
                menu = Makanan(
                    str(id_menu),
                    str(nama),
                    int(harga or 0),
                    int(stok or 0)
                )

                daftar_menu["Makanan"].append(menu)

            elif str(kategori).lower() == "minuman":
                menu = Minuman(
                    str(id_menu),
                    str(nama),
                    int(harga or 0),
                    int(stok or 0)
                )

                daftar_menu["Minuman"].append(menu)

        return daftar_menu

    finally:
        workbook.close()


def muat_meja_excel():
    inisialisasi_data_awal()

    workbook = buka_database()

    try:
        sheet = workbook[NAMA_SHEET_MEJA]
        daftar_meja = []

        for data in sheet.iter_rows(min_row=2, values_only=True):
            if not data or len(data) < 2:
                continue

            nomor = data[0]
            kapasitas = data[1]
            status = data[2] if len(data) > 2 else "Tersedia"

            if nomor is None:
                continue

            meja = Meja(int(nomor), int(kapasitas or 0))

            if str(status).lower() == "terisi":
                meja.pesan_meja()

            daftar_meja.append(meja)

        return daftar_meja

    finally:
        workbook.close()


def simpan_status_meja_excel(nomor_meja, status):
    workbook = buka_database()

    try:
        sheet = workbook[NAMA_SHEET_MEJA]
        ditemukan = False

        for baris in range(2, sheet.max_row + 1):
            if str(sheet.cell(baris, 1).value) == str(nomor_meja):
                sheet.cell(baris, 3).value = status
                ditemukan = True
                break

        if not ditemukan:
            raise ValueError("Meja tidak ditemukan.")

        format_worksheet(sheet)
        simpan_workbook_aman(workbook)

    finally:
        workbook.close()


def simpan_stok_menu_excel(id_menu, stok):
    workbook = buka_database()

    try:
        sheet = workbook[NAMA_SHEET_MENU]
        ditemukan = False

        for baris in range(2, sheet.max_row + 1):
            if str(sheet.cell(baris, 1).value) == str(id_menu):
                sheet.cell(baris, 5).value = int(stok)
                ditemukan = True
                break

        if not ditemukan:
            raise ValueError("Menu tidak ditemukan.")

        format_worksheet(sheet)
        simpan_workbook_aman(workbook)

    finally:
        workbook.close()


def tambah_menu_excel(id_menu, nama, kategori, harga, stok, deskripsi=""):
    workbook = buka_database()

    try:
        sheet = workbook[NAMA_SHEET_MENU]

        for data in sheet.iter_rows(min_row=2, values_only=True):
            if data and str(data[0]) == str(id_menu):
                raise ValueError("ID menu sudah digunakan.")

        sheet.append([
            id_menu,
            nama,
            kategori,
            harga,
            stok,
            deskripsi
        ])

        format_worksheet(sheet)
        simpan_workbook_aman(workbook)

    finally:
        workbook.close()


def ubah_menu_excel(id_menu, nama, kategori, harga, stok):
    workbook = buka_database()

    try:
        sheet = workbook[NAMA_SHEET_MENU]
        ditemukan = False

        for baris in range(2, sheet.max_row + 1):
            if str(sheet.cell(baris, 1).value) == str(id_menu):
                sheet.cell(baris, 2).value = nama
                sheet.cell(baris, 3).value = kategori
                sheet.cell(baris, 4).value = harga
                sheet.cell(baris, 5).value = stok

                ditemukan = True
                break

        if not ditemukan:
            raise ValueError("Menu tidak ditemukan.")

        format_worksheet(sheet)
        simpan_workbook_aman(workbook)

    finally:
        workbook.close()


def hapus_menu_excel(id_menu):
    workbook = buka_database()

    try:
        sheet = workbook[NAMA_SHEET_MENU]

        for baris in range(2, sheet.max_row + 1):
            if str(sheet.cell(baris, 1).value) == str(id_menu):
                data_menu = [
                    sheet.cell(baris, kolom).value
                    for kolom in range(1, 7)
                ]

                sheet.delete_rows(baris, 1)
                format_worksheet(sheet)
                simpan_workbook_aman(workbook)

                return baris, data_menu

        raise ValueError("Menu tidak ditemukan.")

    finally:
        workbook.close()


def pulihkan_menu_excel(nomor_baris, data_menu):
    workbook = buka_database()

    try:
        sheet = workbook[NAMA_SHEET_MENU]
        sheet.insert_rows(nomor_baris)

        for kolom, nilai in enumerate(data_menu, start=1):
            sheet.cell(nomor_baris, kolom).value = nilai

        format_worksheet(sheet)
        simpan_workbook_aman(workbook)

    finally:
        workbook.close()


def buat_id_transaksi_berikutnya():
    workbook = buka_database()

    try:
        sheet = workbook[NAMA_SHEET_TRANSAKSI]
        nomor_terakhir = 0

        for data in sheet.iter_rows(
            min_row=2,
            min_col=1,
            max_col=1,
            values_only=True
        ):
            nilai = data[0]

            if nilai is None:
                continue

            teks = str(nilai).strip()

            if teks.upper().startswith("O"):
                teks = teks[1:]

            if teks.isdigit():
                nomor_terakhir = max(
                    nomor_terakhir,
                    int(teks)
                )

        return f"{nomor_terakhir + 1:03d}"

    finally:
        workbook.close()


def simpan_transaksi_excel(pesanan):
    workbook = buka_database()

    try:
        sheet_transaksi = workbook[NAMA_SHEET_TRANSAKSI]
        sheet_detail = workbook[NAMA_SHEET_DETAIL]

        tanggal = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        pembayaran = pesanan.pembayaran

        sheet_transaksi.append([
            pesanan.id_pesanan,
            tanggal,
            pesanan.pelanggan.nama,
            pesanan.pelanggan.no_hp or "",
            pesanan.meja.nomor if pesanan.meja is not None else "Take Away",
            pembayaran.info(),
            pesanan.hitung_subtotal(),
            pesanan.hitung_pajak(),
            pesanan.hitung_total()
        ])

        for detail in pesanan.detail_pesanan:
            sheet_detail.append([
                pesanan.id_pesanan,
                detail.menu.id_menu,
                detail.menu.nama,
                detail.jumlah,
                detail.menu.harga,
                detail.get_total(),
                detail.ukuran or "",
                detail.tingkat_pedas
                if detail.tingkat_pedas is not None
                else ""
            ])

        for worksheet in workbook.worksheets:
            format_worksheet(worksheet)

        simpan_workbook_aman(workbook)

    finally:
        workbook.close()


def _ubah_tanggal(nilai):
    if isinstance(nilai, datetime):
        return nilai.strftime("%d-%m-%Y %H:%M:%S")

    if nilai is None:
        return ""

    teks = str(nilai)

    for format_tanggal in (
        "%d-%m-%Y %H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%d-%m-%Y"
    ):
        try:
            return datetime.strptime(
                teks,
                format_tanggal
            ).strftime("%d-%m-%Y %H:%M:%S")

        except ValueError:
            continue

    return teks


def _angka_aman(nilai):
    if nilai is None or nilai == "":
        return 0.0

    try:
        return float(nilai)

    except (ValueError, TypeError):
        return 0.0


def _normalisasi_header(nilai):
    return (
        str(nilai or "")
        .strip()
        .lower()
        .replace("_", " ")
    )


def muat_riwayat_transaksi_excel():
    workbook = buka_database()

    try:
        sheet = workbook[NAMA_SHEET_TRANSAKSI]
        daftar_transaksi = []

        header = [
            _normalisasi_header(cell.value)
            for cell in sheet[1]
        ]

        indeks = {}

        daftar_alias = {
            "id": ["id transaksi", "id pesanan", "id"],
            "tanggal": ["tanggal", "waktu", "tanggal transaksi"],
            "pelanggan": ["pelanggan", "nama pelanggan", "nama"],
            "no_hp": ["nomor hp", "no hp", "no_hp", "nomor telepon"],
            "meja": ["nomor meja", "meja"],
            "metode": ["metode pembayaran", "metode", "pembayaran"],
            "subtotal": ["subtotal"],
            "pajak": ["pajak", "ppn"],
            "total": ["total", "total pembayaran"]
        }

        for nama_field, alias_list in daftar_alias.items():
            for alias in alias_list:
                if alias in header:
                    indeks[nama_field] = header.index(alias)
                    break

        indeks_default = {
            "id": 0,
            "tanggal": 1,
            "pelanggan": 2,
            "no_hp": 3,
            "meja": 4,
            "metode": 5,
            "subtotal": 6,
            "pajak": 7,
            "total": 8
        }

        for nama_field, posisi in indeks_default.items():
            if nama_field not in indeks:
                indeks[nama_field] = posisi

        for data in sheet.iter_rows(min_row=2, values_only=True):
            if not data or len(data) <= indeks["id"]:
                continue

            id_transaksi = data[indeks["id"]]

            if not id_transaksi:
                continue

            def ambil(kunci):
                posisi = indeks[kunci]

                if posisi < len(data):
                    return data[posisi]

                return None

            metode = ambil("metode") or "-"

            subtotal = _angka_aman(ambil("subtotal"))
            pajak = _angka_aman(ambil("pajak"))
            total = _angka_aman(ambil("total"))

            daftar_transaksi.append({
                "id": str(id_transaksi),
                "tanggal": _ubah_tanggal(ambil("tanggal")),
                "pelanggan": ambil("pelanggan") or "-",
                "no_hp": ambil("no_hp") or "",
                "meja": ambil("meja") or "-",
                "metode": str(metode),
                "subtotal": subtotal,
                "pajak": pajak,
                "total": total
            })

        def kunci_urut(data):
            try:
                return datetime.strptime(
                    data["tanggal"],
                    "%d-%m-%Y %H:%M:%S"
                )

            except ValueError:
                return datetime.min

        daftar_transaksi.sort(
            key=kunci_urut,
            reverse=True
        )

        return daftar_transaksi

    finally:
        workbook.close()


def muat_detail_transaksi_excel(id_transaksi):
    workbook = buka_database()

    try:
        sheet = workbook[NAMA_SHEET_DETAIL]
        daftar_detail = []

        for data in sheet.iter_rows(min_row=2, values_only=True):
            if not data:
                continue

            def ambil(indeks, default=None):
                if indeks < len(data):
                    nilai = data[indeks]

                    if nilai is not None:
                        return nilai

                return default

            id_data = ambil(0)

            if id_data is None:
                continue

            if str(id_data).strip() != str(id_transaksi).strip():
                continue

            id_menu = ambil(1, "")
            nama_menu = ambil(2, "Menu tidak diketahui")
            jumlah = int(_angka_aman(ambil(3, 0)))
            harga = _angka_aman(ambil(4, 0))

            subtotal = ambil(5)

            if subtotal is None:
                subtotal = harga * jumlah
            else:
                subtotal = _angka_aman(subtotal)

            ukuran = ambil(6, "")
            tingkat_pedas = ambil(7, "")

            daftar_detail.append({
                "id_transaksi": id_data,
                "id_menu": id_menu,
                "nama_menu": nama_menu,
                "jumlah": jumlah,
                "harga": harga,
                "subtotal": subtotal,
                "ukuran": ukuran,
                "tingkat_pedas": tingkat_pedas
            })

        return daftar_detail

    finally:
        workbook.close()




def muat_ringkasan_dashboard_excel():
    # Mengambil seluruh riwayat transaksi
    daftar_transaksi = muat_riwayat_transaksi_excel()

    # Mengambil tanggal hari ini
    tanggal_hari_ini = datetime.now().date()

    transaksi_hari_ini = []

    # Memfilter transaksi berdasarkan tanggal
    for transaksi in daftar_transaksi:
        tanggal = transaksi["tanggal"]

        try:
            tanggal_transaksi = datetime.strptime(
                tanggal,
                "%d-%m-%Y %H:%M:%S"
            ).date()

        except (ValueError, TypeError):
            continue

        if tanggal_transaksi == tanggal_hari_ini:
            transaksi_hari_ini.append(transaksi)

    # Menghitung pendapatan hari ini
    total_pendapatan = sum(
        transaksi["total"]
        for transaksi in transaksi_hari_ini
    )

    jumlah_transaksi = len(transaksi_hari_ini)
    total_menu_terjual = 0
    penjualan_menu = {}

    # Menghitung jumlah menu yang terjual hari ini
    for transaksi in transaksi_hari_ini:
        daftar_detail = muat_detail_transaksi_excel(
            transaksi["id"]
        )

        for detail in daftar_detail:
            nama = detail["nama_menu"]
            jumlah = detail["jumlah"]

            total_menu_terjual += jumlah

            penjualan_menu[nama] = (
                penjualan_menu.get(nama, 0) + jumlah
            )

    # Menentukan menu terlaris hari ini
    menu_terlaris = (
        max(
            penjualan_menu,
            key=penjualan_menu.get
        )
        if penjualan_menu
        else "-"
    )

    return {
        "jumlah_transaksi": jumlah_transaksi,
        "total_pendapatan": total_pendapatan,
        "total_menu_terjual": total_menu_terjual,
        "rata_rata_transaksi": (
            total_pendapatan / jumlah_transaksi
            if jumlah_transaksi > 0
            else 0
        ),
        "menu_terlaris": menu_terlaris
    }

def muat_penjualan_harian_excel():
    daftar_transaksi = muat_riwayat_transaksi_excel()
    penjualan_harian = {}

    for transaksi in daftar_transaksi:
        try:
            tanggal_objek = datetime.strptime(
                transaksi["tanggal"],
                "%d-%m-%Y %H:%M:%S"
            )

        except ValueError:
            continue

        label = tanggal_objek.strftime("%d-%m-%Y")

        if label not in penjualan_harian:
            penjualan_harian[label] = {
                "tanggal": label,
                "jumlah_transaksi": 0,
                "pendapatan": 0
            }

        penjualan_harian[label]["jumlah_transaksi"] += 1
        penjualan_harian[label]["pendapatan"] += transaksi["total"]

    daftar_harian = list(penjualan_harian.values())

    daftar_harian.sort(
        key=lambda data: datetime.strptime(
            data["tanggal"],
            "%d-%m-%Y"
        )
    )

    return daftar_harian


def buat_backup_excel():
    inisialisasi_data_awal()

    with KUNCI_DATABASE:
        with open(FILE_DATABASE, "rb") as file:
            return file.read()


def pulihkan_backup_excel(file_bytes):
    file_sementara = None

    try:
        workbook = load_workbook(BytesIO(file_bytes))

        sheet_wajib = {
            NAMA_SHEET_MENU,
            NAMA_SHEET_MEJA,
            NAMA_SHEET_TRANSAKSI,
            NAMA_SHEET_DETAIL
        }

        if not sheet_wajib.issubset(set(workbook.sheetnames)):
            raise ValueError(
                "File bukan database Restoran MAM yang sesuai."
            )

        workbook.close()

        with KUNCI_DATABASE:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                suffix=".xlsx",
                prefix="restoran_pulihan_",
                dir=FOLDER_DATABASE,
                delete=False
            ) as file:
                file_sementara = file.name
                file.write(file_bytes)

            # Pastikan file hasil pemulihan benar-benar bisa dibuka.
            workbook_uji = load_workbook(file_sementara)
            workbook_uji.close()

            os.replace(file_sementara, FILE_DATABASE)
            file_sementara = None

    except ValueError:
        raise

    except Exception as error:
        raise ValueError(
            "File backup tidak valid atau tidak dapat dibuka."
        ) from error

    finally:
        if file_sementara and os.path.exists(file_sementara):
            os.remove(file_sementara)


# =========================================================
# ANTREAN PESANAN TAKE AWAY DARI PELANGGAN
# =========================================================

def tambah_pesanan_masuk_excel(data):
    """Menyimpan pesanan pelanggan agar dapat dibuka dari akun kasir."""
    inisialisasi_data_awal()
    workbook = buka_database()
    try:
        sheet = workbook[NAMA_SHEET_PESANAN_MASUK]
        if sheet.max_column < 12:
            sheet.cell(1, 11).value = "Layanan"
            sheet.cell(1, 12).value = "Meja"
        sheet.append([
            data["id"], data["tanggal"], data["nama"], data.get("no_hp", ""),
            data["metode"], data.get("status", "Menunggu Kasir"),
            json.dumps(data["items"], ensure_ascii=False),
            data["subtotal"], data["pajak"], data["total"],
            data.get("layanan", "Take Away"), data.get("meja", "")
        ])
        format_worksheet(sheet)
        simpan_workbook_aman(workbook)
    finally:
        workbook.close()

def muat_pesanan_masuk_excel():
    inisialisasi_data_awal()
    workbook = buka_database()
    try:
        sheet = workbook[NAMA_SHEET_PESANAN_MASUK]
        hasil = []
        for nomor_baris, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
            if not row or not row[0] or row[5] not in ("Menunggu Kasir", "Menunggu Cetak Kitchen"):
                continue
            try:
                items = json.loads(row[6] or "[]")
            except (TypeError, json.JSONDecodeError):
                items = []
            hasil.append({
                "baris": nomor_baris, "id": str(row[0]), "tanggal": row[1],
                "nama": row[2], "no_hp": row[3], "metode": row[4],
                "status": row[5],
                "items": items, "subtotal": row[7], "pajak": row[8], "total": row[9],
                "layanan": row[10] if len(row) > 10 and row[10] else "Take Away",
                "meja": row[11] if len(row) > 11 else ""
            })
        return hasil
    finally:
        workbook.close()

def hapus_pesanan_masuk_excel(id_pesanan):
    inisialisasi_data_awal()
    workbook = buka_database()
    try:
        sheet = workbook[NAMA_SHEET_PESANAN_MASUK]
        for nomor_baris in range(2, sheet.max_row + 1):
            if str(sheet.cell(nomor_baris, 1).value) == str(id_pesanan):
                sheet.delete_rows(nomor_baris, 1)
                break
        format_worksheet(sheet)
        simpan_workbook_aman(workbook)
    finally:
        workbook.close()
