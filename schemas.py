"""
Esquemas Pydantic: definen la forma de los datos que entran y salen
de la API (independiente de los modelos SQLAlchemy).
"""
from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional


class ProductoOut(BaseModel):
    id: int
    nombre: str
    presentacion: str
    peso_objetivo_gr: float
    tolerancia_gr: float

    class Config:
        from_attributes = True


class OrdenCreate(BaseModel):
    producto_id: int
    tamano_lote: int
    cantidad_solicitada: int
    creada_por: Optional[int] = None


class OrdenOut(BaseModel):
    id: int
    producto_id: int
    fecha: date
    tamano_lote: int
    cantidad_solicitada: int
    estado: str

    class Config:
        from_attributes = True


class MateriaPrimaOut(BaseModel):
    id: int
    nombre: str
    stock_disponible: float
    unidad_medida: str
    stock_minimo: float

    class Config:
        from_attributes = True


class HistoricoOut(BaseModel):
    id: int
    lote_id: int
    peso_objetivo_gr: float
    peso_real_gr: float
    dentro_tolerancia: bool
    fecha_hora: datetime

    class Config:
        from_attributes = True
