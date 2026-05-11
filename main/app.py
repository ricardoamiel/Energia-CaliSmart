# app.py
from fastapi import FastAPI, Body, Query, HTTPException, status
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any, AsyncGenerator
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import numpy as np
import os, json, torch, joblib
from datetime import datetime, timedelta
#from xgboost import XGBRegressor
from torch.serialization import add_safe_globals
from pandas.api.types import is_datetime64_any_dtype as is_dt64
from contextlib import asynccontextmanager
from uuid import uuid4, UUID
import uvicorn
from back_model import predict

# ========== Rutas y settings ==========
DATA_DIR = os.getenv("CALISMART_DATA_DIR", "data")
MODELS_DIR = os.getenv("CALISMART_MODELS_DIR", "models")
LOG_CSV  = os.getenv("CALISMART_LOG_CSV", os.path.join(DATA_DIR, "calismart_alertas_log.csv"))

CFG_DATASET_PATH     = os.path.join(DATA_DIR, "ceg_dataset.csv")
AHORRO_DATASET_PATH  = os.path.join(DATA_DIR, "ahorro_dataset.csv")

CEG_MODEL_PT  = os.getenv("CALISMART_CEG_MODEL_PT",  os.path.join(MODELS_DIR, "model_ceg_xgb.pt"))
AHO_MODEL_PT  = os.getenv("CALISMART_AHO_MODEL_PT",  os.path.join(MODELS_DIR, "model_ahorro_xgb.pt"))

CEG_GAIN_CSV  = os.path.join(MODELS_DIR, "feature_importance_ceg_xgb_gain.csv")
AHO_GAIN_CSV  = os.path.join(MODELS_DIR, "feature_importance_ahorro_xgb_gain.csv")
IE_GAIN_CSV = os.path.join(MODELS_DIR, "feature_importance_ie_xgb_gain.csv")
IFH_GAIN_CSV = os.path.join(MODELS_DIR, "feature_importance_ifh_xgb_gain.csv")

DEFAULT_PRECIO_GAS = float(os.getenv("CALISMART_PRECIO_GAS", "0.135"))  # S/ por m3
DEFAULT_FE_CO2     = float(os.getenv("CALISMART_FE_CO2", "1.9"))        # kgCO2e por m3

# === NUEVO: log de predicciones ===
PRED_LOG_CSV = os.path.join(DATA_DIR, "calismart_predictions_log.csv")

# --- NUEVO: Umbrales por KPI (ajusta según tu histórico) ---
# CEG: rojo > P75, amarillo > P50
CEG_P50 = float(os.getenv("CALISMART_CEG_P50", "1.75")) # 2.60
CEG_P75 = float(os.getenv("CALISMART_CEG_P75", "2.00")) # 2.80

# Ahorro (%) objetivo y banda de advertencia (abajo de target)
# p.ej. target=0.015 (1.5%), warn_band=0.005 → amarillo si [1.0%..1.5%), rojo si <1.0%
AHORRO_TARGET   = float(os.getenv("CALISMART_AHORRO_TARGET", "0.7"))
AHORRO_WARN_BAND = float(os.getenv("CALISMART_AHORRO_WARN_BAND", "0.35"))

# ========== App ==========
app = FastAPI(title="CaliSmart MVP API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
)

# ========== Utilidades ==========
# --- utilidades (reemplaza tu load_bundle por esta versión) ---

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
    Ahorro: float
    IE: float
    IFH: float
# class Item(ItemCreate):
#     id: UUID


# _db: List[Item] = []

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    print("🔌 API arrancando...")
    # _db.append(Item(id=uuid4(), name="Manzana", description="Fruta roja", price=0.5))
    # _db.append(Item(id=uuid4(), name="Libro", description="Novela de ejemplo", price=12.0))

    yield 
    print("🔌 API apagándose...")

@app.get("/", summary="Página raíz / info")
async def root():
    return {"message": "API corriendo. Documentación: /docs"}

@app.post("/onepredict", response_model=SimulatorOutput,
          status_code=status.HTTP_201_CREATED, summary="Inferencia")
async def onepredict(payload: SimulatorInput):
    # 1) Ejecuta tu pipeline de features + modelo
    kpis_raw = predict(payload.model_dump())  # puede devolver sólo CEG ahora
    print("==========")
    print(kpis_raw)
    print("==========")
    # 2) Normaliza nombres de KPIs (sin renombrar tu back_model)
    #    Acomoda aquí si cambias nombres en el futuro.
    norm_map = {
        "CEG": "CEG",
        "AHORRO": "Ahorro",
        "IE": "IE",
        "IFH": "IFH",
    }
    kpis: Dict[str, float] = {}
    for k_raw, v in (kpis_raw or {}).items():
        key = norm_map.get(k_raw, k_raw)
        kpis[key] = float(v) if v is not None else None

    # 3) Clasificaciones (solo si existen)
    nivel_ceg = classify_ceg(kpis["CEG"]) if "CEG" in kpis and kpis["CEG"] is not None else None
    nivel_ahorro = classify_ahorro(kpis["Ahorro"]) if "Ahorro" in kpis and kpis["Ahorro"] is not None else None

    # 4) Meta para logs
    meta = {
        "endpoint": "onepredict",
        "version": "v1",
        "note": "raw->FE->predict en back_model.py"
    }

    # 5) Log individual por KPI (solo los presentes)
    if "CEG" in kpis and kpis["CEG"] is not None:
        append_prediction_log(
            kpi="CEG",
            features=payload.model_dump(),
            output={"CEG_pred": kpis["CEG"], "nivel": nivel_ceg},
            nivel=nivel_ceg,
            meta=meta
        )
    if "Ahorro" in kpis and kpis["Ahorro"] is not None:
        append_prediction_log(
            kpi="Ahorro",
            features=payload.model_dump(),
            output={"Ahorro_pred": kpis["Ahorro"], "nivel": nivel_ahorro},
            nivel=nivel_ahorro,
            meta=meta
        )
    if "IE" in kpis and kpis["IE"] is not None:
        append_prediction_log(
            kpi="IE",
            features=payload.model_dump(),
            output={"IE_pred": kpis["IE"]},
            nivel=None,
            meta=meta
        )
    if "IFH" in kpis and kpis["IFH"] is not None:
        append_prediction_log(
            kpi="IFH",
            features=payload.model_dump(),
            output={"IFH_pred": kpis["IFH"]},
            nivel=None,
            meta=meta
        )

    # 6) Log agregado (paquete completo)
    append_prediction_log(
        kpi="ONEPREDICT",
        features=payload.model_dump(),
        output=kpis,     # lo que realmente retornó (normalizado)
        nivel=nivel_ceg,
        meta=meta
    )
    print(type(kpis))
    CEG = kpis["CEG"]
    Ahorro = kpis["Ahorro"]
    IE = kpis["IE"]
    IFH = kpis["IFH"]
    

    # 7) Respuesta API (opcionales si no llegaron)
    return SimulatorOutput(
        CEG=round(CEG,2),
        Ahorro=round(Ahorro,2),
        IE=round(IE,2),
        IFH=round(IFH,2)
    )


@app.get("/latest/onepredict")
def latest_onepredict():
    combined = {}
    for k in ["CEG", "Ahorro", "IE", "IFH"]:
        r = _latest_prediction_for_kpi(k)
        if not r:
            continue
        out = r.get("output_json", {})
        # normaliza por si guardaste distinto
        if k == "CEG":
            # podías guardar {"CEG_pred": x} en el handler anterior
            combined["CEG"] = out.get("CEG_pred", out.get("CEG", None))
        elif k == "Ahorro":
            combined["Ahorro"] = out.get("Ahorro_pred", out.get("Ahorro", None))
        elif k == "IE":
            combined["IE"] = out.get("IE_pred", out.get("IE", None))
        elif k == "IFH":
            combined["IFH"] = out.get("IFH_pred", out.get("IFH",None))
    return {"ok": bool(combined), "timestamp": None, "kpis": combined}


def load_bundle(path: str):
    """
    Intenta cargar primero .joblib; si no existe, usa torch.load
    permitiendo XGBRegressor y weights_only=False (confiando en el origen).
    """
    # 1) si hay .joblib al lado, úsalo
    jb = os.path.splitext(path)[0] + ".joblib"
    if os.path.exists(jb):
        return joblib.load(jb)

    # 2) torch.load con allowlist y weights_only=False
    try:
        # Permitimos el tipo XGBRegressor en el cargador seguro
        add_safe_globals([XGBRegressor])
    except Exception:
        pass

    # Nota: weights_only=False permite objetos pickled (usa solo si confías en el archivo)
    return torch.load(path, map_location="cpu", weights_only=False)

def ensure_dummies_and_align(state: Dict[str, Any], feature_names: List[str]) -> pd.DataFrame:
    """
    Alinea el dict 'state' a las columnas usadas en entrenamiento (feature_names).
    Como el modelo fue entrenado con get_dummies(drop_first=True), aquí:
      1) Detectamos columnas categóricas por convención (tipo_del_..., month_position, es_..., dia_semana).
      2) Aplicamos pd.get_dummies a un DF de una fila.
      3) Reindexamos a 'feature_names' rellenando faltantes con 0.
    """
    df = pd.DataFrame([state])
    # Si no sabemos explícitamente cuáles son categóricas, aplicamos dummies a todas las object/bool/int tipo indicador.
    cat_cols = [c for c in df.columns if df[c].dtype == "object"]
    # También forzamos dummies para típicas categóricas enteras que se usan como categorías (ej: dia_semana, es_*):
    for col in list(df.columns):
        if col.startswith("es_") or col in ["dia_semana", "month_position", "tipo_del_ultimo_mantenimiento", "tipo_de_la_ultima_operacion"]:
            if col not in cat_cols:
                cat_cols.append(col)
    df_dum = pd.get_dummies(df, columns=list(set(cat_cols)), drop_first=True)
    # Alinear
    X = df_dum.reindex(columns=feature_names, fill_value=0)
    return X

def kpis_from_ceg(ceg: float, produccion_kg: float, precio_gas: float, fe_co2: float) -> Dict[str, float]:
    consumo_m3 = float(ceg) * float(produccion_kg)
    costo = consumo_m3 * float(precio_gas)
    emisiones = consumo_m3 * float(fe_co2)
    ie = emisiones / float(produccion_kg) if float(produccion_kg) > 0 else np.nan
    return {
        "CEG_pred": float(ceg),
        "consumo_m3": float(consumo_m3),
        "costo_soles": float(costo),
        "emisiones_kgCO2e": float(emisiones),
        "IE_kgCO2e_por_kg": float(ie)
    }

def load_latest_row(dataset_path: str) -> Dict[str, Any]:
    if not os.path.exists(dataset_path):
        return {}
    df = pd.read_csv(dataset_path, parse_dates=["timestamp"])
    if df.empty:
        return {}
    row = df.sort_values("timestamp").iloc[-1]
    out = row.to_dict()
    # Pydantic friendly
    for k, v in out.items():
        if isinstance(v, (np.floating, np.integer)):
            out[k] = float(v)
        elif isinstance(v, pd.Timestamp):
            out[k] = v.isoformat()
    return out

def read_gain_csv(path: str, top: int = 15) -> List[Dict[str, Any]]:
    if not os.path.exists(path):
        return []
    df = pd.read_csv(path)
    df = df.sort_values("importance", ascending=False).head(top)
    return df.to_dict(orient="records")

def sample_counterfactuals(bundle, base_features: Dict[str, Any], n: int = 400, top_k: int = 3, ranges: Optional[Dict[str, List[float]]] = None):
    """
    Búsqueda contrafactual muy simple por muestreo uniforme en rangos.
    Devuelve top_k estados con menor CEG o mayor Ahorro (según bundle['target']).
    """
    rng = np.random.default_rng(42)
    feature_names = bundle["features"]
    target = bundle["target"]

    # Si no te pasan ranges, armar default ‘razonables’
    base = base_features.copy()
    default_ranges = {}
    for k, v in base.items():
        try:
            v = float(v)
            # rango ±10% para numéricos (cap en valores no negativos)
            default_ranges[k] = [max(0.0, v * 0.9), v * 1.1]
        except Exception:
            # categóricas: las dejamos fijas (en esta versión simple)
            default_ranges[k] = [v, v]

    if ranges:
        default_ranges.update(ranges)

    candidates = []
    for _ in range(n):
        s = {}
        for k, (lo, hi) in default_ranges.items():
            # si es lista con strings o iguales → fijo
            if isinstance(lo, str) or lo == hi:
                s[k] = lo
            else:
                s[k] = float(rng.uniform(lo, hi))
        X = ensure_dummies_and_align(s, feature_names)
        yhat = float(bundle["model"].predict(X)[0])
        candidates.append({"features": s, "pred": yhat})

    # Orden: CEG queremos minimizar; Ahorro queremos maximizar
    reverse = True if target.lower().startswith("ahorro") else False
    # para CEG reverse = False (menor es mejor)
    sorted_cand = sorted(candidates, key=lambda z: z["pred"], reverse=reverse)
    return sorted_cand[:top_k]

# --- NUEVO: Clasificadores por KPI ---
def classify_ceg(ceg_value: float) -> str:
    # rojo si > P75 ; amarillo si > P50 ; verde el resto
    if ceg_value > CEG_P75:
        return "rojo"
    if ceg_value > CEG_P50:
        return "amarillo"
    return "verde"

def classify_ahorro(ahorro_value: float) -> str:
    # verde si >= target ; amarillo si [target - warn_band, target) ; rojo si < target - warn_band
    if ahorro_value >= AHORRO_TARGET:
        return "verde"
    if ahorro_value >= (AHORRO_TARGET - AHORRO_WARN_BAND):
        return "amarillo"
    return "rojo"

def _json_dumps_safe(obj):
    try:
        return json.dumps(obj, ensure_ascii=False)
    except Exception:
        return json.dumps(str(obj), ensure_ascii=False)

def append_prediction_log(
    kpi: str,
    features: Dict[str, Any],
    output: Dict[str, Any],
    nivel: Optional[str] = None,
    meta: Optional[Dict[str, Any]] = None
):
    """
    Guarda cada predicción en data/calistmart_predictions_log.csv
    Esquema de columnas:
      - timestamp_pred        (UTC ISO)
      - kpi                   ("CEG" | "Ahorro" | ...)
      - nivel                 (verde/amarillo/rojo o None)
      - features_json         (dict -> json)
      - output_json           (dict -> json; e.g., kpis o valor predicho)
      - meta_json             (dict -> json; p.ej. produccion_kg, precio_gas, factor_emision)
    """
    os.makedirs(DATA_DIR, exist_ok=True)
    row = {
        "timestamp_pred": datetime.utcnow().isoformat(),
        "kpi": kpi,
        "nivel": nivel,
        "features_json": _json_dumps_safe(features),
        "output_json": _json_dumps_safe(output),
        "meta_json": _json_dumps_safe(meta or {})
    }
    header = not os.path.exists(PRED_LOG_CSV)
    pd.DataFrame([row]).to_csv(PRED_LOG_CSV, mode="a", header=header, index=False)

def _latest_prediction_for_kpi(kpi: str) -> Dict[str, Any]:
    if not os.path.exists(PRED_LOG_CSV):
        return {}
    df = pd.read_csv(PRED_LOG_CSV, parse_dates=["timestamp_pred"])
    if df.empty:
        return {}
    df = df[df["kpi"].str.lower() == kpi.lower()]
    if df.empty:
        return {}
    row = df.sort_values("timestamp_pred").iloc[-1].to_dict()
    # parsea los jsons para devolver objetos
    for col in ["features_json", "output_json", "meta_json"]:
        try:
            row[col] = json.loads(row[col]) if isinstance(row[col], str) else row[col]
        except Exception:
            pass
    # pydantic friendly
    if isinstance(row.get("timestamp_pred"), pd.Timestamp):
        row["timestamp_pred"] = row["timestamp_pred"].isoformat()
    return row

# ========== Carga de modelos ==========
ceg_bundle = load_bundle(CEG_MODEL_PT) if os.path.exists(CEG_MODEL_PT) else None
aho_bundle = load_bundle(AHO_MODEL_PT) if os.path.exists(AHO_MODEL_PT) else None

# ========== Schemas ==========
class PredictIn(BaseModel):
    features: Dict[str, Any]
    produccion_kg: Optional[float] = None  # necesario para KPIs CEG
    precio_gas: float = DEFAULT_PRECIO_GAS
    factor_emision: float = DEFAULT_FE_CO2

class CFIn(BaseModel):
    base_features: Dict[str, Any]
    n: int = 400
    top_k: int = 3
    ranges: Optional[Dict[str, List[float]]] = None
    produccion_kg: Optional[float] = None  # para KPIs si target=CEG
    precio_gas: float = DEFAULT_PRECIO_GAS
    factor_emision: float = DEFAULT_FE_CO2

class LogIn(BaseModel):
    id_maquina: Optional[int] = None
    timestamp: Optional[str] = None
    nivel: str
    kpis: Dict[str, Any]
    recomendaciones: Optional[Dict[str, Any]] = None
    raw: Optional[Dict[str, Any]] = None

# ========== Endpoints ==========

# Sirve CSVs como JSON (primeras N filas)
@app.get("/context/csv/{name}")
def context_csv(name: str, limit: int = Query(50, ge=1, le=500)):
    # mapea nombres amigables -> rutas reales
    registry = {
        "main": os.path.join(DATA_DIR, "main.csv"),
        "ceg_dataset": os.path.join(DATA_DIR, "ceg_dataset.csv"),
        "ahorro_dataset": os.path.join(DATA_DIR, "ahorro_dataset.csv"),
        "history": os.path.join(DATA_DIR, "history.csv"),
        "operations": os.path.join(DATA_DIR, "operations.csv"),
        # agrega aquí si quieres: "emisiones": ..., etc.
    }
    if name not in registry or not os.path.exists(registry[name]):
        return {"name": name, "rows": [], "count": 0}
    df = pd.read_csv(registry[name])
    head = df.head(limit).to_dict(orient="records")
    return {"name": name, "count": int(len(df)), "preview": head}

# Snapshot agregado para el agente (todo en un tiro)
@app.get("/context/snapshot")
def context_snapshot(top: int = 5, csv_limit: int = 30):
    out = {
        "thresholds": {
            "CEG": {"verde_max": 1.50, "amarillo_max": 1.75, "rojo_min": 2.00},
            "Ahorro": {"rojo_max": 0.00, "amarillo_max": 0.35, "verde_min": 0.7}
        },
        "importance": {
            "ceg_top": read_gain_csv(os.path.join(MODELS_DIR, "feature_importance_ceg_xgb_gain.csv"), top=top),
            "ahorro_top": read_gain_csv(os.path.join(MODELS_DIR, "feature_importance_ahorro_xgb_gain.csv"), top=top),
            "ie_top": read_gain_csv(os.path.join(MODELS_DIR, "feature_importance_ie_xgb_gain.csv"), top=top),
            "ifh_top": read_gain_csv(os.path.join(MODELS_DIR, "feature_importance_ifh_xgb_gain.csv"), top=top),
        },
        "latest": {
            "CEG": load_latest_row(CFG_DATASET_PATH),
            "Ahorro": load_latest_row(AHORRO_DATASET_PATH)
        },
        "csvs": {
            "main": context_csv("main", limit=csv_limit),
            "ceg_dataset": context_csv("ceg_dataset", limit=csv_limit),
            "ahorro_dataset": context_csv("ahorro_dataset", limit=csv_limit)
        }
    }
    return out

# --- NUEVO: Publicar thresholds para n8n/dash ---
@app.get("/thresholds")
def thresholds():
    return {
        "CEG": {"P50": CEG_P50, "P75": CEG_P75, "rule": "rojo > P75 ; amarillo > P50 ; verde <= P50"},
        "Ahorro": {"target": AHORRO_TARGET, "warn_band": AHORRO_WARN_BAND,
                             "rule": "verde >= target ; amarillo >= target - warn_band ; rojo < target - warn_band"}
    }

@app.get("/health")
def health():
    return {
        "ok": True,
        "models": {
            "ceg_loaded": ceg_bundle is not None,
            "ahorro_loaded": aho_bundle is not None
        },
        "paths": {
            "CEG_MODEL_PT": CEG_MODEL_PT,
            "AHO_MODEL_PT": AHO_MODEL_PT,
            "CFG_DATASET_PATH": CFG_DATASET_PATH,
            "AHORRO_DATASET_PATH": AHORRO_DATASET_PATH
        }
    }

@app.get("/features/{kpi}")
def feature_schema(kpi: str):
    k = kpi.lower()
    if k == "ceg" and ceg_bundle:
        return {"target": ceg_bundle["target"], "features": ceg_bundle["features"]}
    if k in ["ahorro", "ahorroenergetico"] and aho_bundle:
        return {"target": aho_bundle["target"], "features": aho_bundle["features"]}
    return {"error": "Modelo no cargado o KPI no reconocido"}

@app.get("/latest/{kpi}")
def latest_row(kpi: str):
    if kpi.lower() == "ceg":
        return {"kpi": "CEG", "latest": load_latest_row(CFG_DATASET_PATH)}
    elif kpi.lower() in ["ahorro", "ahorroenergetico"]:
        return {"kpi": "Ahorro", "latest": load_latest_row(AHORRO_DATASET_PATH)}
    else:
        return {"error": "KPI no reconocido"}

@app.get("/importance/{kpi}")
def importance_gain(kpi: str, top: int = Query(15, ge=1, le=50)):
    if kpi.lower() == "ceg":
        return {"kpi": "CEG", "gain_top": read_gain_csv(CEG_GAIN_CSV, top=top)}
    elif kpi.lower() in ["ahorro", "ahorroenergetico"]:
        return {"kpi": "Ahorro", "gain_top": read_gain_csv(AHO_GAIN_CSV, top=top)}
    elif kpi.lower() == "ie":
        return {"kpi": "IE", "gain_top": read_gain_csv(IE_GAIN_CSV, top=top)}
    elif kpi.lower() == "ifh":
        return {"kpi": "IFH", "gain_top": read_gain_csv(IFH_GAIN_CSV, top=top)}
    else:
        return {"error": "KPI no reconocido"}

@app.post("/predict/ceg")
def predict_ceg(inpt: PredictIn):
    if ceg_bundle is None:
        return {"error": "Modelo CEG no cargado"}
    X = ensure_dummies_and_align(inpt.features, ceg_bundle["features"])
    yhat = float(ceg_bundle["model"].predict(X)[0])

    # meta para el log
    meta = {
        "produccion_kg": inpt.produccion_kg,
        "precio_gas": inpt.precio_gas,
        "factor_emision": inpt.factor_emision,
        "metrics_model": ceg_bundle.get("metrics", {})
    }

    if inpt.produccion_kg is None:
        nivel = classify_ceg(yhat)
        out = {"ok": True, "CEG_pred": yhat, "nivel": nivel,
               "warning": "producion_kg no provista; KPIs no calculados",
               "metrics_model": ceg_bundle.get("metrics", {})}
        # LOG de predicción (sin KPIs completos)
        append_prediction_log(
            kpi="CEG",
            features=inpt.features,
            output={"CEG_pred": yhat},
            nivel=nivel,
            meta=meta
        )
        return out

    # Con KPIs
    kpis = kpis_from_ceg(yhat, inpt.produccion_kg, inpt.precio_gas, inpt.factor_emision)
    nivel = classify_ceg(kpis["CEG_pred"])
    out = {"ok": True, "nivel": nivel, "kpis": kpis, "metrics_model": ceg_bundle.get("metrics", {})}

    # LOG de predicción (con KPIs)
    append_prediction_log(
        kpi="CEG",
        features=inpt.features,
        output=kpis,
        nivel=nivel,
        meta=meta
    )
    return out


@app.post("/predict/ahorro")
def predict_ahorro(inpt: PredictIn):
    if aho_bundle is None:
        return {"error": "Modelo Ahorro no cargado"}
    X = ensure_dummies_and_align(inpt.features, aho_bundle["features"])
    yhat = float(aho_bundle["model"].predict(X)[0])
    nivel = classify_ahorro(yhat)
    out = {"ok": True, "Ahorro_pred": yhat, "nivel": nivel,
           "metrics_model": aho_bundle.get("metrics", {})}

    # LOG de predicción
    meta = {"metrics_model": aho_bundle.get("metrics", {})}
    append_prediction_log(
        kpi="Ahorro",
        features=inpt.features,
        output={"Ahorro_pred": yhat},
        nivel=nivel,
        meta=meta
    )
    return out

@app.get("/latest/predict/{kpi}")
def latest_prediction(kpi: str):
    row = _latest_prediction_for_kpi(kpi)
    return {"kpi": kpi, "latest_prediction": row, "ok": bool(row)}

# alias por si escribes "lastest"
@app.get("/lastest/predict/{kpi}")
def lastest_prediction_alias(kpi: str):
    return latest_prediction(kpi)

@app.get("/predictions")
def list_predictions(limit: int = 5):
    if not os.path.exists(PRED_LOG_CSV):
        return {"items": [], "count": 0}
    df = pd.read_csv(PRED_LOG_CSV)
    df = df.tail(limit)
    # No expandimos JSON aquí para ahorrar payload
    return {"items": df.to_dict(orient="records"), "count": int(len(df))}

@app.post("/predictions/rotate")
def predictions_rotate():
    if not os.path.exists(PRED_LOG_CSV):
        raise HTTPException(status_code=404, detail="No hay predicciones para rotar.")
    ts = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    dst = os.path.join(DATA_DIR, f"calismart_predictions_log_{ts}.csv")
    os.rename(PRED_LOG_CSV, dst)
    pd.DataFrame([], columns=["timestamp_pred","kpi","nivel","features_json","output_json","meta_json"]).to_csv(PRED_LOG_CSV, index=False)
    return {"rotated_to": dst, "new_file": PRED_LOG_CSV}

@app.post("/counterfactuals/{kpi}")
def counterfactuals(kpi: str, inpt: CFIn):
    k = kpi.lower()
    bundle = None
    if k == "ceg":
        bundle = ceg_bundle
    elif k in ["ahorro", "ahorroenergetico"]:
        bundle = aho_bundle
    if bundle is None:
        return {"error": "Modelo no cargado o KPI no reconocido"}

    scenarios = sample_counterfactuals(bundle, inpt.base_features, n=inpt.n, top_k=inpt.top_k, ranges=inpt.ranges)

    # Añade clasificación y KPIs si aplica
    target = bundle["target"].lower()
    for s in scenarios:
        if target == "ceg":
            if inpt.produccion_kg is not None:
                s["kpis"] = kpis_from_ceg(s["pred"], inpt.produccion_kg, inpt.precio_gas, inpt.factor_emision)
                s["nivel"] = classify_ceg(s["kpis"]["CEG_pred"])
            else:
                s["nivel"] = classify_ceg(s["pred"])
        else:
            s["nivel"] = classify_ahorro(s["pred"])

    return {"ok": True, "target": bundle["target"], "scenarios": scenarios}

@app.post("/log")
def log_event(inpt: LogIn):
    os.makedirs(DATA_DIR, exist_ok=True)
    row = {
        "timestamp_evento": datetime.utcnow().isoformat(),
        "timestamp_dato": inpt.timestamp,
        "id_maquina": inpt.id_maquina,
        "nivel": inpt.nivel,
        "kpis": json.dumps(inpt.kpis, ensure_ascii=False),
        "recomendaciones": json.dumps(inpt.recomendaciones, ensure_ascii=False) if inpt.recomendaciones else None,
        "raw": json.dumps(inpt.raw, ensure_ascii=False) if inpt.raw else None
    }
    header = not os.path.exists(LOG_CSV)
    pd.DataFrame([row]).to_csv(LOG_CSV, mode="a", header=header, index=False)
    return {"ok": True, "logged_to": LOG_CSV}
