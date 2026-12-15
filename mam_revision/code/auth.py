
import hmac
import secrets
import streamlit as st


# =========================================================
# LOGIN ADMIN
# =========================================================

def cek_login():
    return st.session_state.get("admin_login", False)


def logout_admin():
    st.session_state["admin_login"] = False
    st.session_state["peran_staf"] = None
    st.session_state["mode_akses"] = None


def _ambil_kredensial_admin():
    """
    Mengambil akun admin dari secrets.toml.
    Jika file konfigurasi tidak tersedia atau nilainya kosong,
    gunakan akun bawaan agar admin tetap bisa login.
    """
    username_default = "admin"
    password_default = "mam12345"

    try:
        data_admin = st.secrets.get("admin", {})
        username = data_admin.get("username")
        password = data_admin.get("password")
    except Exception:
        username = None
        password = None

    return (
        str(username).strip() if username else username_default,
        str(password) if password else password_default
    )


def _ambil_kredensial_kasir():
    """Mengambil akun kasir dari secrets.toml atau memakai akun bawaan."""
    username_default = "kasir"
    password_default = "kasir12345"
    try:
        data_kasir = st.secrets.get("kasir", {})
        username = data_kasir.get("username")
        password = data_kasir.get("password")
    except Exception:
        username = None
        password = None
    return (
        str(username).strip() if username else username_default,
        str(password) if password else password_default
    )


# =========================================================
# SESI PELANGGAN
# =========================================================

def cek_login_pelanggan():
    return (
        st.session_state.get("pelanggan_login", False)
        and st.session_state.get("data_pelanggan") is not None
    )


def logout_pelanggan():
    """Mengakhiri sesi pelanggan."""
    st.session_state["pelanggan_login"] = False

    st.session_state.pop("data_pelanggan", None)
    st.session_state.pop("pesanan_pelanggan_aktif", None)
    st.session_state.pop("riwayat_pelanggan_sesi", None)
    st.session_state.pop("pesanan_pelanggan_selesai", None)
    st.session_state.pop("menu_pelanggan", None)
    st.session_state.pop("nomor_meja_pelanggan", None)
    st.session_state.pop("keranjang_takeaway", None)

    st.session_state["mode_akses"] = None


# =========================================================
# HALAMAN AWAL
# =========================================================

def tampilkan_login():
    if "mode_akses" not in st.session_state:
        st.session_state["mode_akses"] = None

    mode = st.session_state["mode_akses"]

    st.title("🍽️ Restoran MAM")
    st.caption("Selamat datang! Silakan pilih akses untuk melanjutkan.")

    # -----------------------------------------------------
    # PILIHAN AKSES
    # -----------------------------------------------------

    if mode is None:
        kolom_admin, kolom_kasir, kolom_pelanggan = st.columns(3, gap="large")

        with kolom_admin:
            with st.container(border=True):
                st.markdown("## 🔐 Manager Restaurant")
                st.write(
                    "Akses pengelola restoran untuk mengatur menu, "
                    "transaksi, dan laporan."
                )

                if st.button(
                    "Masuk sebagai Manager Restaurant",
                    type="primary",
                    use_container_width=True
                ):
                    st.session_state["mode_akses"] = "admin"
                    st.rerun()

        with kolom_kasir:
            with st.container(border=True):
                st.markdown("## 🧾 Kasir")
                st.write("Akses untuk menerima pesanan Take Away dan memproses pembayaran.")
                if st.button("Masuk sebagai Kasir", use_container_width=True):
                    st.session_state["mode_akses"] = "kasir"
                    st.rerun()

        with kolom_pelanggan:
            with st.container(border=True):
                st.markdown("## 🛍️ Pelanggan")
                st.write(
                    "Mulai pesan makanan dan minuman tanpa "
                    "perlu membuat akun."
                )

                if st.button(
                    "Mulai Pesan",
                    type="primary",
                    use_container_width=True
                ):
                    st.session_state["mode_akses"] = "pelanggan"
                    st.rerun()

        return

    # -----------------------------------------------------
    # FORM LOGIN MANAGER RESTAURANT
    # -----------------------------------------------------

    if mode == "admin":
        st.subheader("🔐 Login Manager Restaurant")
        st.caption("Masukkan akun Manager Restaurant.")

        username_admin, password_admin = _ambil_kredensial_admin()

        if not username_admin or not password_admin:
            st.error("Konfigurasi akun Manager Restaurant belum tersedia.")
            st.info(
                "Periksa file .streamlit/secrets.toml "
                "dan isi akun Manager Restaurant terlebih dahulu."
            )

        else:
            with st.form("form_login_admin"):
                username = st.text_input("Username Manager Restaurant")

                password = st.text_input(
                    "Password Manager Restaurant",
                    type="password"
                )

                masuk = st.form_submit_button(
                    "Login Manager Restaurant",
                    type="primary",
                    use_container_width=True
                )

            if masuk:
                username_cocok = hmac.compare_digest(
                    username,
                    str(username_admin)
                )

                password_cocok = hmac.compare_digest(
                    password,
                    str(password_admin)
                )

                if username_cocok and password_cocok:
                    st.session_state["admin_login"] = True
                    st.session_state["peran_staf"] = "manager"
                    st.session_state["pelanggan_login"] = False
                    st.session_state["mode_akses"] = None

                    st.session_state.pop(
                        "data_pelanggan",
                        None
                    )

                    st.rerun()

                else:
                    st.error("Username atau password Manager Restaurant salah.")

        if st.button("← Kembali"):
            st.session_state["mode_akses"] = None
            st.rerun()

        return

    # -----------------------------------------------------
    # FORM LOGIN KASIR
    # -----------------------------------------------------

    if mode == "kasir":
        st.subheader("🧾 Login Kasir")
        st.caption("Masukkan akun kasir untuk menerima pesanan dan pembayaran.")
        username_kasir, password_kasir = _ambil_kredensial_kasir()
        with st.form("form_login_kasir"):
            username = st.text_input("Username Kasir")
            password = st.text_input("Password Kasir", type="password")
            masuk = st.form_submit_button("Login Kasir", type="primary", use_container_width=True)
        if masuk:
            if (hmac.compare_digest(username, username_kasir)
                    and hmac.compare_digest(password, password_kasir)):
                st.session_state["admin_login"] = True
                st.session_state["peran_staf"] = "kasir"
                st.session_state["pelanggan_login"] = False
                st.session_state["mode_akses"] = None
                st.session_state.pop("data_pelanggan", None)
                st.rerun()
            else:
                st.error("Username atau password kasir salah.")
        if st.button("← Kembali"):
            st.session_state["mode_akses"] = None
            st.rerun()
        return

    # -----------------------------------------------------
    # FORM MULAI PESAN PELANGGAN
    # -----------------------------------------------------

    if mode == "pelanggan":
        st.subheader("🛍️ Mulai Pesan")
        st.caption(
            "Isi nama pelanggan. Nomor HP boleh dikosongkan."
        )

        with st.form("form_mulai_pelanggan"):
            nama = st.text_input(
                "Nama Lengkap",
                placeholder="Contoh: Meita"
            )

            no_hp = st.text_input(
                "Nomor HP (Opsional)",
                placeholder="08xxxxxxxxxx"
            )

            mulai = st.form_submit_button(
                "Lanjutkan ke Menu",
                type="primary",
                use_container_width=True
            )

        if mulai:
            nama = nama.strip()
            no_hp = no_hp.strip()

            if len(nama) < 2:
                st.error("Nama minimal 2 karakter.")

            elif no_hp and (
                not no_hp.isdigit()
                or not 8 <= len(no_hp) <= 15
            ):
                st.error(
                    "Nomor HP harus terdiri dari 8-15 digit angka."
                )

            else:
                id_pelanggan = (
                    "P-" + secrets.token_hex(4).upper()
                )

                st.session_state["admin_login"] = False
                st.session_state["pelanggan_login"] = True

                st.session_state["data_pelanggan"] = {
                    "id_pelanggan": id_pelanggan,
                    "nama": nama,
                    "no_hp": no_hp or None,
                }

                st.session_state["riwayat_pelanggan_sesi"] = []
                st.session_state["pesanan_pelanggan_selesai"] = None

                st.session_state.pop(
                    "pesanan_pelanggan_aktif",
                    None
                )

                st.session_state["mode_akses"] = None
                st.rerun()

        if st.button("← Kembali"):
            st.session_state["mode_akses"] = None
            st.rerun()
