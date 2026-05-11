# main.py
from typing import List, Optional, AsyncGenerator
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from uuid import uuid4, UUID
import uvicorn
from back_model import predict
class SimulatorInput(BaseModel):
    id: int
    timestamp: str
    tipo_del_ultimo_mantenimiento: str
    ubicacion_planta: str
    observaciones_ultimo_mantenimiento: str
    tipo_evento_ultima_operacion: str
    nombre_maquina: str
    estado_mantenimiento: str
    tipo_proceso: str
    modelo: str
    fabricante: str
    temperatura_camara_C: float
    temperatura_escape_C: float
    temperatura_ambiente: float
    presion_gas_bar: float
    presion_aire_combustion_bar: float
    flujo_aire_combustion_m3_h: float
    produccion_kg: float
    humedad_producto_pct: float
    caudal_gas_nm3_h: float
    consumo_energetico_kWh: float
    energia_util_kWh: float
    dias_despues_ultima_operacion: int
    dias_despues_ultimo_mantenimiento: int
    duracion_ultima_operacion: int
    dias_despues_ultima_actualizacion: int
    anio_fabricacion: int
    produccion_activa: bool


class SimulatorOutput(BaseModel):
    CEG: float
    #Ahorro: float
    #IE: float
    #FIH: float
# class Item(ItemCreate):
#     id: UUID


# _db: List[Item] = []

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    print("🔌 API arrancando...")
    # _db.append(Item(id=uuid4(), name="Manzana", description="Fruta roja", price=0.5))
    # _db.append(Item(id=uuid4(), name="Libro", description="Novela de ejemplo", price=12.0))

    yield 
    print("🔌 API apagándose...")

app = FastAPI(
    title="CALISMART",
    description="SE ACTIVA CON MAIN.PY",
    version="1.1.0",
    lifespan=lifespan,
)

@app.get("/", summary="Página raíz / info")
async def root():
    return {"message": "API corriendo. Documentación: /docs"}

@app.get("/health", summary="Chequeo de salud")
async def health():
    return {"status": "ok"}

@app.post("/onepredict", response_model=SimulatorOutput, status_code=status.HTTP_201_CREATED, summary="Inferencia")
async def create_item(payload: SimulatorInput):
    #print(payload.model_dump())
    kpis = predict(payload.model_dump())
    output = SimulatorOutput(
        CEG=kpis["CEG"]#,
        #Ahorro=kpis["Ahorro"],
        #IE=kpis["IE"],
        #FIH=kpis["FIH"]
    )
    return output

# @app.post("/MultiplePredict", response_model=List[SimulatorOutput], status_code=status.HTTP_201_CREATED, summary="Inferencia")
# async def create_item(payload: List[SimulatorInput]):
#     payload
#     return new_item

# @app.get("/items/{item_id}", response_model=Item, summary="Obtener ítem por id")
# async def get_item(item_id: UUID):
#     for it in _db:
#         if it.id == item_id:
#             return it
#     raise HTTPException(status_code=404, detail="Item no encontrado")


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True, log_level="info")
