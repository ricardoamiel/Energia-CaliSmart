import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import json
import random
import scipy.stats as stats
import warnings
import shap
import os
import gc 

gc.collect()
os.listdir("data")

# CALCULO NUEVOS FEATURES

df_path = os.path.join("data","main_prep_kpis.csv")
df = pd.read_csv(df_path)

df.info()

FACTOR_EMISION_DEFAULT = 1.94
# FUENTES
# https://www.ipcc.ch/site/assets/uploads/2018/02/ipcc_wg3_ar5_annex-ii.pdf?utm_source=chatgpt.com
# https://www.epa.gov/sites/default/files/2020-09/documents/1.4_natural_gas_combustion.pdf?utm_source=chatgpt.com

df["temperatura_delta_C"] = df["temperatura_camara_C"] - df["temperatura_camara_C"]
df["consumo_gas_intervalo_nm3"] = df["caudal_gas_nm3_h"] * 0.25
df["eficiencia_termica_calc"] = np.divide(df["temperatura_camara_C"] * (df["consumo_energetico_kWh"] != 0).astype(int), df["consumo_energetico_kWh"]+1e-16)
df["emisiones_estimadas_kgCO2e"] = df["consumo_gas_intervalo_nm3"] * FACTOR_EMISION_DEFAULT
df["produccion_activa"] = df["produccion_activa"].astype(int)
df["consumo_fuera_horario_nm3"] =  df["produccion_activa"] * df["consumo_gas_intervalo_nm3"]

#==================================================
# KPIS CALCULATIONS
# df.info()
df["CEG"] = np.where(df["produccion_kg"]==0, 0, df["caudal_gas_nm3_h"]*0.25/df["produccion_kg"]) 
df["AhorroEnergético"]= np.where(df["consumo_energetico_kWh"] == 0, 0, df["energia_util_kWh"] * 100 / (df["consumo_energetico_kWh"] + 1e-16))
df["IE"]  = np.where(df["produccion_kg"] == 0, 0, df["emisiones_estimadas_kgCO2e"] / (df["produccion_kg"] + 1e-16))
df["IFH"] = df["produccion_activa"] * df["consumo_gas_intervalo_nm3"] * 100 / df["consumo_gas_intervalo_nm3"].sum()


# {
#     "CEG": "Consumo específico de gas",
#     "AhorroEnergético": "Ahorro Energético",
#     "IE": "Intensidad de Emisiones",
#     "IFH": "Índice de Fugas o sobreconsumo horario" 
# }

# [
#     'timestamp', 'id', 'temperatura_camara_C', 'temperatura_escape_C',  
#     'temperatura_ambiente', 'presion_gas_bar',
#     'presion_aire_combustion_bar', 'flujo_aire_combustion_m3_h',        
#     'produccion_kg', 'humedad_producto_%', 'caudal_gas_nm3_h',
#     'consumo_energetico_kWh', 'energia_util_kWh', 'produccion_activa',  
#     'dias_despues_ultimo_mantenimiento', 'tipo_del_ultimo_mantenimiento',
#     'observaciones_ultimo_mantenimiento', 'dias_despues_ultima_operacion',
#     'tipo_evento_ultima_operacion', 'duracion_ultima_operacion',        
#     'dias_despues_ultima_actualizacion', 'nombre_maquina',
#     'anio_fabricacion', 'estado_mantenimiento', 'tipo_proceso', 'modelo',
#     'fabricante', 'ubicacion_planta'
# ]

# id_cols = ["id","anio_fabricacion"]
# for c in df.drop(columns=id_cols).columns:
#     print("{} - {}".format(c, len(df[c].unique())))

useless_cols = ["tipo_del_ultimo_mantenimiento","observaciones_ultimo_mantenimiento","tipo_evento_ultima_operacion","duracion_ultima_operacion","dias_despues_ultima_actualizacion","nombre_maquina","estado_mantenimiento","tipo_proceso","modelo","fabricante","ubicacion_planta","temperatura_delta_C","anio_fabricacion"]


ids_cols = ["id","timestamp"]
df = df.drop(columns=useless_cols)

# for c in df.drop(columns=ids_cols).columns:
#     print("{}-{}".format(c, len(df[c].unique())))

useless_cols = ["dias_despues_ultima_operacion"]
df = df.drop(columns=useless_cols)
# df.info()
# df.iloc[0]

df["timestamp"] = pd.to_datetime(df["timestamp"])
# ids_df = df[ids_cols]
# tmp_df = df.copy()


# nums_df = df.drop(columns=ids_cols).select_dtypes(include="number")
# nums_df.info()
master_df = df.copy()
master_df.info()
# ===================================================
# FEATURE ENGINEERING CONSUMO ESPECÍFICO DE GAS (CEG)
features_ceg = [
    "temperatura_camara_C",
    "temperatura_escape_C",
    "humedad_producto_%",
    "dias_despues_ultimo_mantenimiento",
    "presion_gas_bar",
    "presion_aire_combustion_bar"
]
target_ceg = ["CEG"]

df = df[features_ceg + target_ceg + ids_cols].copy()
def add_temporal_features(tmp_df, date_col = "timestamp"):
    df = tmp_df.copy()
    end_month_window = 3
    df['hora'] = df[date_col].dt.hour
    df['dia_semana'] = df[date_col].dt.dayofweek
    df["es_fin_de_semana"] = (df["dia_semana"]>=5)
    df["es_inicio_de_semana"] = (df["dia_semana"]<=2)
    df['days_to_month_end'] = (df[date_col] + pd.offsets.MonthEnd(0) - df[date_col]).dt.days
    conditions = [
        df['days_to_month_end'] > 10,
        (df['days_to_month_end'] <= 10) & (df['days_to_month_end'] > end_month_window),
        df['days_to_month_end'] <= end_month_window
    ]
    choices = ['early_month', 'late_month', 'end_window']
    df['month_position'] = np.select(conditions, choices, default='unknown')
    return df

tmp_df = df.copy()
df = add_temporal_features(tmp_df)
df.info()

data_path = os.path.join("data","ceg_dataset.csv")
df.to_csv(data_path, index=False) ; gc.collect()

# ===================================================
# FEATURE ENGINEERING AHORRO DE ENERGÍA
df = master_df.copy()
features_ahorro = [
    # "eficiencia_termica_calc",
    "temperatura_escape_C",
    "dias_despues_ultimo_mantenimiento",
    "produccion_activa",
    "flujo_aire_combustion_m3_h"
]
target_ahorro = ["AhorroEnergético"]

ahorro_df = df[features_ahorro + target_ahorro + ids_cols]
tmp_df = ahorro_df.copy()
ahorro_df = add_temporal_features(tmp_df)
ahorro_df.info()

data_path = os.path.join("data","ahorro_dataset.csv")
ahorro_df.to_csv(data_path, index=False) ; gc.collect()


# num_df = ahorro_df.drop(columns=ids_cols + target_ahorro).select_dtypes(include=[np.number])
# obj_cols = ahorro_df.drop(columns=ids_cols + target_ahorro).select_dtypes(include=['object']).columns



# ===================================================
# FEATURE ENGINEERING Intensidad de Emisiones
df = master_df.copy()
features_ahorro = [
    "caudal_gas_nm3_h",
    "produccion_kg",
    "temperatura_camara_C",
    "emisiones_estimadas_kgCO2e",
    "flujo_aire_combustion_m3_h",
    "presion_gas_bar"
]
target_ahorro = ["IE"]

ie_df = df[features_ahorro + target_ahorro + ids_cols]
tmp_df = ie_df.copy()
ie_df = add_temporal_features(tmp_df)
ie_df.info()

data_path = os.path.join("data","ie_dataset.csv")
ie_df.to_csv(data_path, index=False) ; gc.collect()



# num_df = ie_df.drop(columns=ids_cols + target_ahorro).select_dtypes(include=[np.number])
# obj_cols = ie_df.drop(columns=ids_cols + target_ahorro).select_dtypes(include=['object']).columns

# ===================================================
# FEATURE ENGINEERING Índice de Fugas/Sobreconsumo Horario
df = master_df.copy()
features_ahorro = [
    "produccion_activa",
    "consumo_gas_intervalo_nm3",
    "consumo_fuera_horario_nm3",
    "temperatura_camara_C",
    "dias_despues_ultimo_mantenimiento",
    "temperatura_ambiente",
    "presion_gas_bar"
]
target_ahorro = ["IFH"]

ifh_df = df[features_ahorro + target_ahorro + ids_cols]
tmp_df = ifh_df.copy()
ifh_df = add_temporal_features(tmp_df)
ifh_df.info()

data_path = os.path.join("data","ifh_dataset.csv")
ifh_df.to_csv(data_path, index=False) ; gc.collect()



# num_df = ahorro_df.drop(columns=ids_cols + target_ahorro).select_dtypes(include=[np.number])
# obj_cols = ahorro_df.drop(columns=ids_cols + target_ahorro).select_dtypes(include=['object']).columns

#==================================================
# LIMPIANDO OUTLIERS

from sklearn.preprocessing import StandardScaler
sc = StandardScaler()
num_df = sc.fit_transform(num_df)
num_df = pd.DataFrame(num_df, columns=sc.feature_names_in_)

factor = [1,2,3]
cols_std_df = ["<=|{}*std|".format(f) for f in factor] 
count_c = {col_std:[] for col_std in cols_std_df}
count_c[">|3*std|"] = []

for c in num_df.columns:
    check = num_df[c].describe()
    std = check.loc["std"]
    for idx, col_std in enumerate(cols_std_df):
        std_c = np.sum(np.abs(num_df[c]) <= factor[idx]*std)
        count_c[col_std].append(std_c)
        
    count_c[">|3*std|"].append(len(num_df[c]))

std_df = pd.DataFrame(count_c, index=num_df.columns)
std_df = std_df.T.copy()
tmp_df = std_df.diff(periods=1)
tmp_df.iloc[0,:] = std_df.iloc[0,:]
std_df = tmp_df.T.copy()

num_df.columns
num_df.info()
std_df.index = [i_s[:15] + "..." for i_s in std_df.index]
print(std_df)

total = []
for col_n in num_df.columns:
    check = num_df[col_n].describe()
    std = check.loc["std"]
    total.extend(num_df[np.abs(num_df[col_n]) > 2*std].index)

print(len(pd.Series(total).unique()))

remove_outliers = pd.Series(total).unique()

print(ahorro_df.shape)
tmp_df = ahorro_df[ids_cols + target_ahorro + list(num_df.columns) + list(obj_cols)].drop(remove_outliers,axis=0).reset_index(drop=True)
print(tmp_df.shape)
gc.collect()

ahorro_df.columns.sort_values()
tmp_df.columns.sort_values()

date_col = "timestamp"
end_month_window = 3
tmp_df['hora'] = tmp_df[date_col].dt.hour
tmp_df['dia_semana'] = tmp_df[date_col].dt.dayofweek
tmp_df["es_fin_de_semana"] = (tmp_df["dia_semana"]>=5)
tmp_df["es_inicio_de_semana"] = (tmp_df["dia_semana"]<=2)
tmp_df['days_to_month_end'] = (tmp_df[date_col] + pd.offsets.MonthEnd(0) - tmp_df[date_col]).dt.days
conditions = [
    tmp_df['days_to_month_end'] > 10,
    (tmp_df['days_to_month_end'] <= 10) & (tmp_df['days_to_month_end'] > end_month_window),
    tmp_df['days_to_month_end'] <= end_month_window
]

choices = ['early_month', 'late_month', 'end_window']
tmp_df['month_position'] = np.select(conditions, choices, default='unknown')

tmp_df.info()
data_path = os.path.join("data", "ahorro_dataset.csv")
tmp_df.to_csv(data_path, index=False)
gc.collect()