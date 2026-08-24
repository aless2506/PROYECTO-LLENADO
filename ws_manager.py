"""
Gestor simple de conexiones WebSocket. Mantiene la lista de navegadores
conectados al dashboard y reenvía cada mensaje que llega por MQTT.
"""
from fastapi import WebSocket


class WSManager:
    def __init__(self):
        self.conexiones: list[WebSocket] = []

    async def conectar(self, ws: WebSocket):
        await ws.accept()
        self.conexiones.append(ws)

    def desconectar(self, ws: WebSocket):
        if ws in self.conexiones:
            self.conexiones.remove(ws)

    async def broadcast(self, mensaje: dict):
        vivos = []
        for ws in self.conexiones:
            try:
                await ws.send_json(mensaje)
                vivos.append(ws)
            except Exception:
                pass  # el navegador se desconectó, simplemente lo dejamos fuera
        self.conexiones = vivos
