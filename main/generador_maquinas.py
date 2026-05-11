# sim_maquinas_hr2200.py
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

# -----------------------------
# CONFIGURACIÓN
# -----------------------------
np.random.seed(2025)

id_maquina = 1
nombre_maquina = "Horno Rotativo ALICORP HR-2200"
anio_fabricacion = 2020
modelo = "HR-2200"
fabricante = "ALICORP"
tipo_proceso = "Secado y cocción de productos alimenticios"
ubicacion_planta = "Planta Callao (Simulada)"

# Periodo coherente con el dataset de mediciones
start_date = datetime(2024, 1, 1)
end_date = start_date + timedelta(days=90)
out_dir = "data"
os.makedirs(out_dir, exist_ok=True)

# -----------------------------
# GENERADOR DE MANTENIMIENTOS
# -----------------------------
def generar_mantenimientos(inicio, fin):
    """
    Genera eventos de mantenimiento preventivo y correctivo
    durante el periodo de simulación.
    """
    mantenimientos = []
    tipos = [
        ("Mantenimiento preventivo", "Limpieza de cámara, inspección quemadores"),
        ("Cambio de filtros de aire", "Mejora tiraje y estabilidad de llama"),
        ("Calibración sensores", "Ajuste PID temperatura; mejora eficiencia térmica"),
        ("Lubricación rodamientos", "Reducción de vibraciones y ruido"),
        ("Inspección general", "Verificación de válvulas, ventiladores y sellos")
    ]

    fechas = pd.date_range(inicio, fin, freq="30D")
    for fecha in fechas:
        tipo, obs = tipos[np.random.randint(0, len(tipos))]
        mantenimientos.append({
            "fecha": fecha.strftime("%Y-%m-%d"),
            "tipo": tipo,
            "observaciones": obs
        })
    return mantenimientos

# -----------------------------
# GENERADOR DE EVENTOS OPERATIVOS
# -----------------------------
def generar_eventos_operativos(inicio, fin):
    """
    Genera eventos operativos: paradas, pruebas, sobrecargas, etc.
    """
    eventos = []
    tipos_evento = [
        ("Parada programada", 60),
        ("Prueba de carga nominal", 30),
        ("Sobrecarga temporal", 45),
        ("Arranque en frío", 90),
        ("Microcorte eléctrico", 10)
    ]

    n_eventos = np.random.randint(3, 6)
    fechas = [inicio + timedelta(days=int(np.random.uniform(10, (fin - inicio).days))) for _ in range(n_eventos)]

    for fecha in sorted(fechas):
        evento, duracion = tipos_evento[np.random.randint(0, len(tipos_evento))]
        eventos.append({
            "fecha": fecha.strftime("%Y-%m-%d %H:%M"),
            "evento": evento,
            "duracion_min": duracion
        })
    return eventos

# -----------------------------
# ESTADO Y FECHA DE MANTENIMIENTO
# -----------------------------
mantenimientos = generar_mantenimientos(start_date, end_date)
eventos_operativos = generar_eventos_operativos(start_date, end_date)

fecha_ultimo_mantenimiento = max(pd.to_datetime([m["fecha"] for m in mantenimientos]))
estado_mantenimiento = np.random.choice(
    ["Óptimo", "En observación", "Requiere calibración"],
    p=[0.6, 0.3, 0.1]
)

# -----------------------------
# CONSTRUCCIÓN DEL DATAFRAME
# -----------------------------
row = {
    "id_maquina": id_maquina,
    "nombre_maquina": nombre_maquina,
    "anio_fabricacion": anio_fabricacion,
    "estado_mantenimiento": estado_mantenimiento,
    "historial_mantenimiento": json.dumps(mantenimientos, ensure_ascii=False),
    "eventos_operativos": json.dumps(eventos_operativos, ensure_ascii=False),
    "tipo_proceso": tipo_proceso,
    "modelo": modelo,
    "fabricante": fabricante,
    "ubicacion_planta": ubicacion_planta,
    "fecha_ultimo_mantenimiento": fecha_ultimo_mantenimiento.strftime("%Y-%m-%d")
}

df = pd.DataFrame([row])

# -----------------------------
# GUARDAR RESULTADO
# -----------------------------
path = os.path.join(out_dir, f"raw_maquina.csv")
df.to_csv(path, index=False)

print("✅ Dataset de máquinas generado:")
print(f"Archivo: {path}")
print("\n--- Vista previa ---")
print(df.T)

df.iloc[0,4]
df.iloc[0,5]