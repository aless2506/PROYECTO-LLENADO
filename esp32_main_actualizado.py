# PROYECTO FINAL SISTEMA OPERATIVOS
# GRUPO2
# INTEGRANTES:
# ALVARADO MAGALLANES DENYS ISAAC  
# CARRILLO MUÑOZ FIORELLA ALEXANDRA
# CASQUETE CORREA MICHAEL JOSUE
# GUALLI YUQUILEMA FANNY JOHANNA
# VALENCIA CONGA ALESSANDRO MAURICIO
# ZAMBRANO SUAREZ KAREM LISETTE
# ============================================================================
# NOTA: Archivo original + integración MQTT para conectar con el backend.
# Todo lo marcado con "# NUEVO" es lo que se agregó respecto al original.
# ============================================================================

from machine import Pin, ADC
from time import sleep
import uasyncio as asyncio
import network          # NUEVO
import ujson             # NUEVO
from umqtt.simple import MQTTClient  # NUEVO

# ============================================================================
# CLASE PARA LCD 16X2 PARALELO (MODO 4 BITS)

class LCD_16x2:
    def __init__(self, rs, en, d4, d5, d6, d7):
        self.rs = Pin(rs, Pin.OUT, value=0)
        self.en = Pin(en, Pin.OUT, value=0)
        self.d4 = Pin(d4, Pin.OUT, value=0)
        self.d5 = Pin(d5, Pin.OUT, value=0)
        self.d6 = Pin(d6, Pin.OUT, value=0)
        self.d7 = Pin(d7, Pin.OUT, value=0)
        self._iniciar()

    def _pulso_enable(self):
        self.en.value(1)
        sleep(0.001)
        self.en.value(0)
        sleep(0.001)

    def _enviar_nibble(self, data, modo):
        self.rs.value(modo)
        self.d4.value((data >> 0) & 1)
        self.d5.value((data >> 1) & 1)
        self.d6.value((data >> 2) & 1)
        self.d7.value((data >> 3) & 1)
        self._pulso_enable()

    def _enviar_byte(self, data, modo):
        self._enviar_nibble(data >> 4, modo)
        self._enviar_nibble(data & 0x0F, modo)

    def _comando(self, cmd):
        self._enviar_byte(cmd, 0)
        sleep(0.002)

    def _dato(self, data):
        self._enviar_byte(data, 1)
        sleep(0.002)

    def _iniciar(self):
        sleep(0.05)
        self.rs.value(0)
        for _ in range(3):
            self._enviar_nibble(0x03, 0)
            sleep(0.005)
        self._enviar_nibble(0x02, 0)
        for cmd in [0x28, 0x0C, 0x01, 0x06]:
            self._comando(cmd)
        print("LCD 16x2 Paralelo inicializado")

    def clear(self):
        self._comando(0x01)
        sleep(0.002)

    def move_to(self, col, row):
        self._comando((0x80 if row == 0 else 0xC0) + col)

    def print(self, text):
        for c in str(text):
            self._dato(ord(c))

    def mensaje(self, texto, fila=0, col=0):
        self.move_to(col, fila)
        self.print(texto)

# ============================================================================
# CONFIGURACIÓN DE PINES

print("\n========================================")
print(" CONTROL DE LLENADO - LCD 16x2 PARALELO")
print("========================================")

lcd = LCD_16x2(rs=26, en=27, d4=14, d5=12, d6=13, d7=15)

lcd.clear()
lcd.mensaje("Sist. Llenado", 0, 0)
lcd.mensaje("Iniciando...", 1, 0)
sleep(2)

# ============================================================================
# NUEVO: CONEXIÓN WIFI Y MQTT

MQTT_BROKER = "broker.hivemq.com"
MQTT_TOPIC_PESO = b"llenado/grupo2/peso"
MQTT_TOPIC_LOTE = b"llenado/grupo2/lote"

print("Conectando a WiFi", end="")
wifi = network.WLAN(network.STA_IF)
wifi.active(True)
wifi.connect("Wokwi-GUEST", "")
while not wifi.isconnected():
    print(".", end="")
    sleep(0.2)
print(" conectado!")

mqtt_client = MQTTClient("esp32_llenado_grupo2", MQTT_BROKER)
mqtt_client.connect()
print("Conectado al broker MQTT:", MQTT_BROKER)

def publicar_peso(peso, estado_str):
    try:
        payload = ujson.dumps({"peso": peso, "estado": estado_str})
        mqtt_client.publish(MQTT_TOPIC_PESO, payload)
    except Exception as e:
        print("Error publicando peso:", e)

def publicar_lote(cantidad_producida, cantidad_rechazada):
    try:
        payload = ujson.dumps({
            "producto": "Maní",
            "presentacion": "50g",
            "tamano_lote": TAMANO_LOTE,
            "cantidad_producida": cantidad_producida,
            "cantidad_rechazada": cantidad_rechazada,
            "total_lotes": total_lotes,
        })
        mqtt_client.publish(MQTT_TOPIC_LOTE, payload)
        print("Publicado lote:", payload)
    except Exception as e:
        print("Error publicando lote:", e)

# ============================================================================
# PARÁMETROS DE CONTROL Y VARIABLES GLOBALES

PESO_OBJETIVO = 50
TOLERANCIA = 5
PESO_MINIMO = PESO_OBJETIVO - TOLERANCIA
PESO_MAXIMO = PESO_OBJETIVO + TOLERANCIA
TAMANO_LOTE = 50

estado = "ESPERANDO"
peso_actual = 0
total_lotes = 0
unidades_llenadas = 0
rechazadas_lote = 0        # NUEVO: contador de fundas rechazadas del lote actual
produciendo = False
peso_funda = 0
contador_mqtt = 0          # NUEVO: para no saturar el broker publicando cada 50ms

sensor_peso = ADC(Pin(34))

# ============================================================================
# FUNCIONES

def leer_peso():
    try:
        return int((sensor_peso.read() / 4095) * 100)
    except:
        return 0

def actualizar_lcd(peso, estado_str, unidades=None, total=None):
    try:
        lcd.clear()
        lcd.mensaje("Maní 50g ", 0, 0)
        diccionario_estados = {
            "ESPERANDO": "Listo",
            "LLENANDO": "Llenando",
            "VERIFICANDO": "Verific.",
            "COMPLETADO": "Completado",
            "ERROR": "ERROR!"
        }
        lcd.print(diccionario_estados.get(estado_str, "----"))
        if estado_str == "COMPLETADO":
            lcd.mensaje(f"OK:{unidades}/{total} #{total_lotes}", 1, 0)
        elif estado_str == "ERROR":
            lcd.mensaje("ERROR EN LOTE!", 1, 0)
        elif unidades is not None and total is not None:
            lcd.mensaje(f"P:{peso}g F:{unidades + 1}/{total}", 1, 0)
        else:
            lcd.mensaje(f"Peso:{peso}g", 1, 0)
    except Exception as e:
        print("Error LCD:", e)

def iniciar_funda():
    global estado, peso_funda
    peso_funda = 0
    estado = "LLENANDO"
    print(f"Llenando funda #{unidades_llenadas + 1}")

def finalizar_funda():
    global unidades_llenadas, estado, peso_funda, rechazadas_lote
    estado = "VERIFICANDO"
    print(f"Peso final: {peso_funda}g")

    if PESO_MINIMO <= peso_funda <= PESO_MAXIMO:
        unidades_llenadas += 1
        print(f"✓ ACEPTADA. Progreso: {unidades_llenadas}/{TAMANO_LOTE}")
        return True

    rechazadas_lote += 1   # NUEVO
    print("✗ RECHAZADA - Peso fuera de tolerancia!")
    sleep(1.5)
    return False

def finalizar_lote():
    global estado, total_lotes, produciendo, unidades_llenadas, rechazadas_lote

    if unidades_llenadas == TAMANO_LOTE:
        estado = "COMPLETADO"
        total_lotes += 1
        print("\n ¡LOTE COMPLETADO CON ÉXITO!")
        print(f"Unidades: {unidades_llenadas} de {TAMANO_LOTE}")
        print(f"Total lotes: {total_lotes}")
    else:
        estado = "ERROR"
        print("\n LOTE DETENIDO POR ERROR")

    publicar_lote(unidades_llenadas, rechazadas_lote)  # NUEVO

    produciendo = False
    actualizar_lcd(peso_actual, estado, unidades_llenadas, TAMANO_LOTE)
    estado = "ESPERANDO"

    print("\nSistema listo. Nuevo lote comenzará automáticamente...\n")
    print(" Iniciando nuevo lote automáticamente...")
    sleep(2)
    iniciar_produccion()

def iniciar_produccion():
    global produciendo, estado, unidades_llenadas, rechazadas_lote

    if estado == "ESPERANDO" and not produciendo:
        print(" INICIANDO PRODUCCIÓN AUTOMÁTICA...")
        produciendo = True
        unidades_llenadas = 0
        rechazadas_lote = 0   # NUEVO
        iniciar_funda()
    else:
        print(" Sistema ocupado")

# ============================================================================
# MONITOREO DE PESO

async def tarea_peso():
    global peso_actual, peso_funda, estado, produciendo, contador_mqtt

    while True:
        try:
            peso_actual = leer_peso()

            contador_mqtt += 1       # NUEVO
            if contador_mqtt >= 6:   # NUEVO: publica cada ~300ms, no cada 50ms
                publicar_peso(peso_actual, estado)
                contador_mqtt = 0

            if estado == "LLENANDO" and produciendo:
                peso_funda = peso_actual
                actualizar_lcd(peso_actual, estado, unidades_llenadas, TAMANO_LOTE)

                if peso_actual >= PESO_OBJETIVO:
                    if finalizar_funda() and unidades_llenadas >= TAMANO_LOTE:
                        finalizar_lote()
                    else:
                        await asyncio.sleep(0.5)
                        if produciendo:
                            iniciar_funda()

            elif estado == "ESPERANDO":
                actualizar_lcd(peso_actual, estado)

        except Exception as e:
            print("Error en tarea_peso:", e)

        await asyncio.sleep(0.05)

# ============================================================================
# INICIAR EL LOOP PRINCIPAL

async def main():
    print("\n========================================")
    print(" CONTROL DE LLENADO")
    print(" INICIO AUTOMÁTICO ACTIVADO")
    print("========================================")
    print("\n INSTRUCCIONES:")
    print("1. Gira el potenciómetro para simular el peso")
    print("2. El sistema iniciará automáticamente")
    print("3. Observa el LCD y los LEDs")
    print("========================================\n")

    print("⏳ Iniciando en 3 segundos...")
    await asyncio.sleep(3)

    iniciar_produccion()
    await asyncio.gather(tarea_peso())

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nSistema detenido")
    except Exception as e:
        print("Error en main:", e)
