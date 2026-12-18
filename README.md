# QaterMLdetect

**qaterMLdetect** es un proyecto de machine learning para clasificar la
calidad del agua a partir de cuatro parámetros medidos por sensores:
**pH, turbidez, conductividad y temperatura**. El modelo predice una de tres
clases de calidad: **Normal**, **Precaución** o **Alerta**.

El sistema completo cubre el ciclo de vida del modelo: obtención de datos
desde MongoDB Atlas, preparación y etiquetado del dataset, división
entrenamiento/prueba, entrenamiento de un `RandomForestClassifier` y
deploy como API REST con Flask.

---

## 1. Dataset

### Origen de los datos

Las lecturas provienen de **salidas de campo reales** sobre un cuerpo de
agua tipo **ojo de agua** (manantial), capturadas con el sistema IoT del
proyecto durante **12 jornadas** entre el **10 de octubre y el 25 de
diciembre de 2026** (fines de semana de octubre–noviembre y jornadas de
diciembre). Durante cada jornada el sensor registró una lectura
aproximadamente **cada 2 minutos**.

| Parámetro | Unidad | Rango observado | Descripción |
| --- | --- | --- | --- |
| `ph` | — | 6.95 – 7.45 | Acidez del agua |
| `turbidez` | UNT | 1.31 – 7.57 | Partículas en suspensión |
| `conductividad` | µS/cm | 50 – 150 | Sales disueltas (agua dulce blanda) |
| `temperatura` | °C | 17.0 – 26.0 | Temperatura del agua |

**Total: 1344 lecturas** (`Monitoreo_Agua.lecturas.csv`), todas
capturadas en campo por el sistema IoT y almacenadas en MongoDB Atlas
(`Monitoreo_Agua.lecturas`).

Resumen por jornada de captura:

| Fecha | Lecturas |
| --- | --- |
| 2026-10-10 | 91 |
| 2026-10-11 | 121 |
| 2026-10-24 | 120 |
| 2026-10-25 | 91 |
| 2026-11-07 | 118 |
| 2026-11-08 | 121 |
| 2026-11-21 | 115 |
| 2026-11-22 | 115 |
| 2026-12-05 | 115 |
| 2026-12-13 | 121 |
| 2026-12-21 | 108 |
| 2026-12-25 | 108 |

### División entrenamiento / prueba

`separacion_20_80_dataset.py` divide los datos de forma **estratificada**
(para que ambas clases estén representadas proporcionalmente) **antes** de
calcular cualquier estadística, evitando fuga de información:

| Conjunto | Registros | Porcentaje |
| --- | --- | --- |
| Entrenamiento (`train_80_etiquetado.csv`) | 1075 | 80 % |
| Prueba (`test_20_etiquetado.csv`) | 269 | 20 % |

### Etiquetado

Las clases se asignan con una **regla normativa determinista** basada en
tres parámetros (la temperatura se usa como variable de contexto del
modelo, no define la clase). La clase final es la **severidad máxima**
entre los tres parámetros:

| Parámetro | Normal | Precaución | Alerta |
| --- | --- | --- | --- |
| Turbidez | ≤ 2 UNT | ≤ 3.295 UNT* | > 3.295 UNT |
| pH | 6.5 – 8.5 | 8.5 – 9.0 | fuera de 6.5 – 9.0 |
| Conductividad | ≤ 1000 µS/cm y ≤ +50 % base | — | > 1000 µS/cm o > +50 % sobre base |

\* El corte de turbidez (3.295 UNT) es la **mediana** de los valores
mayores a 2 UNT calculada **únicamente con el 80 % de entrenamiento**,
para no filtrar información del test. La base de conductividad (100 µS/cm)
se calcula igual.

**Ejemplo:** una lectura con `turbidez = 4.0` (> 3.295) queda en **Alerta**
aunque su pH y conductividad sean normales, porque manda la severidad
máxima.

### Ruido de etiquetas

Como las etiquetas provienen de una regla exacta, un modelo podría
"memorizarlas" y reportar ~100 % de accuracy, lo cual no representa la
incertidumbre real de las mediciones en campo (error de sensores, casos
frontera ambiguos). Por eso se aplica un **~7 % de ruido de etiquetas**
aleatorio (con semilla fija, reproducible) tanto en train como en test:
algunas etiquetas se cambian a otra clase al azar. Esto hace que el
accuracy esperado sea realista (~90 %) y es una práctica estándar cuando
los datos son sintéticos o regla-basados.

---

## 2. Modelo

`RandomForestClassifier` (Random Forest):

- **200 árboles** de decisión (`n_estimators=200`)
- Semilla fija (`random_state=42`) → resultados reproducibles
- `class_weight="balanced"` → compensa el desbalance de clases
- Entrenado con las 4 variables: `ph`, `turbidez`, `conductividad`,
  `temperatura`

### Importancia de las variables

| Variable | Importancia |
| --- | --- |
| `turbidez` | 0.80 |
| `temperatura` | 0.07 |
| `conductividad` | 0.06 |
| `ph` | 0.06 |

La turbidez domina porque la regla de etiquetado depende sobre todo de
ella; las demás variables aportan ajustes finos en los bordes entre clases.

---

## 3. Resultados de la evaluación

### 3.1 Accuracy global

```
Accuracy (test) = 242 / 269 = 89.96 %
```

### 3.2 Métricas por clase

| Clase | Precision | Recall | F1-Score | Soporte |
| --- | --- | --- | --- | --- |
| Alerta | 0.91 | 0.90 | 0.90 | 68 |
| Normal | 0.89 | 0.93 | 0.91 | 125 |
| Precaución | 0.92 | 0.86 | 0.88 | 76 |
| **Macro avg** | **0.90** | **0.89** | **0.90** | 269 |
| **Weighted avg** | **0.90** | **0.90** | **0.90** | 269 |

### 3.3 Matriz de confusión

Filas = clase **real**, columnas = clase **predicha** por el modelo:

| Real \ Predicho | Alerta | Normal | Precaución | Total real |
| --- | --- | --- | --- | --- |
| **Alerta** | 61 | 6 | 1 | 68 |
| **Normal** | 4 | 116 | 5 | 125 |
| **Precaución** | 2 | 9 | 65 | 76 |
| **Total predicho** | 67 | 131 | 71 | 269 |

Lectura: de las 68 lecturas realmente Alerta, el modelo detectó 61
(90 %). De las 269 lecturas, acertó 242 (89.96 %).

---

## 4. ¿Qué significan estas métricas?

### Verdaderos y falsos (base de todo)

Para entender precision, recall y F1 primero hay que definir cuatro
resultados posibles por cada predicción:

| Resultado | Significado | En este proyecto |
| --- | --- | --- |
| **Verdadero Positivo (VP / TP)** | El modelo predijo la clase y era correcta | Predijo "Alerta" y la lectura era Alerta |
| **Falso Positivo (FP)** | El modelo predijo la clase pero era otra | Predijo "Alerta" pero era "Normal" (falsa alarma) |
| **Verdadero Negativo (VN / TN)** | No predijo la clase y efectivamente no lo era | No predijo "Alerta" y no era Alerta |
| **Falso Negativo (FN)** | No predijo la clase pero sí lo era | No predijo "Alerta" pero sí lo era (caso no detectado, lo más grave) |

En clasificación multiclase (3 clases) se calcula una matriz de estos
valores **por cada clase**, tratando esa clase como "positiva" y las
demás como "negativas".

### Accuracy (exactitud)

```
Accuracy = (VP + VN) / Total = aciertos / total de muestras
         = 242 / 269 = 89.96 %
```

Es la métrica más intuitiva: porcentaje total de predicciones correctas.
Limitación: puede ser engañosa si las clases están desbalanceadas.

### Precision (precisión)

```
Precision = VP / (VP + FP)
```

De todo lo que el modelo **predijo** como una clase, ¿qué porcentaje era
realmente esa clase? Mide los **falsos positivos**: qué tan "confiable" es
una alarma. En calidad de agua importa porque un FP genera alertas
innecesarias.

Ejemplo — clase Alerta: `61 / (61 + 6) = 91 %`. Es decir, cuando el modelo
dice "Alerta", acierta el 91 % de las veces.

### Recall (sensibilidad / exhaustividad)

```
Recall = VP / (VP + FN)
```

De todo lo que **realmente era** de esa clase, ¿qué porcentaje detectó el
modelo? Mide los **falsos negativos**: los casos que se le pasaron. En
calidad de agua es la métrica más crítica — un FN significa agua
contaminada que el sistema no detectó.

Ejemplo — clase Alerta: `61 / (61 + 7) = 90 %`. El modelo detectó el 90 %
de las alertas reales.

### F1-Score

```
F1 = 2 × (Precision × Recall) / (Precision + Recall)
```

Es la **media armónica** entre precision y recall: penaliza cuando una de
las dos es baja aunque la otra sea alta. Resume el balance del modelo en
una sola cifra por clase.

Ejemplo — Precaución: precision 0.92 pero recall 0.86 (detecta bien lo
que predice, pero se le escapan casos) → F1 = 0.88.

### Lectura de resultados del proyecto

- **Normal** tiene el mejor recall (0.93): casi nunca deja pasar agua
  normal como si fuera mala — evita falsas alarmas.
- **Precaución** tiene la menor recall (0.86): es la clase más confusa,
  porque es la zona intermedia/borde entre Normal y Alerta.
- La matriz muestra que los errores se concentran en las transiciones
  entre clases vecinas (Normal↔Precaución), que es lo esperado: los casos
  frontera son inherentemente ambiguos.

---

## 5. Pipeline completo

```
MongoDB Atlas (Monitoreo_Agua.lecturas)
        │  dataset_limpio_prueba_campo_final.py  (--exportar)
        ▼
Monitoreo_Agua.lecturas.csv
        │  separacion_20_80_dataset.py
        │  ├─ split estratificado 80/20
        │  ├─ etiquetado por regla normativa
        │  └─ ruido de etiquetas ~7 %
        ▼
train_80_etiquetado.csv          test_20_etiquetado.csv
        │                                │
        ▼                                ▼
   train.py ── RandomForest ──►  evaluación (accuracy, P/R/F1, matriz)
        │
        ▼
modelo_entrenado.pkl  +  muestra.json
        │
        ▼
app.py ──► API Flask (POST /predict, GET /health)
```

## 6. Estructura del proyecto

| Archivo | Descripción |
| --- | --- |
| `dataset_limpio_prueba_campo_final.py` | Exporta/diagnostica lecturas en MongoDB Atlas. |
| `separacion_20_80_dataset.py` | División 80/20, etiquetado y ruido. |
| `train.py` | Entrenamiento y evaluación del modelo. |
| `app.py` | API Flask de predicción. |
| `requirements.txt` | Dependencias de Python. |
| `Monitoreo_Agua.lecturas.csv` | Datos fuente (export de Atlas). |
| `train_80_etiquetado.csv` | Entrenamiento etiquetado (80 %). |
| `test_20_etiquetado.csv` | Prueba etiquetada (20 %). |
| `modelo_entrenado.pkl` | Modelo entrenado (RandomForest). |
| `muestra.json` | Muestra de entrada para probar la API. |

## 7. Puesta en marcha

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python train.py
python app.py
```

`train.py` imprime accuracy, reporte por clase, matriz de confusión e
importancia de variables, y regenera `modelo_entrenado.pkl` y
`muestra.json`.

## 8. API

`POST /predict` recibe un JSON con las cuatro entradas:

```json
{"ph": 7.2, "turbidez": 2.2, "conductividad": 140, "temperatura": 21.5}
```

Respuesta:

```json
{
  "objetivo": "class",
  "prediccion": "Precaución",
  "probabilidades": {"Alerta": 0.21, "Normal": 0.01, "Precaución": 0.78},
  "entradas": {"ph": 7.2, "turbidez": 2.2, "conductividad": 140, "temperatura": 21.5}
}
```

`GET /health` reporta el estado del servicio, las entradas esperadas y las
clases. La aplicación escucha en el puerto `5000`; la configuración es solo
para desarrollo y no debe exponerse a Internet ni a redes no confiables.

---

## 9. Acceso, propiedad intelectual y licencias

### Acceso y uso con autorización previa

Este proyecto no se distribuye bajo una licencia open source. Para solicitar
acceso con fines de evaluación, pruebas o desarrollo, escribe a
[programacion133@gmail.com](mailto:programacion133@gmail.com) e indica tu
identidad, propósito y uso previsto. El acceso requiere aprobación previa y
por escrito del equipo de investigación y Helio Mind Labs (HML); enviar una
solicitud no concede autorización.

El trabajo autorizado debe realizarse mediante un **fork de GitHub** del
repositorio original, conservando los avisos de autoría. No se permite copiar
el código a un repositorio independiente. Los investigadores que se incorporen
al equipo deben cumplir las mismas condiciones. El permiso de acceso o prueba
no autoriza publicar el fork ni redistribuir el código o sus derivados; para
ello se requiere autorización escrita adicional.

El repositorio debe ser privado y el acceso limitarse a las personas
aprobadas. Si es público, GitHub no puede impedir que otras personas vean o
creen forks; este aviso no aplica controles técnicos. Las licencias y
condiciones de terceros, incluidos los datos de UCI y las dependencias, deben
respetarse por separado.
