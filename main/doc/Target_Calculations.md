# TARGET CALCULATIONS


| KPI                                 | Fórmula                                                                   | Qué mide                                                             |
| ----------------------------------- | ------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| **CEG (Consumo Específico de Gas)** | `produccion_gas_nm3 / produccion_kg`                                      | Eficiencia térmica del uso de gas (Nm³/kg).                          |
| **Ahorro Energético (%)**           | `(energia_util_kWh/E_total)*100`                                        | Cambio porcentual de eficiencia energética frente a un periodo base. |
| **IE (Intensidad de Emisiones)**    | `emisiones_kgCO2e / produccion_kg` o `intensidad_emisiones_kgCO2e_kgProd` | Huella de carbono unitaria (kgCO₂e/kg producto).                     |
| **Emisiones Totales (kgCO₂e)**      | `intensidad_emisiones_kgCO2e_kgProd * produccion_kg`                      | Carga total de gases de efecto invernadero emitida.                  |

## VARIABLES 

|# | Column                                  | Non-Null | Count | Dtype|
|--| ----------------------------------------| -------| ------- | -----|
|0 | timestamp                               | 1008 | non-null  | datetime64[ns]|
|1 | id                                      | 1008 | non-null  | int64|
|2 | temperatura_ambiente                    | 1008 | non-null  | float64|
|3 | temperatura_camara_C                    | 1008 | non-null  | float64|
|4 | presion_gas_bar                         | 1008 | non-null  | float64|
|5 | caudal_gas_nm3_h                        | 1008 | non-null  | float64|
|6 | produccion_gas_nm3                      | 1008 | non-null  | float64|
|7 | produccion_kg                           | 1008 | non-null  | float64|
|8 | consumo_energetico_kWh                  | 1008 | non-null  | float64|
|9 | eficiencia_termica                      | 1008 | non-null  | float64|
|10| energia_util_kWh                        | 1008 | non-null  | float64|
|11| dias_despues_del_ultimo_mantenimiento   | 1008 | non-null  | int64|
|12| tipo_del_ultimo_mantenimiento           | 1008 | non-null  | object|
|13| observaciones_del_ultimo_mantenimiento  | 1008 | non-null  | object|
|14| dias_despues_de_la_ultima_operacion     | 1008 | non-null  | int64|
|15| tipo_de_la_ultima_operacion             | 1008 | non-null  | object|
|16| dias_despues_de_la_ultima_actualizacion | 1008 | non-null  | int64|
|17| CEG                                     | 1008 | non-null  | float64|
|18| AhorroEnergetico                        | 1008 | non-null  | float64|

## 1. PREDICCION DE ``Consumo Específico de Gas``(CEG)
```json
features_ceg = [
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
```

### VARIABLES DESCARTADAS:

- produccion_gas_nm3 
- produccion_kg
- consumo_energetico_kWh
- observaciones_del_ultimo_mantenimiento
- dias_despues_de_la_ultima_actualizacion


### VARIABLES CONSIDERADAS:

- temperatura_ambiente
- temperatura_camara_C
- presion_gas_bar
- caudal_gas_nm3_h
- eficiencia_termica
- energia_util_kWh
- dias_despues_del_ultimo_mantenimiento
- tipo_del_ultimo_mantenimiento
- dias_despues_de_la_ultima_operacion
- tipo_de_la_ultima_operacion


| Variable                                  | Relevancia   | Justificación física / ingeniería                                                                                             |
| ----------------------------------------- | ------------ | ----------------------------------------------------------------------------------------------------------------------------- |
| **temperatura_ambiente**                  | 🟡 Media     | Afecta pérdidas térmicas por convección; en climas fríos el horno necesita más energía para alcanzar la temperatura objetivo. |
| **temperatura_camara_C**                  | 🟢 Alta      | Indicador directo de la demanda térmica; control PID del horno. Si se mantiene estable, el consumo se optimiza.               |
| **presion_gas_bar**                       | 🟢 Alta      | Controla la cantidad de combustible suministrado. Variaciones indican ineficiencias o ajustes de los quemadores.              |
| **caudal_gas_nm3_h**                      | 🟢 Alta      | Flujo de combustible: variable directamente proporcional al CEG. Es parte de la propia fórmula (gas consumido).               |
| **eficiencia_termica**                    | 🟢 Alta      | Indicador compuesto del rendimiento energético global; su caída aumenta CEG.                                                  |
| **energia_util_kWh**                      | 🟡 Media     | Complementaria a la eficiencia; sirve para detectar desviaciones de energía útil generada por unidad de gas.                  |
| **dias_despues_del_ultimo_mantenimiento** | 🟡 Media     | Mantenimiento deficiente aumenta pérdidas (ensuciamiento, calibración inexacta de quemadores).                                |
| **tipo_del_ultimo_mantenimiento**         | 🟡 Media     | Si el último fue “calibración de quemadores” o “limpieza”, puede influir directamente en consumo.                             |
| **dias_despues_de_la_ultima_operacion**   | ⚪ Baja       | Solo relevante si la operación fue una calibración energética reciente.                                                       |
| **tipo_de_la_ultima_operacion**           | ⚪ Baja/Media | Si existen operaciones de “ajuste de válvulas” o “verificación de flujo”, pueden mejorar temporalmente la eficiencia.         |


## 2. PREDICCION DEL `AHORRO DE ENERGÍA`
```json
features_ahorro = [
    "eficiencia_termica",
    "energia_util_kWh",
    "consumo_energetico_kWh",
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

```

### VARIABLES DESCARTADAS:

- observaciones_del_ultimo_mantenimiento
- produccion_gas_nm3
- produccion_kg
- CEG
- AhorroEnergetico
- dias_despues_de_la_ultima_actualizacion


### VARIABLES CONSIDERADAS:

- eficiencia_termica
- energia_util_kWh
- consumo_energetico_kWh
- temperatura_camara_C
- presion_gas_bar
- caudal_gas_nm3_h
- temperatura_ambiente
- dias_despues_del_ultimo_mantenimiento
- tipo_del_ultimo_mantenimiento
- dias_despues_de_la_ultima_operacion
- tipo_de_la_ultima_operacion

| Variable                                  | Relevancia   | Justificación física / ingeniería                                                                                             |
| ----------------------------------------- | ------------ | ----------------------------------------------------------------------------------------------------------------------------- |
| **temperatura_ambiente**                  | 🟡 Media     | Afecta pérdidas térmicas por convección; en climas fríos el horno necesita más energía para alcanzar la temperatura objetivo. |
| **temperatura_camara_C**                  | 🟢 Alta      | Indicador directo de la demanda térmica; control PID del horno. Si se mantiene estable, el consumo se optimiza.               |
| **presion_gas_bar**                       | 🟢 Alta      | Controla la cantidad de combustible suministrado. Variaciones indican ineficiencias o ajustes de los quemadores.              |
| **caudal_gas_nm3_h**                      | 🟢 Alta      | Flujo de combustible: variable directamente proporcional al CEG. Es parte de la propia fórmula (gas consumido).               |
| **produccion_kg**                         | 🟢 Alta      | El denominador de CEG. Bajos volúmenes procesados aumentan el CEG (energía base distribuida sobre menor carga).               |
| **eficiencia_termica**                    | 🟢 Alta      | Indicador compuesto del rendimiento energético global; su caída aumenta CEG.                                                  |
| **energia_util_kWh**                      | 🟡 Media     | Complementaria a la eficiencia; sirve para detectar desviaciones de energía útil generada por unidad de gas.                  |
| **dias_despues_del_ultimo_mantenimiento** | 🟡 Media     | Mantenimiento deficiente aumenta pérdidas (ensuciamiento, calibración inexacta de quemadores).                                |
| **tipo_del_ultimo_mantenimiento**         | 🟡 Media     | Si el último fue “calibración de quemadores” o “limpieza”, puede influir directamente en consumo.                             |
| **dias_despues_de_la_ultima_operacion**   | ⚪ Baja       | Solo relevante si la operación fue una calibración energética reciente.                                                       |
| **tipo_de_la_ultima_operacion**           | ⚪ Baja/Media | Si existen operaciones de “ajuste de válvulas” o “verificación de flujo”, pueden mejorar temporalmente la eficiencia.         |

## 3. PREDICCION DE ``Intensidad de Emisiones``(IE)
```json
features_ceg = [
    "temperatura_ambiente",
    "temperatura_camara_C",
    "presion_gas_bar",
    "caudal_gas_nm3_h",
    "produccion_kg",
    "eficiencia_termica",
    "energia_util_kWh",
    "dias_despues_del_ultimo_mantenimiento",
    "tipo_del_ultimo_mantenimiento",
    "dias_despues_de_la_ultima_operacion",
    "tipo_de_la_ultima_operacion"
]
target_ceg = "CEG"
```

### VARIABLES DESCARTADAS:

- timestamp
- id
- produccion_gas_nm3 # SE LA SALTA
- consumo_energetico_kWh
- observaciones_del_ultimo_mantenimiento
- dias_despues_de_la_ultima_actualizacion
- CEG
- AhorroEnergetico


### VARIABLES CONSIDERADAS:

- temperatura_ambiente
- temperatura_camara_C
- presion_gas_bar
- caudal_gas_nm3_h
- produccion_kg
- eficiencia_termica
- energia_util_kWh
- dias_despues_del_ultimo_mantenimiento
- tipo_del_ultimo_mantenimiento
- dias_despues_de_la_ultima_operacion
- tipo_de_la_ultima_operacion


## 4. PREDICCION DE ``Emisiones Totales`` (kgCO₂e)
```json
features_ceg = [
    "temperatura_ambiente",
    "temperatura_camara_C",
    "presion_gas_bar",
    "caudal_gas_nm3_h",
    "produccion_kg",
    "eficiencia_termica",
    "energia_util_kWh",
    "dias_despues_del_ultimo_mantenimiento",
    "tipo_del_ultimo_mantenimiento",
    "dias_despues_de_la_ultima_operacion",
    "tipo_de_la_ultima_operacion"
]
target_ceg = "CEG"
```

### VARIABLES DESCARTADAS:

- timestamp
- id
- produccion_gas_nm3 # SE LA SALTA
- consumo_energetico_kWh
- observaciones_del_ultimo_mantenimiento
- dias_despues_de_la_ultima_actualizacion
- CEG
- AhorroEnergetico


### VARIABLES CONSIDERADAS:

- temperatura_ambiente
- temperatura_camara_C
- presion_gas_bar
- caudal_gas_nm3_h
- produccion_kg
- eficiencia_termica
- energia_util_kWh
- dias_despues_del_ultimo_mantenimiento
- tipo_del_ultimo_mantenimiento
- dias_despues_de_la_ultima_operacion
- tipo_de_la_ultima_operacion





