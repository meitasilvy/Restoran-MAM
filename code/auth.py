import hmac
import streamlit as st


def cek_login():
    """Memeriksa status login admin."""
    return st.session_state.get("admin_login", False)


def logout_admin():
    """Mengakhiri sesi login admin."""
    st.session_state["admin_login"] = False


def _ambil_kredensial_admin():
    """Mengambil username dan password dari secrets.toml."""
    try:
        data_admin = st.secrets.get("admin", {})
    except Exception:
        return None, None

    return data_admin.get("username"), data_admin.get("password")


def tampilkan_login():
    """Menampilkan halaman login admin."""
    st.title("Login Admin MAM")
    st.caption("Silakan login untuk membuka aplikasi kasir.")

    username_admin, password_admin = _ambil_kredensial_admin()

    if not username_admin or not password_admin:
        st.error("Konfigurasi akun admin belum tersedia.")
        st.info(
            "Periksa file .streamlit/secrets.toml "
            "dan isi akun admin terlebih dahulu."
        )
        return

    with st.form("form_login_admin"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        masuk = st.form_submit_button(
            "Login",
            type="primary",
            use_container_width=True
        )


    if masuk:
        username_cocok = hmac.compare_digest(
            username, str(username_admin)
        )
        password_cocok = hmac.compare_digest(
            password, str(password_admin)
        )

        if not username_cocok:
            st.error("Username salah.")
        elif not password_cocok:
            st.error("Password salah.")
        else:
            st.session_state["admin_login"] = True
            st.rerun()
