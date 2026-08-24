"""
Punto de entrada de la API.
Ejecutar con:  uvicorn main:app --reload
"""
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from database import Base, engine
import models  # noqa: F401  (necesario para que SQLAlchemy conozca los modelos)
from routers import productos, ordenes, inventario, reportes
from ws_manager import WSManager
import mqtt_client

# Las tablas ya las crea database/schema.sql; esta línea no hace nada si
# ya existen, pero sirve de red de seguridad si alguien corre la API
# contra una base de datos vacía por error.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="API Control de Llenado")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # en desarrollo local; restringir en producción
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(productos.router)
app.include_router(ordenes.router)
app.include_router(inventario.router)
app.include_router(reportes.router)

ws_manager = WSManager()


@app.on_event("startup")
async def al_iniciar():
    loop = asyncio.get_event_loop()
    mqtt_client.configurar(ws_manager, loop)
    mqtt_client.iniciar_cliente_mqtt()


@app.websocket("/ws/peso")
async def ws_peso(websocket: WebSocket):
    """El frontend se conecta aquí para recibir el peso en vivo del ESP32."""
    await ws_manager.conectar(websocket)
    try:
        while True:
            # No esperamos nada del cliente, solo mantenemos la conexión viva.
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.desconectar(websocket)


@app.get("/peso-actual")
def peso_actual():
    """El frontend consulta esto cada ~500ms para el medidor en vivo."""
    return mqtt_client.estado_actual


@app.get("/")
def raiz():
    return {"estado": "ok", "servicio": "API control de llenado"}
