# train_xgb_getdummies.py
import os
import json
import torch
import joblib
import pandas as pd
import numpy as np
from xgboost import XGBRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
import matplotlib.pyplot as plt

# ============= Helpers =============
def plot_gain_importance(df, out_prefix, topk=15):
    """Guarda gráfico horizontal de importancia por gain."""
    os.makedirs("imgs", exist_ok=True)
    top = df.sort_values("gain_importance", ascending=False).head(topk)
    plt.figure(figsize=(9, 6))
    plt.barh(top["feature"], top["gain_importance"])
    plt.gca().invert_yaxis()
    plt.title(f"Top {topk} Feature Importance (gain) — {out_prefix.upper()}")
    plt.xlabel("Gain Importance")
    plt.tight_layout()
    plt.savefig(f"imgs/feature_importance_{out_prefix}_xgb_gain.png", dpi=300)
    plt.close()


# ===============================
# Entrenamiento con get_dummies
# ===============================
def train_xgb_getdummies(dataset_csv, target, out_prefix):
    df = pd.read_csv(dataset_csv, parse_dates=["timestamp"])
    os.makedirs("data", exist_ok=True)
    os.makedirs("imgs", exist_ok=True)

    print(f"\nEntrenando modelo para {target.upper()}...")

    # === Definir columnas según dataset ===
    if target == "CEG":
        cat_cols = [
            "tipo_del_ultimo_mantenimiento",
            "tipo_de_la_ultima_operacion",
            "month_position",
            "es_fin_de_semana",
            "es_inicio_de_semana",
            "dia_semana"
        ]
        num_cols = [
            "temperatura_ambiente","temperatura_camara_C","presion_gas_bar","caudal_gas_nm3_h",
            "eficiencia_termica","energia_util_kWh",
            "dias_despues_del_ultimo_mantenimiento","dias_despues_de_la_ultima_operacion",
            "days_to_month_end","hora"
        ]
    else:
        cat_cols = [
            "tipo_del_ultimo_mantenimiento",
            "tipo_de_la_ultima_operacion",
            "month_position",
            "es_fin_de_semana",
            "es_inicio_de_semana",
            "dia_semana"
        ]
        num_cols = [
            "temperatura_camara_C","presion_gas_bar","caudal_gas_nm3_h","temperatura_ambiente",
            "dias_despues_del_ultimo_mantenimiento","dias_despues_de_la_ultima_operacion",
            "days_to_month_end","hora"
        ]

    # === Preparar datos ===
    all_cols = num_cols + cat_cols + [target]
    df = df[all_cols].dropna()

    # One-hot encoding rápido
    df = pd.get_dummies(df, columns=cat_cols, drop_first=True)

    X = df.drop(columns=[target])
    y = df[target]

    # Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # === Modelo XGBoost ===
    model = XGBRegressor(
        n_estimators=1000,
        learning_rate=0.03,
        max_depth=6,
        subsample=0.9,
        colsample_bytree=0.9,
        reg_lambda=1.0,
        random_state=42,
        n_jobs=-1,
        tree_method="hist",
        early_stopping_rounds=30,
        eval_metric="mae"
    )

    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False
    )

    # === Evaluación ===
    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    r2  = r2_score(y_test, y_pred)

    print(f"{target.upper()} → MAE={mae:.4f} | R²={r2:.4f} | n={len(df)}")

    # === Importancia (solo gain) ===
    booster = model.get_booster()
    gain_imp = booster.get_score(importance_type="gain")
    imp_df = pd.DataFrame(
        list(gain_imp.items()),
        columns=["feature", "gain_importance"]
    ).sort_values("gain_importance", ascending=False)
    imp_df.to_csv(f"models/feature_importance_{out_prefix}_xgb_gain.csv", index=False)

    # === Plot ===
    plot_gain_importance(imp_df, out_prefix)

    # === Guardar modelo ===
    bundle = {
        "model": model,
        "features": X.columns.tolist(),
        "target": target,
        "metrics": {"MAE": float(mae), "R2": float(r2)},
    }

    torch.save(bundle, f"models/model_{out_prefix}_xgb.pt")
    joblib.dump(bundle, f"models/model_{out_prefix}_xgb.joblib")

    with open(f"models/metrics_{out_prefix}_xgb.json", "w") as f:
        json.dump(bundle["metrics"], f, indent=2)

    print(f"Modelo guardado: models/model_{out_prefix}_xgb.pt/joblib")
    print(f"Importancias guardadas: models/feature_importance_{out_prefix}_xgb_gain.csv")
    print(f"Plot: imgs/feature_importance_{out_prefix}_xgb_gain.png")

    return bundle, imp_df


# ===============================
# MAIN
# ===============================
if __name__ == "__main__":
    cfg_csv = "data/cfg_dataset.csv"
    ahorro_csv = "data/ahorro_dataset.csv"

    ceg_bundle, ceg_imp = train_xgb_getdummies(cfg_csv, target="CEG", out_prefix="ceg")
    ahorro_bundle, ahorro_imp = train_xgb_getdummies(ahorro_csv, target="AhorroEnergetico", out_prefix="ahorro")
