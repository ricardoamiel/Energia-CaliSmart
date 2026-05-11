import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import json
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
import random
from sklearn.model_selection import train_test_split, TimeSeriesSplit, GridSearchCV
from sklearn.model_selection import StratifiedKFold
from lightgbm import LGBMClassifier
import xgboost as xgb
import lightgbm as lgb
from sklearn.metrics import roc_auc_score, f1_score
import scipy.stats as stats
import warnings
from sklearn.metrics import roc_curve, RocCurveDisplay
from sklearn.calibration import calibration_curve
import shap
import os
import gc 

warnings.filterwarnings(action='ignore')

pd.set_option('display.max_columns', None)
np.set_printoptions(suppress=True, precision=3)
pd.set_option("display.float_format", "{:.3f}".format)

device = 'cpu'
try:
    import torch
    device = 'cuda:0' if torch.cuda.is_available() else 'cpu'
except:
    pass
print(f"Running models on device: {device}")


gc.collect()

path = os.path.join("data", "ceg_dataset.csv")
df = pd.read_csv(path, low_memory=True)

df.info()

cols_ids = ["id", "timestamp"]
TARGET = "CEG" 

train = df.drop(columns=cols_ids + [TARGET]).copy()
train.info()

m_train = train.select_dtypes(include=bool)
m_train = m_train.astype(int)

tmp = train.select_dtypes(include=[np.int64])
tmp = tmp.astype(np.int16)

m_train = pd.concat([m_train, tmp], axis=1)


from sklearn.preprocessing import OneHotEncoder
on = OneHotEncoder()

tmp = train.select_dtypes(include="object")
tmp_on = on.fit_transform(tmp)

tmp = pd.DataFrame(tmp_on.toarray(), columns=on.get_feature_names_out())

m_train = pd.concat([m_train, tmp], axis=1)

tmp = train.select_dtypes(include=[np.float64])
m_train = pd.concat([m_train, tmp], axis=1)

from sklearn.preprocessing import StandardScaler
sc = StandardScaler()
sc_m_train = sc.fit_transform(m_train)
# m_train.iloc[0]

params = dict()
params["device"] = "cuda"
params["tree_method"] = "hist"
X = sc_m_train.copy()
y = df[TARGET]

gc.collect()

df_num = pd.DataFrame(sc_m_train, columns = sc.feature_names_in_)
import seaborn as sns

def plot_correlation(df, num_df):
    tmp_df = df[num_df.columns].copy()
    dict_cols = {c:"{}_{}".format(i, c[:3]) for i,c in enumerate(tmp_df.columns)}
    inv_dict_cols = {"{}_{}".format(i, c[:3]):c for i,c in enumerate(tmp_df.columns)}

    tmp_df.columns = [dict_cols[c] for c in tmp_df.columns]
    corr = tmp_df.corr()

    plt.figure(figsize=(10, 8))
    mask = np.triu(np.ones_like(corr, dtype=bool))
    sns.heatmap(corr, mask=mask, annot=True, fmt=".2f", cmap='RdBu_r', center=0, square=True, linewidths=0.5, cbar_kws={"shrink": .8})
    plt.title("Correlation Matrix of Numeric Features")
    plt.tight_layout()
    plt.show()
    gc.collect()
    return inv_dict_cols
df_num = pd.concat([df_num, y], axis=1)
plot_correlation(df_num, df_num)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# model = XGBClassifier(
#     n_estimators=1000,
#     objective='binary:logistic', 
#     random_state=SEED,
#     importance_type='gain',
#     # base_score=0.5,
#     # device=device,
#     device="cpu",
#     eval_metric=['auc'],
#     early_stopping=True
#     # enable_categorical=True
# )


model = xgb.XGBRegressor(
    n_estimators=300, 
    max_depth=None, 
    random_state=42, 
    n_jobs=-1,
    device=device
    )


model.fit(X_train, y_train)

y_pred = model.predict(X_test)
mae = mean_absolute_error(y_test, y_pred)

r2 = r2_score(y_test, y_pred)

print(">> Métricas baseline CEG:")
print(f"   MAE: {mae:.6f}  |  R²: {r2:.4f}")


fi = (
    pd.DataFrame({"feature": sc.feature_names_in_, "importance": model.feature_importances_})
    .sort_values("importance", ascending=False)
)

fi.to_csv("feature_importance_CEG_XGB.csv", index=False)
print(f">> Importancias guardadas en: feature_importance_CEG_XGB.csv")





import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# 1. Cargar el archivo CSV que acabas de guardar
try:
    fi_df = pd.read_csv("feature_importance_CEG_XGB.csv")
except FileNotFoundError:
    print("Error: El archivo 'feature_importance_XGB.csv' no se encontró. Asegúrate de que se guardó correctamente.")
    exit()

N = 10 
top_features = fi_df.head(N)
sns.set_theme(style="whitegrid")
plt.figure(figsize=(10, 6))

ax = sns.barplot(
    x="importance", 
    y="feature", 
    data=top_features,
    palette="viridis"  # Puedes usar otros colores como 'rocket', 'mako', etc.
)

plt.title(f'Top {N} Importancia de Características (XGBoost)', fontsize=14)
plt.xlabel('Importancia Relativa (Feature Importance)', fontsize=12)
plt.ylabel('Característica', fontsize=12)

for index, row in top_features.iterrows():
    ax.text(
        row.importance,
        index,
        f'{row.importance:.2f}',
        color='black', 
        ha="left", 
        va="center"
    )

plt.tight_layout()
plt.show()


from joblib import dump, load
encoder_path = os.path.join("models", "ceg_encoder.joblib")
normalizer_path = os.path.join("models", "ceg_normalizer.joblib")
model_path = os.path.join("models", "ceg_model.joblib")


# plot_importance()
# plot_tree()
# to_graphviz()
dump(on, encoder_path)
dump(sc, normalizer_path)
dump(model, model_path)





#==============================================================================
# TRAINING AHORRO
gc.collect()

path = os.path.join("data", "ahorro_dataset.csv")
df = pd.read_csv(path, low_memory=True)
df.info()
cols_ids = ["id", "timestamp"]
TARGET = "AhorroEnergético" 

train = df.drop(columns=cols_ids + [TARGET]).copy()
train.info()

m_train = train.select_dtypes(include=bool)
m_train = m_train.astype(int)

tmp = train.select_dtypes(include=[np.int64])
tmp = tmp.astype(np.int16)

m_train = pd.concat([m_train, tmp], axis=1)


from sklearn.preprocessing import OneHotEncoder
on = OneHotEncoder()

tmp = train.select_dtypes(include="object")
tmp_on = on.fit_transform(tmp)

tmp = pd.DataFrame(tmp_on.toarray(), columns=on.get_feature_names_out())

m_train = pd.concat([m_train, tmp], axis=1)

tmp = train.select_dtypes(include=[np.float64])
m_train = pd.concat([m_train, tmp], axis=1)

from sklearn.preprocessing import StandardScaler
sc = StandardScaler()
sc_m_train = sc.fit_transform(m_train)
# m_train.iloc[0]
sc.feature_names_in_
params = dict()
params["device"] = "cuda"
params["tree_method"] = "hist"
X = sc_m_train.copy()
y = df[TARGET]

gc.collect()

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# model = XGBClassifier(
#     n_estimators=1000,
#     objective='binary:logistic', 
#     random_state=SEED,
#     importance_type='gain',
#     # base_score=0.5,
#     # device=device,
#     device="cpu",
#     eval_metric=['auc'],
#     early_stopping=True
#     # enable_categorical=True
# )


model = xgb.XGBRegressor(
    n_estimators=300, 
    max_depth=None, 
    random_state=42, 
    n_jobs=-1,
    device=device
    )

model.fit(X_train, y_train)

y_pred = model.predict(X_test)
mae = mean_absolute_error(y_test, y_pred)
r2 = r2_score(y_test, y_pred)

print(">> Métricas baseline AHORRO:")
print(f"   MAE: {mae:.6f}  |  R²: {r2:.4f}")



feature_importances = model.feature_importances_

# 2. Obtener los nombres de las features (asumiendo que X_train tiene nombres de columnas)
# Si X_train es un DataFrame de Pandas:
feature_names = sc.feature_names_in_

# 3. Crear un DataFrame para una mejor visualización (opcional pero recomendado)
import pandas as pd
df_importancia = pd.DataFrame({
    'Feature': feature_names,
    'Importancia (Gain)': feature_importances
})

# 4. Ordenar y mostrar las features más importantes
df_importancia = df_importancia.sort_values(by='Importancia (Gain)', ascending=False)
print("Importancia de Features (Tipo: Gain):")
print(df_importancia)


fi = (
    pd.DataFrame({"feature": sc.feature_names_in_, "importance": model.feature_importances_})
    .sort_values("importance", ascending=False)
)

fi.to_csv("feature_importance_AHORRO_XGB.csv", index=False)
print(f">> Importancias guardadas en: feature_importance_XGB.csv")





import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# 1. Cargar el archivo CSV que acabas de guardar
try:
    fi_df = pd.read_csv("feature_importance_AHORRO_XGB.csv")
except FileNotFoundError:
    print("Error: El archivo 'feature_importance_XGB.csv' no se encontró. Asegúrate de que se guardó correctamente.")
    exit()

N = 10 
top_features = fi_df.head(N)
sns.set_theme(style="whitegrid")
plt.figure(figsize=(10, 6))

ax = sns.barplot(
    x="importance", 
    y="feature", 
    data=top_features,
    palette="viridis"  # Puedes usar otros colores como 'rocket', 'mako', etc.
)

plt.title(f'Top {N} Importancia de Características (XGBoost)', fontsize=14)
plt.xlabel('Importancia Relativa (Feature Importance)', fontsize=12)
plt.ylabel('Característica', fontsize=12)

for index, row in top_features.iterrows():
    ax.text(
        row.importance,
        index,
        f'{row.importance:.2f}',
        color='black', 
        ha="left", 
        va="center"
    )

plt.tight_layout()
plt.show()


from joblib import dump, load
encoder_path = os.path.join("models", "ceg_encoder.joblib")
normalizer_path = os.path.join("models", "ceg_normalizer.joblib")
model_path = os.path.join("models", "ceg_model.joblib")


# plot_importance()
# plot_tree()
# to_graphviz()
dump(on, encoder_path)
dump(sc, normalizer_path)
dump(model, model_path)


# TRAINING IE 


cols_ids = ["id", "timestamp"]
TARGET = "CEG" 

train = df.drop(columns=cols_ids + [TARGET]).copy()
train.info()

m_train = train.select_dtypes(include=bool)
m_train = m_train.astype(int)

tmp = train.select_dtypes(include=[np.int64])
tmp = tmp.astype(np.int16)

m_train = pd.concat([m_train, tmp], axis=1)


from sklearn.preprocessing import OneHotEncoder
on = OneHotEncoder()

tmp = train.select_dtypes(include="object")
tmp_on = on.fit_transform(tmp)

tmp = pd.DataFrame(tmp_on.toarray(), columns=on.get_feature_names_out())

m_train = pd.concat([m_train, tmp], axis=1)

tmp = train.select_dtypes(include=[np.float64])
m_train = pd.concat([m_train, tmp], axis=1)

from sklearn.preprocessing import StandardScaler
sc = StandardScaler()
sc_m_train = sc.fit_transform(m_train)
# m_train.iloc[0]

params = dict()
params["device"] = "cuda"
params["tree_method"] = "hist"
X = sc_m_train.copy()
y = df[TARGET]

gc.collect()

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# model = XGBClassifier(
#     n_estimators=1000,
#     objective='binary:logistic', 
#     random_state=SEED,
#     importance_type='gain',
#     # base_score=0.5,
#     # device=device,
#     device="cpu",
#     eval_metric=['auc'],
#     early_stopping=True
#     # enable_categorical=True
# )


model = xgb.XGBRegressor(
    n_estimators=300, 
    max_depth=None, 
    random_state=42, 
    n_jobs=-1,
    device=device
    )


model.fit(X_train, y_train)

y_pred = model.predict(X_test)
mae = mean_absolute_error(y_test, y_pred)
r2 = r2_score(y_test, y_pred)

print(">> Métricas baseline CEG:")
print(f"   MAE: {mae:.6f}  |  R²: {r2:.4f}")


fi = (
    pd.DataFrame({"feature": sc.feature_names_in_, "importance": model.feature_importances_})
    .sort_values("importance", ascending=False)
)

fi.to_csv("feature_importance_CEG_XGB.csv", index=False)
print(f">> Importancias guardadas en: feature_importance_XGB.csv")





import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# 1. Cargar el archivo CSV que acabas de guardar
try:
    fi_df = pd.read_csv("feature_importance_XGB.csv")
except FileNotFoundError:
    print("Error: El archivo 'feature_importance_XGB.csv' no se encontró. Asegúrate de que se guardó correctamente.")
    exit()

N = 10 
top_features = fi_df.head(N)
sns.set_theme(style="whitegrid")
plt.figure(figsize=(10, 6))

ax = sns.barplot(
    x="importance", 
    y="feature", 
    data=top_features,
    palette="viridis"  # Puedes usar otros colores como 'rocket', 'mako', etc.
)

plt.title(f'Top {N} Importancia de Características (XGBoost)', fontsize=14)
plt.xlabel('Importancia Relativa (Feature Importance)', fontsize=12)
plt.ylabel('Característica', fontsize=12)

for index, row in top_features.iterrows():
    ax.text(
        row.importance,
        index,
        f'{row.importance:.2f}',
        color='black', 
        ha="left", 
        va="center"
    )

plt.tight_layout()
plt.show()


from joblib import dump, load
encoder_path = os.path.join("models", "ceg_encoder.joblib")
normalizer_path = os.path.join("models", "ceg_normalizer.joblib")
model_path = os.path.join("models", "ceg_model.joblib")


# plot_importance()
# plot_tree()
# to_graphviz()
dump(on, encoder_path)
dump(sc, normalizer_path)
dump(model, model_path)


# TRAINING IFH


cols_ids = ["id", "timestamp"]
TARGET = "CEG" 

train = df.drop(columns=cols_ids + [TARGET]).copy()
train.info()

m_train = train.select_dtypes(include=bool)
m_train = m_train.astype(int)

tmp = train.select_dtypes(include=[np.int64])
tmp = tmp.astype(np.int16)

m_train = pd.concat([m_train, tmp], axis=1)


from sklearn.preprocessing import OneHotEncoder
on = OneHotEncoder()

tmp = train.select_dtypes(include="object")
tmp_on = on.fit_transform(tmp)

tmp = pd.DataFrame(tmp_on.toarray(), columns=on.get_feature_names_out())

m_train = pd.concat([m_train, tmp], axis=1)

tmp = train.select_dtypes(include=[np.float64])
m_train = pd.concat([m_train, tmp], axis=1)

from sklearn.preprocessing import StandardScaler
sc = StandardScaler()
sc_m_train = sc.fit_transform(m_train)
# m_train.iloc[0]

params = dict()
params["device"] = "cuda"
params["tree_method"] = "hist"
X = sc_m_train.copy()
y = df[TARGET]

gc.collect()

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# model = XGBClassifier(
#     n_estimators=1000,
#     objective='binary:logistic', 
#     random_state=SEED,
#     importance_type='gain',
#     # base_score=0.5,
#     # device=device,
#     device="cpu",
#     eval_metric=['auc'],
#     early_stopping=True
#     # enable_categorical=True
# )


model = xgb.XGBRegressor(
    n_estimators=300, 
    max_depth=None, 
    random_state=42, 
    n_jobs=-1,
    device=device
    )


model.fit(X_train, y_train)

y_pred = model.predict(X_test)
mae = mean_absolute_error(y_test, y_pred)
r2 = r2_score(y_test, y_pred)

print(">> Métricas baseline CEG:")
print(f"   MAE: {mae:.6f}  |  R²: {r2:.4f}")


fi = (
    pd.DataFrame({"feature": sc.feature_names_in_, "importance": model.feature_importances_})
    .sort_values("importance", ascending=False)
)

fi.to_csv("feature_importance_CEG_XGB.csv", index=False)
print(f">> Importancias guardadas en: feature_importance_XGB.csv")





import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# 1. Cargar el archivo CSV que acabas de guardar
try:
    fi_df = pd.read_csv("feature_importance_XGB.csv")
except FileNotFoundError:
    print("Error: El archivo 'feature_importance_XGB.csv' no se encontró. Asegúrate de que se guardó correctamente.")
    exit()

N = 10 
top_features = fi_df.head(N)
sns.set_theme(style="whitegrid")
plt.figure(figsize=(10, 6))

ax = sns.barplot(
    x="importance", 
    y="feature", 
    data=top_features,
    palette="viridis"  # Puedes usar otros colores como 'rocket', 'mako', etc.
)

plt.title(f'Top {N} Importancia de Características (XGBoost)', fontsize=14)
plt.xlabel('Importancia Relativa (Feature Importance)', fontsize=12)
plt.ylabel('Característica', fontsize=12)

for index, row in top_features.iterrows():
    ax.text(
        row.importance,
        index,
        f'{row.importance:.2f}',
        color='black', 
        ha="left", 
        va="center"
    )

plt.tight_layout()
plt.show()


from joblib import dump, load
encoder_path = os.path.join("models", "ceg_encoder.joblib")
normalizer_path = os.path.join("models", "ceg_normalizer.joblib")
model_path = os.path.join("models", "ceg_model.joblib")


# plot_importance()
# plot_tree()
# to_graphviz()
dump(on, encoder_path)
dump(sc, normalizer_path)
dump(model, model_path)
