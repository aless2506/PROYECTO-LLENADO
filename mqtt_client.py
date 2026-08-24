"""
Cliente MQTT. Corre en un hilo aparte (paho-mqtt es bloqueante) y hace
dos cosas cuando llegan mensajes del ESP32:

  1. Tema "llenado/grupo2/peso"  -> reenvía el mensaje tal cual al
     frontend por WebSocket (peso en vivo para el medidor circular).
  2. Tema "llenado/grupo2/lote"  -> guarda un registro nuevo en las
     tablas `ordenes_produccion` / `lotes` de PostgreSQL.

Nota para el grupo: esta es una integración simplificada a propósito
(pensada para la demo académica). Busca o crea automáticamente una
orden "en_proceso" para el producto recibido; en un sistema productivo
real, el operador elegiría la orden activa desde el dashboard antes de
iniciar el ciclo en el ESP32.
"""
import json
import threading
import asyncio
from datetime import date, timedelta

import paho.mqtt.client as mqtt

from database import SessionLocal
import models

MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
BASE_TOPIC = "llenado/grupo2"
TOPIC_PESO = f"{BASE_TOPIC}/peso"
TOPIC_LOTE = f"{BASE_TOPIC}/lote"

_ws_manager = None
_main_loop = None

# Estado compartido: el frontend lo lee por HTTP (polling) en vez de,
# o además de, el WebSocket. Así no depende de que el WebSocket esté
# funcionando para ver el peso en vivo.
estado_actual = {"peso": None, "estado": None, "conectado": False}


def configurar(ws_manager, loop):
    """Se llama una vez desde main.py al arrancar la API."""
    global _ws_manager, _main_loop
    _ws_manager = ws_manager
    _main_loop = loop


def _on_connect(client, userdata, flags, rc):
    print("MQTT conectado, código:", rc)
    client.subscribe(TOPIC_PESO)
    client.subscribe(TOPIC_LOTE)


def _parsear_payload(payload_bytes: bytes):
    """
    Intenta parsear el JSON tal cual llega. Si falla, es probable que el
    mensaje se haya cortado antes del cierre (patrón observado con el
    broker público broker.hivemq.com dentro de la simulación de Wokwi:
    llega todo el contenido pero falta el '}' final). Se intenta reparar
    agregando llaves de cierre antes de descartar el mensaje.
    """
    texto = payload_bytes.decode(errors="ignore")
    try:
        return json.loads(texto)
    except ValueError:
        pass

    for llaves_extra in (1, 2, 3):
        try:
            reparado = json.loads(texto + "}" * llaves_extra)
            print(f"Mensaje MQTT reparado (le faltaban {llaves_extra} '}}'):", texto)
            return reparado
        except ValueError:
            continue

    return None


def _on_message(client, userdata, msg):
    payload = _parsear_payload(msg.payload)
    if payload is None:
        print("Mensaje MQTT no es JSON válido, se ignora:", msg.payload)
        return

    if msg.topic == TOPIC_PESO:
        _reenviar_a_frontend(payload)
    elif msg.topic == TOPIC_LOTE:
        _guardar_lote(payload)


def _reenviar_a_frontend(payload: dict):
    estado_actual["peso"] = payload.get("peso")
    estado_actual["estado"] = payload.get("estado")
    estado_actual["conectado"] = True

    if _ws_manager and _main_loop:
        asyncio.run_coroutine_threadsafe(_ws_manager.broadcast(payload), _main_loop)


def _guardar_lote(payload: dict):
    db = SessionLocal()
    try:
        producto = (
            db.query(models.Producto)
            .filter(
                models.Producto.nombre == payload.get("producto"),
                models.Producto.presentacion == payload.get("presentacion"),
            )
            .first()
        )
        if not producto:
            print("Producto no encontrado para el payload:", payload)
            return

        orden = (
            db.query(models.OrdenProduccion)
            .filter(
                models.OrdenProduccion.producto_id == producto.id,
                models.OrdenProduccion.estado == "en_proceso",
            )
            .first()
        )
        if not orden:
            orden = models.OrdenProduccion(
                producto_id=producto.id,
                tamano_lote=payload.get("tamano_lote", 50),
                cantidad_solicitada=payload.get("tamano_lote", 50),
                estado="en_proceso",
            )
            db.add(orden)
            db.commit()
            db.refresh(orden)

        numero_lote = f"L-{orden.id}-{payload.get('total_lotes', 0)}"
        lote = models.Lote(
            orden_id=orden.id,
            producto_id=producto.id,
            numero_lote=numero_lote,
            fecha_caducidad=date.today() + timedelta(days=180),
            cantidad_producida=payload.get("cantidad_producida", 0),
            cantidad_rechazada=payload.get("cantidad_rechazada", 0),
        )
        db.add(lote)

        orden.estado = "completada"
        db.commit()
        print("Lote guardado:", numero_lote)

    except Exception as e:
        db.rollback()
        print("Error guardando lote:", e)
    finally:
        db.close()


def iniciar_cliente_mqtt():
    client = mqtt.Client()
    client.on_connect = _on_connect
    client.on_message = _on_message
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)

    hilo = threading.Thread(target=client.loop_forever, daemon=True)
    hilo.start()
    print(f"Cliente MQTT escuchando en {MQTT_BROKER} (hilo en segundo plano)")
    return client
