import streamlit as st
import requests
import pandas as pd

GATEWAY = "http://localhost:8000"

st.set_page_config(page_title="System Klient", layout="wide")
st.title("Klient Systemu Mikroserwisowego")

# Session state dla logowania
if 'token' not in st.session_state:
    st.session_state.token = None
if 'username' not in st.session_state:
    st.session_state.username = None

menu = ["Logowanie/Rejestracja", "Magazyn (CRUD)", "Logi Systemowe"]
choice = st.sidebar.selectbox("Menu", menu)

# --- 1. Logowanie ---
if choice == "Logowanie/Rejestracja":
    st.subheader("Autoryzacja")
    tab1, tab2 = st.tabs(["Logowanie", "Rejestracja"])
    
    with tab1:
        l_user = st.text_input("Użytkownik", key="l_u")
        l_pass = st.text_input("Hasło", type="password", key="l_p")
        if st.button("Zaloguj"):
            res = requests.post(f"{GATEWAY}/auth/login", json={"username": l_user, "password": l_pass})
            if res.status_code == 200:
                st.success(f"Zalogowano jako {l_user}")
                st.session_state.token = res.json()["access_token"]
                st.session_state.username = l_user
            else:
                st.error("Błąd logowania")

    with tab2:
        r_user = st.text_input("Użytkownik", key="r_u")
        r_pass = st.text_input("Hasło", type="password", key="r_p")
        if st.button("Zarejestruj"):
            res = requests.post(f"{GATEWAY}/auth/register", json={"username": r_user, "password": r_pass})
            if res.status_code == 200:
                st.success("Konto utworzone!")
            else:
                st.error("Błąd rejestracji")

# --- 2. Aplikacja (CRUD) ---
elif choice == "Magazyn (CRUD)":
    st.subheader("Zarządzanie Produktami")
    
    # Pobieranie danych (Publiczne GET)
    try:
        res = requests.get(f"{GATEWAY}/app/products")
        if res.status_code == 200:
            data = res.json()
            if data:
                df = pd.DataFrame(data)
                st.dataframe(df, use_container_width=True)
            else:
                st.info("Magazyn pusty")
        else:
            st.error("Błąd pobierania danych")
    except:
        st.error("Gateway nie odpowiada")

    st.divider()
    
    # Sekcja dodawania/usuwania (Wymaga tokena)
    if st.session_state.token:
        col1, col2 = st.columns(2)
        headers = {"Authorization": f"Bearer {st.session_state.token}"}
        
        with col1:
            st.write("Dodaj Produkt")
            n_name = st.text_input("Nazwa")
            n_qty = st.number_input("Ilość", min_value=1)
            if st.button("Dodaj"):
                r = requests.post(f"{GATEWAY}/app/products", json={"name": n_name, "quantity": n_qty}, headers=headers)
                if r.status_code == 200:
                    st.success("Dodano!")
                    st.rerun()
                else:
                    st.error(f"Błąd: {r.text}")

        with col2:
            st.write("Usuń Produkt")
            d_id = st.number_input("ID do usunięcia", min_value=1)
            if st.button("Usuń"):
                r = requests.delete(f"{GATEWAY}/app/products/{d_id}", headers=headers)
                if r.status_code == 200:
                    st.success("Usunięto!")
                    st.rerun()
                else:
                    st.error(f"Błąd: {r.text}")
    else:
        st.warning("Zaloguj się, aby edytować dane.")

# --- 3. Logi ---
elif choice == "Logi Systemowe":
    st.subheader("Dziennik Zdarzeń")
    if st.button("Odśwież Logi"):
        try:
            res = requests.get(f"{GATEWAY}/logs/logs")
            if res.status_code == 200:
                st.table(res.json())
            else:
                st.error("Błąd pobierania logów")
        except:
             st.error("Gateway nie odpowiada")