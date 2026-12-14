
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
    st.session_state["mode_akses"] = None


def _ambil_kredensial_admin():
    """Mengambil username dan password admin dari secrets.toml."""
    try:
        data_admin = st.secrets.get("admin", {})
    except Exception:
        return None, None

    return (
        data_admin.get("username"),
        data_admin.get("password")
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
        kolom_admin, kolom_pelanggan = st.columns(2, gap="large")

        with kolom_admin:
            with st.container(border=True):
                st.markdown("## 🔐 Admin")
                st.write(
                    "Akses khusus pengelola restoran untuk "
                    "mengatur menu, transaksi, dan laporan."
                )

                if st.button(
                    "Masuk sebagai Admin",
                    type="primary",
                    use_container_width=True
                ):
                    st.session_state["mode_akses"] = "admin"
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
    # FORM LOGIN ADMIN
    # -----------------------------------------------------

    if mode == "admin":
        st.subheader("🔐 Login Admin")
        st.caption("Masukkan username dan password admin.")

        username_admin, password_admin = _ambil_kredensial_admin()

        if not username_admin or not password_admin:
            st.error("Konfigurasi akun admin belum tersedia.")
            st.info(
                "Periksa file .streamlit/secrets.toml "
                "dan isi akun admin terlebih dahulu."
            )

        else:
            with st.form("form_login_admin"):
                username = st.text_input("Username Admin")

                password = st.text_input(
                    "Password Admin",
                    type="password"
                )

                masuk = st.form_submit_button(
                    "Login Admin",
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
                    st.session_state["pelanggan_login"] = False
                    st.session_state["mode_akses"] = None

                    st.session_state.pop(
                        "data_pelanggan",
                        None
                    )

                    st.rerun()

                else:
                    st.error("Username atau password admin salah.")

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
