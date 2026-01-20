from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
import httpx
import sqlite3

app = FastAPI()
LOGGER_URL = "http://localhost:8003/log"

CONN = sqlite3.connect("products.db", check_same_thread=False)
CURSOR = CONN.cursor()
CURSOR.execute("CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY, name TEXT, quantity INTEGER)")
CONN.commit()

class Product(BaseModel):
    name: str
    quantity: int

async def log_action(msg: str, user: str):
    async with httpx.AsyncClient() as client:
        try:
            await client.post(LOGGER_URL, json={"msg": msg, "user": user})
        except:
            print("Logger service unavailable")

@app.get("/products")
async def get_products():
    CURSOR.execute("SELECT * FROM products")
    return [{"id": row[0], "name": row[1], "quantity": row[2]} for row in CURSOR.fetchall()]

@app.post("/products")
async def add_product(prod: Product, x_user: str = Header(default="anonymous")):
    CURSOR.execute("INSERT INTO products (name, quantity) VALUES (?, ?)", (prod.name, prod.quantity))
    CONN.commit()
    await log_action(f"Dodano produkt: {prod.name}", x_user)
    return {"msg": "Added"}

@app.delete("/products/{pid}")
async def delete_product(pid: int, x_user: str = Header(default="anonymous")):
    CURSOR.execute("DELETE FROM products WHERE id=?", (pid,))
    CONN.commit()
    await log_action(f"Usunięto produkt ID: {pid}", x_user)
    return {"msg": "Deleted"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)