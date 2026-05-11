# sim_hr2200_mediciones.py
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import os

# -----------------------------
# CONFIGURACIÓN GENERAL
# -----------------------------
np.random.seed(2025)
machine_id = "ALICORP_HR-2200"
start_date = datetime(2024, 1, 1)
days = 90                  # Simula 30 días (puedes cambiar)
# freq = "H"                 # "H" = cada hora, "15T" = cada 15 min
freq = "15t"                 # "H" = cada hora, "15T" = cada 15 min
out_dir = "data"

# -----------------------------
# PARÁMETROS BASE DEL HORNO
# -----------------------------
temp_camara_base = 200        # °C - temperatura nominal de cámara
temp_escape_base = 180        # °C - gases de salida
presion_gas_base = 2.5        # bar
presion_aire_base = 1.1       # bar
flujo_aire_base = 5200        # m3/h
caudal_gas_base = 1100        # Nm3/h
produccion_base = 300         # kg/h
humedad_producto_base = 6.0   # %
poder_calorifico_gas = 10.8   # kWh/Nm3
eficiencia_termica_media = 0.75

# -----------------------------
# FUNCIONES AUXILIARES
# -----------------------------
def simulate_hourly_variation(base, cv=0.05):
    """Introduce variación aleatoria normal alrededor del valor base"""
    return np.random.normal(base, base * cv)

def simulate_day_profile(ts):
    """Aplica patrón horario: noche (baja carga), día (alta carga)"""
    hour = ts.hour
    if 6 <= hour <= 18:
        return 1.0   # horario productivo
    elif 18 < hour <= 22:
        return 0.7
    else:
        return 0.3   # menor producción y gas

# -----------------------------
# SIMULACIÓN PRINCIPAL
# -----------------------------
timestamps = pd.date_range(start=start_date, periods=days * 24, freq=freq)
rows = []
for i, ts in enumerate(timestamps):
    # patrón diario de carga
    factor_horario = simulate_day_profile(ts)

    # --- Variables base ---
    temperatura_ambiente = simulate_hourly_variation(25, 0.15)
    temperatura_camara_C = simulate_hourly_variation(temp_camara_base * factor_horario, 0.03)
    temperatura_escape_C = simulate_hourly_variation(temp_escape_base * factor_horario, 0.04)
    presion_gas_bar = simulate_hourly_variation(presion_gas_base, 0.05)
    presion_aire_combustion_bar = simulate_hourly_variation(presion_aire_base, 0.04)
    flujo_aire_combustion_m3_h = simulate_hourly_variation(flujo_aire_base * factor_horario, 0.08)
    caudal_gas_nm3_h = simulate_hourly_variation(caudal_gas_base * factor_horario, 0.06)

    # --- Producción ---
    produccion_kg = simulate_hourly_variation(produccion_base * factor_horario, 0.07)
    humedad_producto = simulate_hourly_variation(humedad_producto_base, 0.10)

    # --- Energía ---
    consumo_energetico_kWh = caudal_gas_nm3_h * poder_calorifico_gas
    energia_util_kWh = consumo_energetico_kWh * eficiencia_termica_media * np.random.uniform(0.97, 1.03)

    # --- Producción activa ---
    produccion_activa = bool(factor_horario > 0.4 and produccion_kg > 50)

    rows.append({
        "timestamp": ts,
        "id_maquina": 1,
        "temperatura_camara_C": round(temperatura_camara_C, 2),
        "temperatura_escape_C": round(temperatura_escape_C, 2),
        "temperatura_ambiente": round(temperatura_ambiente, 2),
        "presion_gas_bar": round(presion_gas_bar, 3),
        "presion_aire_combustion_bar": round(presion_aire_combustion_bar, 3),
        "flujo_aire_combustion_m3_h": round(flujo_aire_combustion_m3_h, 2),
        "produccion_kg": round(produccion_kg, 2),
        "humedad_producto_%": round(humedad_producto, 2),
        "caudal_gas_nm3_h": round(caudal_gas_nm3_h, 2),
        "consumo_energetico_kWh": round(consumo_energetico_kWh, 2),
        "energia_util_kWh": round(energia_util_kWh, 2),
        "produccion_activa": produccion_activa
    })

# -----------------------------
# CREACIÓN DEL DATAFRAME FINAL
# -----------------------------
df = pd.DataFrame(rows)

# Validaciones básicas
df["timestamp"] = pd.to_datetime(df["timestamp"])
df["produccion_activa"] = df["produccion_activa"].astype(bool)

# -----------------------------
# GUARDAR RESULTADOS
# -----------------------------
os.makedirs(out_dir, exist_ok=True)
csv_path = os.path.join(out_dir, f"raw_emisiones_produccion.csv")
df.to_csv(csv_path, index=False)

print(f"✅ Dataset generado: {csv_path}")
print(f"Filas: {len(df)}, Columnas: {len(df.columns)}")
print(df.head(5))
df.shape