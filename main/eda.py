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

df_path = os.path.join("data","main.csv")
df = pd.read_csv(df_path, parse_dates=["timestamp"])
df.info()

invariant_cols = [
    "nombre_maquina","anio_fabricacion","tipo_proceso","modelo","fabricante","ubicacion_planta","observaciones_de_la_ultima_operacion","observaciones_de_la_ultima_operacion","estado_mantenimiento"
    ]
ids_df = df[invariant_cols]
df = df.drop(columns=invariant_cols)
ids_cols = ["id","timestamp"]
df.info()

# df["mes"] = df['timestamp'].dt.month
# df["semana_del_anio"] = df["timestamp"].dt.isocalendar().week
# bool_df = df.select_dtypes(include=['bool'])

num_df = df.drop(columns=ids_cols).select_dtypes(include=[np.number])
obj_df = df.drop(columns=ids_cols).select_dtypes(include=['object'])
# dt_df = df.drop(columns=ids_cols).select_dtypes(include=['datetime64'])


num_df.info()
obj_df.info()
# num_df.describe()

# =====================================================
# REVISION OUTLIERS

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

print(df.shape)
tmp_df = df[ids_cols + list(num_df.columns)].drop(remove_outliers,axis=0)
print(tmp_df.shape)
gc.collect()

tmp_df = df[ids_cols + list(num_df.columns) + list(obj_df.columns)].loc[tmp_df.index]

tmp_df = tmp_df.reset_index(drop=True)
tmp_df.info()

#==============================================================


import matplotlib.gridspec as gridspec
from matplotlib.dates import DateFormatter
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

import numpy as np
def plot_time_series(tmp_df, num_df):
    df = tmp_df.copy()
    date_form = DateFormatter("%d-%b %H")
    num_df = df[num_df.columns].copy()

    cols = 2
    nums = len(num_df.columns)
    rows = np.ceil(nums / cols).astype(int)
    fig, axes = plt.subplots(
        nrows=rows,
        ncols=cols,
        figsize=(12, 3.5 * rows)
    )

    df['timestamp_mpl'] = mdates.date2num(df['timestamp'])

    axes = axes.flatten()
    for idx, col_df in enumerate(num_df.columns):
        ax = axes[idx]
        df.plot(x="timestamp_mpl", y=col_df, ax=ax, legend=False, alpha=0.5)

        ax.tick_params(axis='x', which='major', labelsize=7)
        ax.xaxis.set_major_formatter(date_form)
        ax.set_title(f'Gráfico de {col_df}', fontsize=8)
        ax.set_ylabel(col_df, fontsize=4)
        ax.set_xlabel('')
        
        ax.grid(visible=True, alpha=0.5)

    plt.tight_layout(pad=3)
    for i in range(len(num_df.columns), len(axes)):
        fig.delaxes(axes[i])
    plt.subplots_adjust(hspace=1.5)
    fig.align_labels()
    plt.show()

plot_time_series(df, num_df)
plot_time_series(tmp_df, num_df)

# ======================================================

remove_corr = []    

TARGET = ["CEG", "AhorroEnergetico"]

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

inv_dict_cols_df = plot_correlation(df, num_df)
inv_dict_cols_tmp_df = plot_correlation(tmp_df, num_df)

df.info()


#===========================================================
# SELECCION INICIAL DE VARIABLES 
# LA CORRELACION DE CEG ES MEJOR CON TODO EL DATASET
# PARA CEG TOMAMOS DF: DF -> CEG
# LA CORRELACION DEL AHORRO ES MEJOR CON EL DATASET FILTRADO, 
# PARA EL AHORRO DE ENERGÍA TOMAMOS TMP_DF -> AHORRO


features_ceg = [
    # produccion_gas_nm3
    # "produccion_kg",
    "temperatura_ambiente",
    "temperatura_camara_C",
    "presion_gas_bar",
    "caudal_gas_nm3_h",
    "eficiencia_termica",
    "energia_util_kWh",
    "dias_despues_del_ultimo_mantenimiento",
    "tipo_del_ultimo_mantenimiento",
    "dias_despues_de_la_ultima_operacion",
    "tipo_de_la_ultima_operacion"
]
target_ceg = "CEG"

features_ahorro = [
    # "energia_util_kWh",
    # "consumo_energetico_kWh",
    # "eficiencia_termica",
    "temperatura_camara_C",
    "presion_gas_bar",
    "caudal_gas_nm3_h",
    "temperatura_ambiente",
    "dias_despues_del_ultimo_mantenimiento",
    "tipo_del_ultimo_mantenimiento",
    "dias_despues_de_la_ultima_operacion",
    "tipo_de_la_ultima_operacion"
]
target_ahorro = "AhorroEnergetico"

ceg_df = df[ids_cols + features_ceg].copy()
ahorro_df = tmp_df[ids_cols + features_ahorro].copy()
gc.collect()

num_ceg_df = ceg_df.drop(columns=ids_cols).select_dtypes(include=[np.number])
num_ahorro_df = ahorro_df.drop(columns=ids_cols).select_dtypes(include=[np.number])



ceg_df.drop(columns=ids_cols).select_dtypes(include="obj")

import seaborn as sns
plt.rcParams.update({
    'axes.labelsize': 4,           
    'xtick.labelsize': 6,        
    'ytick.labelsize': 4         
})
sns.pairplot(ceg_df.drop(columns=ids_cols), hue="tipo_de_la_ultima_operacion", corner=True, height=2, plot_kws={'s': 5})
plt.show()

ceg_df.drop(columns=ids_cols).select_dtypes(include=['object']).columns
ceg_df["tipo_del_ultimo_mantenimiento"].value_counts()
ceg_df["tipo_de_la_ultima_operacion"].value_counts()

# num_df = df.drop(columns=ids_cols).select_dtypes(include=[np.number])
# obj_df = df.drop(columns=ids_cols).select_dtypes(include=['object'])
gc.collect()

df.info()