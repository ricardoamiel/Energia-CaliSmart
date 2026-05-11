# sim_industrial_hr2200.py
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import os

np.random.seed(2025)

machine_id = "ALICORP_HR-2200"
start_date = datetime(2024, 1, 1)
days = 365
emission_factor_kg_per_m3 = 2.0   # AJUSTABLE: kg CO2 / m3 gas
out_dir = "."  # carpeta de salida (.) ó cambia a la que prefieras

rows = []
# Parámetros estimados (puedes ajustar)
prod_mean = 320.0        # ton/día (promedio de producción de la máquina)
prod_cv   = 0.08         # variabilidad diaria de producción (8%)
spec_mean = 8.0          # m3 gas / ton (consumo específico antes)
spec_cv   = 0.06         # variabilidad del consumo específico (6%)

# Intervención (ej.: medidas de optimización, mantenimiento)
intervention_day = start_date + timedelta(days=180)
reduction_relative = 0.06  # 6% reducción en consumo específico al aplicar medidas

for d in range(days):
    ts = start_date + timedelta(days=d)
    # producción diaria con ruido
    prod = np.random.normal(prod_mean, prod_mean*prod_cv)
    prod = max(prod, 0.0)
    # consumo específico (diario)
    spec = np.random.normal(spec_mean, spec_mean*spec_cv)
    spec = max(spec, 0.0)
    periodo = "antes" if ts < intervention_day else "despues"
    if periodo == "despues":
        spec = spec * (1 - reduction_relative)
    consumo_m3 = prod * spec
    # efectos menores
    month = ts.month
    if month in [6,7,8]:
        consumo_m3 *= 1.03
    if ts.weekday() >= 5:
        consumo_m3 *= 0.98
    # anomalías ocasionales
    flag_anomaly = False
    if np.random.rand() < 0.01:
        flag_anomaly = True
        consumo_m3 *= np.random.uniform(1.5, 3.0)
    calidad = "normal"
    if np.random.rand() < 0.005:
        calidad = "incompleto"
    emisiones_kg = consumo_m3 * emission_factor_kg_per_m3

    rows.append({
        "machine_id": machine_id,
        "timestamp": ts.strftime("%Y-%m-%d"),
        "periodo": periodo,
        "produccion_ton": round(prod, 3),
        "consumo_m3": round(consumo_m3, 3),
        "consumo_especifico_m3_por_ton": round((consumo_m3 / prod) if prod>0 else 0.0, 4),
        "emisiones_kgCO2e": round(emisiones_kg, 3),
        "flag_anomalia": bool(flag_anomaly),
        "calidad_lectura": calidad
    })

df = pd.DataFrame(rows)

# Guardar detalle diario y resumen antes/después
csv_path = os.path.join(out_dir, f"sim_industrial_{machine_id}_365d.csv")
df.to_csv(csv_path, index=False)

summary = df.groupby("periodo").agg(
    dias=("timestamp","count"),
    produccion_total_ton=("produccion_ton","sum"),
    consumo_total_m3=("consumo_m3","sum"),
    consumo_especifico_promedio_m3_por_ton=("consumo_especifico_m3_por_ton","mean"),
    emisiones_total_kg=("emisiones_kgCO2e","sum"),
    dias_anomalias=("flag_anomalia","sum")
).reset_index()

summary["emisiones_total_tonCO2e"] = (summary["emisiones_total_kg"]/1000).round(3)
summary_path = os.path.join(out_dir, f"summary_sim_industrial_{machine_id}.csv")
summary.to_csv(summary_path, index=False)

print("Archivos generados:")
print(" - Detalle diario:", csv_path)
print(" - Resumen antes/después:", summary_path)