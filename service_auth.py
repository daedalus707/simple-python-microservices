from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from passlib.context import CryptContext
from jose import jwt
import sqlite3
import uvicorn

app = FastAPI()

# Konfiguracja
SECRET_KEY = "supersekretnyklucz"
ALGORITHM = "HS256"

# ZMIANA: Używamy pbkdf2_sha256, który jest bezpieczny i nie sprawia problemów na Windows
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

# Baza danych
CONN = sqlite3.connect("users.db", check_same_thread=False)
CURSOR = CONN.cursor()
CURSOR.execute("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT)")
CONN.commit()

class UserAuth(BaseModel):
    username: str
    password: str

# --- Funkcje pomocnicze ---
def verify_password(plain, hashed):
    return pwd_context.verify(plain, hashed)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_token(data: dict):
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

# --- Endpointy ---

@app.post("/register")
def register(user: UserAuth):
    print(f"--- [DEBUG] Próba rejestracji: {user.username} ---")
    
    # 1. Sprawdzenie czy user już jest (żeby uniknąć brzydkich błędów SQL)
    CURSOR.execute("SELECT username FROM users WHERE username=?", (user.username,))
    existing = CURSOR.fetchone()
    if existing:
        print(f"--- [BŁĄD] Użytkownik {user.username} już istnieje ---")
        raise HTTPException(status_code=400, detail="Użytkownik już istnieje")

    try:
        # 2. Haszowanie
        hashed = get_password_hash(user.password)
        print(f"--- [DEBUG] Hasło zahaszowane pomyślnie ---")

        # 3. Zapis
        CURSOR.execute("INSERT INTO users VALUES (?, ?)", (user.username, hashed))
        CONN.commit()
        print(f"--- [SUKCES] Użytkownik {user.username} utworzony! ---")
        return {"msg": "User created"}
        
    except Exception as e:
        print(f"!!! [CRITICAL ERROR] Treść błędu: {e}")
        raise HTTPException(status_code=500, detail=f"Server Error: {str(e)}")

@app.post("/login")
def login(user: UserAuth):
    print(f"--- [DEBUG] Próba logowania: {user.username} ---")
    CURSOR.execute("SELECT password FROM users WHERE username=?", (user.username,))
    record = CURSOR.fetchone()
    
    if not record:
        print("--- [BŁĄD] Nie znaleziono użytkownika ---")
        raise HTTPException(status_code=401, detail="Błędny login lub hasło")
        
    if not verify_password(user.password, record[0]):
        print("--- [BŁĄD] Złe hasło ---")
        raise HTTPException(status_code=401, detail="Błędny login lub hasło")
    
    token = create_token({"sub": user.username})
    print("--- [SUKCES] Zalogowano poprawnie ---")
    return {"access_token": token, "token_type": "bearer"}

@app.post("/verify")
def verify(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except Exception as e:
        print(f"--- [BŁĄD WERYFIKACJI] {e} ---")
        raise HTTPException(status_code=401, detail="Invalid token")

if __name__ == "__main__":
    # Uruchomienie na porcie 8001
    uvicorn.run(app, host="0.0.0.0", port=8001)