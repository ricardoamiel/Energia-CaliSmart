**Capa plata (silver layer)**
Los datos ya están **limpios, normalizados y listos para análisis o modelado**.

datasets procesados: (`emisiones.csv`, `maquina.csv`, `history.csv`, `operations.csv`)

---

## 🧾 **Diccionario de Datos — Capa Plata**

### 🧱 **Tabla: `maquina`**

**Descripción:** Contiene información maestra y estática de las máquinas monitoreadas (hornos industriales ALICORP HR-2200).

| Campo                    | Tipo    | Descripción                                                                         | Ejemplo                                      |
| ------------------------ | ------- | ----------------------------------------------------------------------------------- | -------------------------------------------- |
| **id_maquina**           | INT     | Identificador único de la máquina. Llave primaria para relacionar con otras tablas. | 1                                            |
| **nombre_maquina**       | VARCHAR | Nombre descriptivo del equipo o línea.                                              | “Horno Rotativo ALICORP HR-2200”             |
| **anio_fabricacion**     | INT     | Año de fabricación del horno o maquinaria.                                          | 2020                                         |
| **estado_mantenimiento** | VARCHAR | Estado actual del mantenimiento según última revisión.                              | “Óptimo”, “Programado”, “Crítico”            |
| **tipo_proceso**         | VARCHAR | Tipo de proceso industrial que realiza.                                             | “Secado y cocción de productos alimenticios” |
| **modelo**               | VARCHAR | Modelo o versión del equipo.                                                        | “HR-2200”                                    |
| **fabricante**           | VARCHAR | Fabricante o proveedor del horno.                                                   | “ALICORP”                                    |
| **ubicacion_planta**     | VARCHAR | Ubicación física o planta de operación.                                             | “Planta Callao (Simulada)”                   |
| **registro_um**          | DATE    | Fecha de última actualización del registro.                                         | 2025-10-03                                   |

---

### 🌡️ **Tabla: `emisiones`**

**Descripción:** Registra lecturas periódicas (logs IoT) del horno durante su operación. Es la tabla principal de series temporales.

| Campo                      | Tipo     | Descripción                                                         | Ejemplo             |
| -------------------------- | -------- | ------------------------------------------------------------------- | ------------------- |
| **timestamp**              | DATETIME | Fecha y hora de medición. Intervalos típicos: cada 10 o 30 minutos. | 2025-10-03 14:30:00 |
| **id_maquina**             | INT (FK) | Referencia a `maquina.id_maquina`.                                  | 1                   |
| **temperatura_ambiente**   | FLOAT    | Temperatura ambiental externa al horno (°C).                        | 25.4                |
| **temperatura_camara_C**   | FLOAT    | Temperatura interna del horno controlada por PID (°C).              | 180.7               |
| **presion_gas_bar**        | FLOAT    | Presión de suministro de gas natural (bar).                         | 1.2                 |
| **caudal_gas_nm3_h**       | FLOAT    | Flujo volumétrico de gas natural (Nm³/h).                           | 45.6                |
| **produccion_gas_nm3**     | FLOAT    | Volumen total de gas utilizado en el intervalo.                     | 22.8                |
| **produccion_kg**          | FLOAT    | Masa de producto procesado durante el intervalo (kg).               | 120.0               |
| **consumo_energetico_kWh** | FLOAT    | Energía térmica consumida en kWh.                                   | 150.2               |

📌 **Notas técnicas:**

* Esta tabla puede ampliarse posteriormente con campos de emisiones directas (CO₂, NOx, CO) o eficiencia térmica.
* Es adecuada para análisis de consumo energético, emisiones específicas, y modelado predictivo (por ejemplo: predicción de intensidad de emisiones o eficiencia térmica).

---

### 🧰 **Tabla: `history` (Historial de mantenimiento)**

**Descripción:** Registro histórico de mantenimientos preventivos o correctivos realizados a la máquina.

| Campo                  | Tipo     | Descripción                                                  | Ejemplo                                         |
| ---------------------- | -------- | ------------------------------------------------------------ | ----------------------------------------------- |
| **hist_fecha**         | DATE     | Fecha del evento de mantenimiento.                           | 2025-08-24                                      |
| **hist_tipo**          | VARCHAR  | Tipo de mantenimiento realizado.                             | “Mantenimiento preventivo”                      |
| **hist_observaciones** | VARCHAR  | Detalles del procedimiento o hallazgos.                      | “Limpieza de cámara, inspección de quemadores.” |
| **id**                 | INT (FK) | Identificador de la máquina asociada (`maquina.id_maquina`). | 1                                               |
| **registro_um**        | DATE     | Fecha de actualización del registro en el sistema.           | 2025-10-03                                      |

---

### ⚙️ **Tabla: `operations` (Eventos operativos)**

**Descripción:** Registro de eventos o actividades operativas no necesariamente de mantenimiento (p. ej., calibraciones, limpiezas, fallas, cambios de modo).

| Campo                 | Tipo     | Descripción                                                  | Ejemplo                                                |
| --------------------- | -------- | ------------------------------------------------------------ | ------------------------------------------------------ |
| **ops_fecha**         | DATE     | Fecha del evento operativo.                                  | 2025-08-24                                             |
| **ops_tipo**          | VARCHAR  | Tipo de evento o actividad.                                  | “Calibración de sensores”                              |
| **ops_observaciones** | VARCHAR  | Detalles del evento, causa o acciones realizadas.            | “Verificación de presión de gas y ajuste de válvulas.” |
| **id**                | INT (FK) | Identificador de la máquina asociada (`maquina.id_maquina`). | 1                                                      |
| **registro_um**       | DATE     | Fecha de actualización del registro.                         | 2025-10-03                                             |

---

## 🔗 **Relaciones entre tablas (modelo lógico)**

```
maquina (1) ────< emisiones
   │
   ├───< history
   └───< operations
```

* `emisiones.id` = llave primaria.
* `maquina.id`, `history.id`, `operations.id` = llaves foráneas.
* Esquema orientado a *time series + asset management*.

---

## 📘 **Resumen de la Capa Plata**

| Tabla        | Descripción                   | Granularidad   | Frecuencia de actualización | Relación                 |
| ------------ | ----------------------------- | -------------- | --------------------------- | ------------------------ |
| `maquina`    | Información maestra del horno | Por equipo     | Baja                        | Principal                |
| `emisiones`  | Logs operativos y energéticos | Cada 10–30 min | Alta                        | Detalle por tiempo       |
| `history`    | Mantenimientos realizados     | Por evento     | Media                       | Relación 1:N con máquina |
| `operations` | Eventos operativos IoT        | Por evento     | Media                       | Relación 1:N con máquina |

---
