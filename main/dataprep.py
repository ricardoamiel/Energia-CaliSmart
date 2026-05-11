import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import json
import os
import gc 
import warnings
gc.collect()

data_path = os.path.join("data", "raw_emisiones_produccion.csv")


# cols = ["timestamp", "id","temperatura_camara_C", "temperatura_escape_C", "temperatura_ambiente", "presion_gas_bar", "presion_aire_combustion_bar", "flujo_aire_combustion_m3_h","produccion_kg", "humedad_producto_%","caudal_gas_nm3_h", "consumo_energetico_kWh", "energia_util_kWh","estado_operacion", "produccion_activa","dias_despues_del_ultimo_mantenimiento", "temperatura_delta_C", "consumo_gas_intervalo_nm3", "emisiones_estimadas_kgCO2e", "eficiencia_termica_calc","tipo_del_ultimo_mantenimiento"]
# for c in cols:
#     print("\"{}\",".format(c)
# )



"timestamp",
"id",
"temperatura_camara_C",
"temperatura_escape_C",
"temperatura_ambiente",
"presion_gas_bar",
"presion_aire_combustion_bar",
"flujo_aire_combustion_m3_h",
"produccion_kg",
"humedad_producto_%",
"caudal_gas_nm3_h",
"consumo_energetico_kWh",
"energia_util_kWh",
"produccion_activa",
# "estado_operacion",
# "dias_despues_del_ultimo_mantenimiento",
# "temperatura_delta_C",
# "consumo_gas_intervalo_nm3",
# "emisiones_estimadas_kgCO2e",
# "eficiencia_termica_calc",
# "tipo_del_ultimo_mantenimiento"


df = pd.read_csv(data_path, parse_dates=["timestamp"])
# del df_emisiones_prod
# df.head()
# df.info()
# df.dtypes

# bool_df = df.select_dtypes(include=['bool'])
# num_df = df.select_dtypes(include=[np.number])
# obj_df = df.select_dtypes(include=['object'])
# dt_df = df.select_dtypes(include=['datetime64'])
# df.describe()

# REVISANDO DIVERSIDAD
# for c_df in df.columns:
#     print("{} - {}".format(c_df, len(df[c_df].unique())))

# df.isna().sum(axis=0)

registro_por_dia = df[["id_maquina","timestamp"]].value_counts()
registro_por_dia[registro_por_dia>1]


# remove_cols = [
#     "intensidad_emisiones_kgCO2e_kgProd", # SOLO TIENE UN VALOR ÚNICO, ES UNIFORME NO PERMITE DIFERENCIAR DEL UNIVERSO DE LA DISTRIBUCIÓN DEL TARGET
# ]

# df = df.drop(columns=remove_cols)

# df.columns
# df.info()

data_path = os.path.join("data","emisiones.csv")
df.to_csv(data_path, index=False)

gc.collect()

#========================================================
import pandas as pd
import os 
import json 
# gc.collect()
machines_dataset_path = os.path.join("data", "raw_maquina.csv")
m_df = pd.read_csv(machines_dataset_path)

# m_df.head()
# m_df.info()
# m_df.iloc[0,4]
# m_df.iloc[0,5]
# import time 
# for c_df in m_df.columns:
#     print("=========================", flush=True)
#     # time.sleep(1)
#     print("Col: {}".format(c_df))
#     print(str(m_df[c_df].values), flush=True)

m_df["fecha_ultimo_mantenimiento"] = pd.to_datetime(m_df["fecha_ultimo_mantenimiento"])
m_df['fecha_ultimo_mantenimiento'] = m_df['fecha_ultimo_mantenimiento'].dt.strftime('%Y-%m-%d')

#==========================================================

hist_df = []
ops_df = []

# print(m_df.columns)

for idx, group in m_df.groupby(by=["id_maquina","fecha_ultimo_mantenimiento"]):
    id, fecha_registro = idx
    list_hist=group["historial_mantenimiento"].tolist()
    list_ops=group["eventos_operativos"].tolist()

    for h in list_hist:
        h_json = json.loads(h)
        for tmp in h_json:
            tmp = {"hist_{}".format(k):v for k,v in tmp.items()}
            tmp["id"] = id; tmp["fecha_ultimo_mantenimiento"] = fecha_registro
            hist_df.append(tmp)
    for o in list_ops:
        o_json = json.loads(o)
        for tmp in o_json:
            tmp = {"ops_{}".format(k):v for k,v in tmp.items()}
            tmp["id"] = id; tmp["fecha_ultimo_mantenimiento"] = fecha_registro
            ops_df.append(tmp)

hist_df = pd.DataFrame(hist_df)
ops_df = pd.DataFrame(ops_df)

# print(hist_df.iloc[-1])
# print(ops_df.iloc[-1])
# print(hist_df.shape)
# print(ops_df.shape)

hist_path = os.path.join("data", "history.csv")
hist_df.to_csv(hist_path, index=False)
ops_path = os.path.join("data", "operations.csv")
ops_df.to_csv(ops_path, index=False)

gc.collect()
#==========================================================
# LAS RETIRAMOS PARA LIMPIAR EL DATASET MAQUINAS
remove_cols = ["historial_mantenimiento", "eventos_operativos"]
m_df = m_df.drop(columns=remove_cols)

machines_dataset_path = os.path.join("data", "maquina.csv")
m_df.to_csv(machines_dataset_path, index=False)

gc.collect()
# sns.kdeplot(data=dtmp_df, x="flipper_length_mm", hue="species", multiple="stack")

#===========================================
# MERGE DATASETS
from pandas import Timedelta

emisiones_path = os.path.join("data", "emisiones.csv")
ems_df = pd.read_csv(emisiones_path, parse_dates=["timestamp"])

machines_path = os.path.join("data", "maquina.csv")
mach_df = pd.read_csv(machines_path)

history_path = os.path.join("data", "history.csv")
hist_df = pd.read_csv(history_path)

operations_path = os.path.join("data", "operations.csv")
ops_df = pd.read_csv(operations_path)

ems_df = ems_df.rename(columns={"id_maquina":"id"})
mach_df = mach_df.rename(columns={"id_maquina":"id"})

hist_df["hist_fecha"] = pd.to_datetime(hist_df["hist_fecha"])
ops_df["ops_fecha"] = pd.to_datetime(ops_df["ops_fecha"])
mach_df["fecha_ultimo_mantenimiento"] = pd.to_datetime(mach_df["fecha_ultimo_mantenimiento"])
# NUEVAS COLUMNAS PARA MEZCLAR LOS DATOS, COMO EL HISTORIAL Y OPERACIONES NO TIENEN UNA RELACION DIRECTA, LOS UNIREMOS REFERENCIANDO EL TIEMPO DESDE EL ULTIMO REGISTRO Y OPERACION EN LAS FECHAS DE EMISIONES

# print(hist_df["hist_fecha"].min())
# print(ops_df.iloc[-1]["ops_fecha"].min())
# print(ems_df["timestamp"].min())
# mach_df.columns

hist_cols = ['hist_tipo', 'hist_observaciones']
ops_cols = ['ops_evento', 'ops_duracion_min']
mach_cols = [
    "nombre_maquina",
    "anio_fabricacion",
    "estado_mantenimiento",
    "tipo_proceso",
    "modelo",
    "fabricante",
    "ubicacion_planta",
    ]

new_register = []

transform = [
    (hist_cols, "hist_fecha",hist_df),
    (ops_cols, "ops_fecha",ops_df),
    (mach_cols, "fecha_ultimo_mantenimiento",mach_df)
]
for idx, row in ems_df[["id","timestamp"]].iterrows():
    row_feature = []
    for col_feat, col_date, feature_df in transform:
        tmp_df = feature_df[feature_df["id"] == row["id"]].copy()
        last_date = tmp_df[tmp_df[col_date] <= row["timestamp"]][col_date].max()
        
        if pd.isna(last_date):
            last_date = tmp_df[col_date].min()
            
            last_feat = tmp_df[tmp_df[col_date] == last_date].iloc[0][col_feat] 

            last_date = row["timestamp"] - Timedelta(days=30)
        else:
            last_feat = tmp_df[tmp_df[col_date] == last_date].iloc[0][col_feat] 
            
        
        last_num_days = (row["timestamp"] - last_date).days
        row_feature.append(last_num_days)
        row_feature = row_feature + last_feat.tolist()
    new_register.append(row_feature)


# mach_df.loc[0]
# ems_df.loc[0]
# new_register[-1]
# ops_cols
# hist_df.iloc[0]
new_cols = [
    "dias_despues_ultimo_mantenimiento",
    "tipo_del_ultimo_mantenimiento",
    "observaciones_ultimo_mantenimiento",
    "dias_despues_ultima_operacion",
    "tipo_evento_ultima_operacion",
    "duracion_ultima_operacion",
    "dias_despues_ultima_actualizacion",
    "nombre_maquina",
    "anio_fabricacion",
    "estado_mantenimiento",
    "tipo_proceso",
    "modelo",
    "fabricante",
    "ubicacion_planta",
    ]
new_df = pd.DataFrame(new_register,  columns=new_cols)

df = pd.concat([ems_df, new_df], axis=1)

df_path = os.path.join("data","main_prep_kpis.csv")
df.to_csv(df_path,index=False) ; gc.collect()
df.info()


with open("input_variables.json", "w") as f:
    json.dump(df.columns.tolist(), f)

gc.collect()
