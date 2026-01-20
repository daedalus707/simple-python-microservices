from fastapi import FastAPI, Request, HTTPException, Response
import httpx

app = FastAPI()

AUTH_URL = "http://localhost:8001"
APP_URL = "http://localhost:8002"
LOG_URL = "http://localhost:8003"

async def verify_token(request: Request):
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        return None
    token = auth_header.split(" ")[1]
    async with httpx.AsyncClient() as client:
        resp = await client.post(f"{AUTH_URL}/verify", params={"token": token})
        if resp.status_code == 200:
            return resp.json().get("sub")
    return None

@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def gateway(path: str, request: Request):
    async with httpx.AsyncClient() as client:
        # Routing logic
        target_url = ""
        user = None

        if path.startswith("auth"):
            target_url = f"{AUTH_URL}/{path.replace('auth/', '')}"
        
        elif path.startswith("app"):
            # Ochrona endpointów aplikacji
            if request.method in ["POST", "DELETE", "PUT"]:
                user = await verify_token(request)
                if not user:
                    raise HTTPException(status_code=401, detail="Unauthorized")
            target_url = f"{APP_URL}/{path.replace('app/', '')}"
        
        elif path.startswith("logs"):
             target_url = f"{LOG_URL}/{path.replace('logs/', '')}"
        else:
            raise HTTPException(status_code=404, detail="Service not found")

        # Forward request
        headers = dict(request.headers)
        if user:
            headers['x-user'] = user # Przekazujemy usera do serwisu docelowego
            
        # Obsługa body
        body = await request.body()
        
        try:
            resp = await client.request(
                method=request.method,
                url=target_url,
                headers=headers,
                content=body
            )
            return Response(content=resp.content, status_code=resp.status_code, media_type="application/json")
        except httpx.RequestError:
             raise HTTPException(status_code=503, detail="Service unavailable")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)