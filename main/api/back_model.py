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
import xgboost as xgb
from sklearn.preprocessing import OneHotEncoder
from sklearn.preprocessing import StandardScaler
from fastapi import HTTPException
from joblib import dump, load

gc.collect()
os.listdir("data")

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

def add_features(master_df: pd.DataFrame):
    df = master_df.copy()
    FACTOR_EMISION_DEFAULT = 1.94
    df["temperatura_delta_C"] = df["temperatura_camara_C"] - df["temperatura_camara_C"]
    df["consumo_gas_intervalo_nm3"] = df["caudal_gas_nm3_h"] * 0.25
    df["eficiencia_termica_calc"] = np.divide(df["temperatura_camara_C"] * (df["consumo_energetico_kWh"] != 0).astype(int), df["consumo_energetico_kWh"]+1e-16)
    df["emisiones_estimadas_kgCO2e"] = df["consumo_gas_intervalo_nm3"] * FACTOR_EMISION_DEFAULT
    df["produccion_activa"] = df["produccion_activa"].astype(int)
    df["consumo_fuera_horario_nm3"] =  df["produccion_activa"] * df["consumo_gas_intervalo_nm3"]

    useless_cols = ["tipo_del_ultimo_mantenimiento","observaciones_ultimo_mantenimiento","tipo_evento_ultima_operacion","duracion_ultima_operacion","dias_despues_ultima_actualizacion","nombre_maquina","estado_mantenimiento","tipo_proceso","modelo","fabricante","ubicacion_planta","temperatura_delta_C","anio_fabricacion", "dias_despues_ultima_operacion"]
    df = df.drop(columns=useless_cols)
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    embeddings = []
    features_ceg = [
        "temperatura_camara_C",
        "temperatura_escape_C",
        "humedad_producto_pct",
        "dias_despues_ultimo_mantenimiento",
        "presion_gas_bar",
        "presion_aire_combustion_bar"
    ]
    target_ceg = ["CEG"]

    features_ahorro = [
        # "eficiencia_termica_calc",
        "temperatura_escape_C",
        "dias_despues_ultimo_mantenimiento",
        "produccion_activa",
        "flujo_aire_combustion_m3_h"
    ]
    target_ahorro = ["AhorroEnergético"]

    features_ie = [
        "caudal_gas_nm3_h",
        "produccion_kg",
        "temperatura_camara_C",
        "emisiones_estimadas_kgCO2e",
        "flujo_aire_combustion_m3_h",
        "presion_gas_bar"
    ]
    target_ie = ["IE"]
    
    features_ifh = [
        "produccion_activa",
        "consumo_gas_intervalo_nm3",
        "consumo_fuera_horario_nm3",
        "temperatura_camara_C",
        "dias_despues_ultimo_mantenimiento",
        "temperatura_ambiente",
        "presion_gas_bar"
    ]
    target_ifh = ["IFH"]

    inputs = [features_ceg, features_ahorro, features_ie, features_ifh]
    targets = [target_ceg, target_ahorro, target_ie, target_ifh]
    ids_cols = ["id", "timestamp"]
    for feature_cols, target_col in zip(inputs, targets):
        tmp_df = df[feature_cols + ids_cols].copy()
        tmp_df = pd.concat([df[ids_cols], add_temporal_features(tmp_df)], axis=1)
        embeddings.append(tmp_df)
    return embeddings
   
def inference(embeddings):
    targets = ["CEG"]#, "Ahorro", "IE", "FIH"]
    kpis = {}
    cols_ids = ["id", "timestamp"]
    for idx, target in enumerate(targets):
        # embeddings[idx] : dataframe de features
        # on: OneHotEncoder()
        # tmp_df = embeddings[idx][on.feature_names_in_]
        # sc: StandardScaler()
        on = load_encoder(targets[idx])
        sc = load_scaler(targets[idx])
    
        #print(embeddings[idx].info())
        df = embeddings[idx].copy()
        train = df.drop(columns=cols_ids).copy()
        m_train = train.select_dtypes(include=bool)
        m_train = m_train.astype(int)
        tmp = train.select_dtypes(include=[np.int64, np.int32])
        tmp = tmp.astype(np.int16)
        m_train = pd.concat([m_train, tmp], axis=1)
        print(m_train.columns)
        #print("\n=================================\n")
        tmp = train[on.feature_names_in_]
        tmp_on = on.transform(tmp)

        tmp = pd.DataFrame(tmp_on.toarray(), columns=on.get_feature_names_out())
        m_train = pd.concat([m_train, tmp], axis=1)
        tmp = train.select_dtypes(include=[np.float64])
        m_train = pd.concat([m_train, tmp], axis=1)
        m_train = m_train.rename(columns={"humedad_producto_pct":"humedad_producto_%"})
        #print(m_train.columns)
        #m_train = m_train[sc.feature_names_in_]
        sc_m_train = sc.transform(m_train)

        X = sc_m_train.copy()
        
        path = os.path.join("models","{}_model.joblib".format(target.lower()))
        model = load(path)
        y = model.predict(X)
        kpis[target] = y.ravel()[0]
    return kpis

def predict(point: dict):
    master_df = pd.DataFrame(point, index=[0])
    if len(master_df) > 1:
        raise HTTPException(status_code=404, detail="Se envió más de un item")
    embeddings = add_features(master_df)
    for pala in embeddings:
        print(pala.columns)
    print("\n=================================\n")
    outputs = inference(embeddings)
    return outputs

import os 
def load_encoder(kpi: str):
    path = os.path.join("models", "{}_encoder.joblib".format(kpi.lower()))
    on = load(path)
    return on 

def load_scaler(kpi: str):
    path = os.path.join("models", "{}_normalizer.joblib".format(kpi.lower()))
    sc = load(path)
    return sc 