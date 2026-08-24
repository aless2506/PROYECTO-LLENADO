"""
Modelos SQLAlchemy. Reflejan exactamente las tablas creadas por
database/schema.sql — no se crean columnas nuevas aquí, solo se mapean.
"""
from sqlalchemy import (
    Column, Integer, String, Numeric, Boolean, Date, DateTime, ForeignKey, Text
)
from sqlalchemy.sql import func
from database import Base


class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True)
    nombre = Column(String)
    usuario = Column(String, unique=True)
    password_hash = Column(String)
    rol = Column(String)
    activo = Column(Boolean, default=True)
    creado_en = Column(DateTime, server_default=func.now())


class Producto(Base):
    __tablename__ = "productos"
    id = Column(Integer, primary_key=True)
    nombre = Column(String)
    presentacion = Column(String)
    peso_objetivo_gr = Column(Numeric)
    tolerancia_gr = Column(Numeric)
    activo = Column(Boolean, default=True)


class MateriaPrima(Base):
    __tablename__ = "materias_primas"
    id = Column(Integer, primary_key=True)
    nombre = Column(String)
    stock_disponible = Column(Numeric)
    unidad_medida = Column(String)
    stock_minimo = Column(Numeric)


class OrdenProduccion(Base):
    __tablename__ = "ordenes_produccion"
    id = Column(Integer, primary_key=True)
    producto_id = Column(Integer, ForeignKey("productos.id"))
    fecha = Column(Date, server_default=func.current_date())
    tamano_lote = Column(Integer)
    cantidad_solicitada = Column(Integer)
    estado = Column(String, default="pendiente")
    creada_por = Column(Integer, ForeignKey("usuarios.id"))
    creado_en = Column(DateTime, server_default=func.now())


class Lote(Base):
    __tablename__ = "lotes"
    id = Column(Integer, primary_key=True)
    orden_id = Column(Integer, ForeignKey("ordenes_produccion.id"))
    producto_id = Column(Integer, ForeignKey("productos.id"))
    numero_lote = Column(String, unique=True)
    fecha_produccion = Column(Date, server_default=func.current_date())
    fecha_caducidad = Column(Date)
    cantidad_producida = Column(Integer, default=0)
    cantidad_rechazada = Column(Integer, default=0)


class HistoricoProduccion(Base):
    __tablename__ = "historico_produccion"
    id = Column(Integer, primary_key=True)
    lote_id = Column(Integer, ForeignKey("lotes.id"))
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    peso_objetivo_gr = Column(Numeric)
    peso_real_gr = Column(Numeric)
    dentro_tolerancia = Column(Boolean)
    fecha_hora = Column(DateTime, server_default=func.now())


class AlarmaEvento(Base):
    __tablename__ = "alarmas_eventos"
    id = Column(Integer, primary_key=True)
    tipo = Column(String)
    descripcion = Column(Text)
    lote_id = Column(Integer, ForeignKey("lotes.id"), nullable=True)
    fecha_hora = Column(DateTime, server_default=func.now())
