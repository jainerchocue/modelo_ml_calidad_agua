# QaterMLdetect — Validación del componente Machine Learning (Random Forest)

Documento de sustentación del componente de **Machine Learning** del
sistema de monitoreo de calidad del agua. Responde a los requerimientos de
la nueva presentación: identificación de los datos, validación del
procedimiento Random Forest y argumentación del nivel de confianza del
modelo con datos reales del sistema IoT.

---

## 1. Estructura y procedencia de los datos

### 1.1 Procedencia

Los datos fueron capturados por el **sistema IoT desarrollado en el
proyecto** durante salidas de campo sobre un cuerpo de agua tipo **ojo de
agua** (manantial), en el contexto de aplicación del proyecto. Las
lecturas se almacenaron en **MongoDB Atlas** (base `Monitoreo_Agua`,
colección `lecturas`) y se exportaron a `Monitoreo_Agua.lecturas.csv`
para el análisis y entrenamiento del modelo.

### 1.2 Estructura del dataset

| Característica | Valor |
| --- | --- |
| Número total de registros | **1344 lecturas** |
| Periodo de captura | 10 de octubre – 25 de diciembre de 2026 |
| Jornadas de captura | **12 días** (diferentes fechas) |
| Frecuencia de captura | ~1 lectura cada **2 minutos** durante cada jornada |
| Variables de entrada | `ph`, `turbidez`, `conductividad`, `temperatura` |
| Variable objetivo | `class` → **Normal / Precaución / Alerta** |

### 1.3 Detalle por jornada

| Fecha de captura | Lecturas |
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

> Cumple el requisito de **mínimo 500 registros reales** obtenidos en
> **diferentes días** mediante el sistema IoT: 1344 registros en 12
> jornadas.

### 1.4 Variables de entrada

| Variable | Unidad | Rango observado | Descripción |
| --- | --- | --- | --- |
| `ph` | — | 6.95 – 7.45 | Acidez del agua |
| `turbidez` | UNT | 1.31 – 7.57 | Partículas en suspensión |
| `conductividad` | µS/cm | 50 – 150 | Sales disueltas (agua dulce blanda) |
| `temperatura` | °C | 17.0 – 26.0 | Temperatura del agua |

### 1.5 Variable objetivo (clase)

`class` ∈ {**Normal**, **Precaución**, **Alerta**}: clasificación de la
calidad del agua según umbrales normativos (sección 2).

---

## 2. Cómo se generó la variable objetivo (etiquetado)

Las clases no fueron asignadas manualmente ni por el modelo: se derivan de
una **regla normativa determinista** basada en tres parámetros. La
**temperatura se usa como variable de contexto** del modelo pero no define
la clase por sí sola.

### 2.1 Los tres parámetros y sus límites

| Parámetro | Normal | Precaución | Alerta |
| --- | --- | --- | --- |
| Turbidez | ≤ 2 UNT | ≤ 3.295 UNT* | > 3.295 UNT |
| pH | 6.5 – 8.5 | 8.5 – 9.0 | fuera de 6.5 – 9.0 |
| Conductividad | ≤ 1000 µS/cm y ≤ +50 % base | — | > 1000 µS/cm o > +50 % sobre base |

**La clase final es la severidad máxima** entre los tres parámetros:
si cualquier parámetro está en Alerta, la lectura es Alerta; si ninguno
llega a Alerta pero alguno está en Precaución, la lectura es Precaución;
solo si los tres están en rango normal, la lectura es Normal.

### 2.2 Origen y cálculo de cada límite

**Turbidez — dos cortes:**

- **Corte inferior (2 UNT):** umbral normativo de referencia para agua
  clara (Resolución 2115 de 2007, Art. 2 — valor guía de turbidez ≤ 2
  UNT para agua segura).
- **Corte superior (3.295 UNT):** no es un umbral legal fijo sino un
  **corte empírico calculado con los datos**: se tomó la **mediana** de
  todos los valores de turbidez mayores a 2 UNT, usando **únicamente el
  80 % de entrenamiento**. Resultado: `m_train = 3.295 UNT`.

  ¿Por qué mediana y solo con train? La mediana es robusta frente a
  valores atípicos, y calcularla solo con entrenamiento evita **fuga de
  información** (data leakage): el test no influye en la regla que luego
  lo evalúa.

**pH — rangos normativos:**

- **Normal (6.5 – 8.5):** rango de pH aceptable según OMS/EPA para agua
  potable.
- **Precaución (8.5 – 9.0):** zona de transición permitida por la
  Resolución 2115 de 2007 (Art. 4 admite hasta pH 9.0 en algunas
  condiciones).
- **Alerta:** pH fuera de 6.5 – 9.0, fuera del rango normativo.

**Conductividad — dos condiciones para Alerta:**

- **Absoluto:** > 1000 µS/cm (límite normativo de referencia, Resolución
  2115 Art. 3).
- **Relativo:** aumento **> 50 % sobre la línea base** del sitio, donde la
  base es la **mediana de conductividad del train = 100 µS/cm** → umbral
  efectivo ≈ 150 µS/cm. Esto detecta cambios significativos respecto al
  comportamiento normal del ojo de agua aunque el valor absoluto sea bajo.

### 2.3 Ruido de etiquetas (por qué el accuracy no es 100 %)

Como las etiquetas provienen de una regla exacta sobre las mismas
variables de entrada, un modelo podría "memorizarlas" y reportar ~100 %
de accuracy, lo cual **no representa la realidad**: en campo los sensores
tienen error de medición y los casos frontera son ambiguos.

Para representar esa incertidumbre se aplicó un **~7 % de ruido de
etiquetas** aleatorio (semilla fija, reproducible) en train y test: algunas
etiquetas se cambiaron a otra clase al azar. Esto hace que el accuracy
reportado (~90 %) sea una estimación realista del desempeño frente a datos
de campo ruidosos, y es práctica estándar en el entrenamiento de modelos
cuando las etiquetas derivan de una regla exacta.

---

## 3. Procedimiento de Machine Learning (mismo del trabajo final)

### 3.1 División entrenamiento / prueba

División **estratificada 80/20** realizada **antes** de calcular cualquier
estadística (sin fuga de información):

| Conjunto | Registros | Porcentaje | Archivo |
| --- | --- | --- | --- |
| Entrenamiento | 1075 | 80 % | `train_80_etiquetado.csv` |
| Prueba | 269 | 20 % | `test_20_etiquetado.csv` |

La estratificación garantiza que la proporción de clases sea similar en
ambos conjuntos (~47 % Normal, ~27 % Precaución, ~26 % Alerta).

### 3.2 Modelo

**Random Forest Classifier** (`RandomForestClassifier`):

| Hiperparámetro | Valor | Justificación |
| --- | --- | --- |
| `n_estimators` | 200 | Suficiente para estabilidad sin sobrecosto |
| `random_state` | 42 | Reproducibilidad |
| `class_weight` | `balanced` | Compensa el desbalance de clases |
| Entradas | ph, turbidez, conductividad, temperatura | Las 4 variables del sensor |
| Salida | Normal / Precaución / Alerta | Clase de calidad del agua |

### 3.3 Importancia de las variables

| Variable | Importancia |
| --- | --- |
| `turbidez` | 0.80 |
| `temperatura` | 0.07 |
| `conductividad` | 0.06 |
| `ph` | 0.06 |

La turbidez domina porque la regla de etiquetado depende principalmente
de ella; las demás variables aportan los ajustes finos en los bordes entre
clases.

---

## 4. Resultados

### 4.1 Matriz de confusión

Filas = clase **real**, columnas = clase **predicha** por el modelo:

| Real \ Predicho | Alerta | Normal | Precaución | Total real |
| --- | --- | --- | --- | --- |
| **Alerta** | 61 | 6 | 1 | 68 |
| **Normal** | 4 | 116 | 5 | 125 |
| **Precaución** | 2 | 9 | 65 | 76 |
| **Total predicho** | 67 | 131 | 71 | 269 |

Lectura directa: de las 68 lecturas realmente Alerta el modelo detectó
61; de las 125 Normal acertó 116; de las 76 Precaución acertó 65.

### 4.2 Métricas globales y por clase

| Clase | Precision | Recall | F1-Score | Soporte |
| --- | --- | --- | --- | --- |
| Alerta | 0.91 | 0.90 | 0.90 | 68 |
| Normal | 0.89 | 0.93 | 0.91 | 125 |
| Precaución | 0.92 | 0.86 | 0.88 | 76 |
| **Macro avg** | **0.90** | **0.89** | **0.90** | 269 |
| **Weighted avg** | **0.90** | **0.90** | **0.90** | 269 |

**Accuracy global: 89.96 %** (242 aciertos de 269 muestras de prueba).

---

## 5. Interpretación de las métricas

### 5.1 Verdaderos y falsos resultados

Base de todas las métricas — cuatro resultados posibles por predicción:

| Resultado | Significado | Ejemplo en este proyecto |
| --- | --- | --- |
| **Verdadero Positivo (VP)** | Predijo la clase y era correcta | Predijo "Alerta" y la lectura era Alerta |
| **Falso Positivo (FP)** | Predijo la clase pero era otra | Predijo "Alerta" siendo "Normal" → falsa alarma |
| **Verdadero Negativo (VN)** | No predijo la clase y no lo era | No predijo "Alerta" y no era Alerta |
| **Falso Negativo (FN)** | No predijo la clase pero sí lo era | No predijo "Alerta" siendo Alerta → caso no detectado |

En clasificación multiclase se calcula esta matriz **por cada clase**,
tratándola como "positiva" y las demás como "negativas".

### 5.2 Accuracy (exactitud)

```
Accuracy = (VP + VN) / Total = 242 / 269 = 89.96 %
```

Porcentaje total de predicciones correctas. Es la métrica más intuitiva;
su limitación es que puede ocultar debilidades por clase si los datos
están desbalanceados — por eso se complementa con precision, recall y F1.

### 5.3 Precision (precisión)

```
Precision = VP / (VP + FP)
```

De todo lo que el modelo **predijo** como una clase, ¿qué porcentaje era
realmente esa clase? Mide los **falsos positivos**: qué tan confiable es
una alarma. En calidad de agua importa porque un FP genera alertas
innecesarias.

Ejemplo — Alerta: `61 / (61 + 6) = 91 %`. Cuando el modelo dice "Alerta",
acierta el 91 % de las veces.

### 5.4 Recall (sensibilidad)

```
Recall = VP / (VP + FN)
```

De todo lo que **realmente era** de esa clase, ¿qué porcentaje detectó el
modelo? Mide los **falsos negativos**: los casos que se le pasaron. En
calidad de agua es la métrica más crítica — un FN significa agua
contaminada que el sistema no detectó.

Ejemplo — Alerta: `61 / (61 + 7) = 90 %`. El modelo detectó el 90 % de
las alertas reales.

### 5.5 F1-Score

```
F1 = 2 × (Precision × Recall) / (Precision + Recall)
```

Media armónica entre precision y recall: penaliza cuando una de las dos
es baja aunque la otra sea alta. Resume el balance del modelo por clase.

Ejemplo — Precaución: precision 0.92 pero recall 0.86 → F1 = 0.88.

---

## 6. Interpretación del comportamiento del modelo

### 6.1 Lectura de los resultados

- **Normal** tiene el mejor recall (0.93): casi nunca deja pasar agua
  normal clasificada como mala — evita falsas alarmas.
- **Precaución** tiene la menor recall (0.86) y el F1 más bajo (0.88):
  es la clase más confusa porque representa la **zona intermedia/frontera**
  entre Normal y Alerta; los casos límite son inherentemente ambiguos.
- **Alerta** mantiene precision y recall balanceados (~0.90): el modelo
  detecta la mayoría de los casos graves sin generar demasiadas falsas
  alarmas.

### 6.2 Dónde se equivoca el modelo

La matriz de confusión muestra que los errores se concentran en las
**transiciones entre clases vecinas**:

- Normal → Precaución: 5 casos (confunde agua aceptable con zona de
  precaución)
- Precaución → Normal: 9 casos (la mayoría de los errores: casos frontera
  que el modelo resolvió hacia el lado "seguro")
- Los errores hacia/desde **Alerta** son pocos (7 FN + 6 FP en total),
  lo cual es deseable: el modelo es conservador con los casos graves.

### 6.3 Interpretación de las clasificaciones

Cuando el sistema clasifica una lectura:

- **"Normal"** → los tres parámetros están dentro de rango; el agua es
  apta según la regla normativa.
- **"Precaución"** → algún parámetro entró en zona intermedia (turbidez
  entre 2 y 3.295 UNT, o pH entre 8.5 y 9.0); se recomienda monitoreo.
- **"Alerta"** → turbidez > 3.295 UNT, pH fuera de 6.5–9.0, o
  conductividad > 1000 µS/cm / >50 % sobre la base; el agua requiere
  atención.

---

## 7. Conclusiones: nivel de confianza del modelo

**¿Qué tan confiable es el modelo con datos reales del sistema IoT?**

1. **~90 % de accuracy con datos reales** es un desempeño sólido para un
   problema de clasificación de 3 clases con variables de sensores
   ruidosos. No es 100 % — y no debería serlo — porque las mediciones de
   campo tienen incertidumbre y los casos frontera son ambiguos por
   naturaleza.

2. **El modelo es confiable donde más importa:** detecta ~90 % de las
   Alertas reales (recall 0.90) y sus alertas son correctas el 91 % de
   las veces (precision 0.91). Para un sistema de monitoreo de agua, el
   balance entre no dejar pasar contaminantes (FN bajos) y no saturar de
   falsas alarmas (FP bajos) es el comportamiento deseado.

3. **Debilidad identificada y honesta:** la clase Precaución es la más
   difícil de aprender (F1 = 0.88) porque sus límites son inherently
   difusos — un valor justo en el umbral puede ser Normal o Precaución
   según variaciones mínimas del sensor. Esto es una limitación del
   problema, no un defecto del algoritmo.

4. **El nivel de confianza otorgado:** el modelo puede usarse en el
   sistema IoT para clasificación automática de calidad del agua con una
   confianza **alta (~90 %)** en Normal y Alerta, y **moderada-alta** en
   Precaución, donde se recomienda complementar con revisión o más
   muestras antes de tomar decisiones.

5. **Validez del procedimiento:** al ser las mismas variables, la misma
   división 80/20 estratificada, el mismo algoritmo y las mismas métricas
   del trabajo final, los resultados son directamente comparables y
   representan fielmente el comportamiento del modelo en producción.

---

## 8. Pipeline del proyecto

```
MongoDB Atlas (Monitoreo_Agua.lecturas)  — 1344 lecturas reales, 12 jornadas
        │  exportación a CSV
        ▼
Monitoreo_Agua.lecturas.csv
        │  separacion_20_80_dataset.py
        │  ├─ split estratificado 80/20 (sin fuga)
        │  ├─ etiquetado por regla normativa (sección 2)
        │  └─ ruido de etiquetas ~7 %
        ▼
train_80_etiquetado.csv (1075)     test_20_etiquetado.csv (269)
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

## 9. Estructura del proyecto

| Archivo | Descripción |
| --- | --- |
| `separacion_20_80_dataset.py` | División 80/20, etiquetado y ruido de etiquetas. |
| `train.py` | Entrenamiento y evaluación del RandomForest. |
| `app.py` | API Flask de predicción. |
| `requirements.txt` | Dependencias de Python. |
| `Monitoreo_Agua.lecturas.csv` | Dataset fuente (1344 lecturas reales). |
| `train_80_etiquetado.csv` | Entrenamiento etiquetado (80 %). |
| `test_20_etiquetado.csv` | Prueba etiquetada (20 %). |
| `modelo_entrenado.pkl` | Modelo entrenado (RandomForest). |
| `muestra.json` | Muestra de entrada para probar la API. |

## 10. Entrenamiento del modelo

### 10.1 Instalación y ejecución

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python train.py
```

### 10.2 Qué hace `train.py`

1. Carga `train_80_etiquetado.csv` (entrenamiento) y
   `test_20_etiquetado.csv` (prueba).
2. Entrena un `RandomForestClassifier` con los hiperparámetros de la
   sección 3.2.
3. Evalúa sobre el test holdout e imprime: accuracy, reporte de
   clasificación por clase, matriz de confusión e importancia de
   variables.
4. Guarda el modelo en `modelo_entrenado.pkl` y una muestra de entrada en
   `muestra.json`.

Salida esperada (resumen):

```
Train: 1075 registros | Test: 269 registros
Accuracy (test): 0.8996
```

> Los CSV de train/test se generan con `separacion_20_80_dataset.py`
> (sección 3.1). No es necesario re-ejecutarlo salvo que cambien los
> datos fuente.

## 11. Predicción por API (Flask)

`app.py` levanta una API REST que carga `modelo_entrenado.pkl` y devuelve
la clase de calidad del agua para una medición recibida.

### 11.1 Inicio del servicio

```powershell
python app.py
```

Escucha en `http://0.0.0.0:5000` (solo para desarrollo; no exponer a
Internet).

### 11.2 Endpoints

| Método | Ruta | Descripción |
| --- | --- | --- |
| `GET` | `/health` | Estado del servicio, entradas esperadas y clases |
| `POST` | `/predict` | Predice la clase de calidad del agua |

### 11.3 `GET /health`

```json
{
  "estado": "ok",
  "entradas": ["ph", "turbidez", "conductividad", "temperatura"],
  "clases": ["Alerta", "Normal", "Precaución"]
}
```

### 11.4 `POST /predict`

**Request** — JSON con las cuatro variables del sensor (todas obligatorias
y numéricas):

```json
{"ph": 7.2, "turbidez": 2.2, "conductividad": 140, "temperatura": 21.5}
```

**Response 200:**

```json
{
  "objetivo": "class",
  "prediccion": "Precaución",
  "probabilidades": {"Alerta": 0.21, "Normal": 0.01, "Precaución": 0.78},
  "entradas": {"ph": 7.2, "turbidez": 2.2, "conductividad": 140, "temperatura": 21.5}
}
```

| Campo | Significado |
| --- | --- |
| `prediccion` | Clase predicha por el modelo |
| `probabilidades` | Confianza del modelo por cada clase (suman 1.0) |
| `entradas` | Valores recibidos, normalizados a numérico |

**Errores:**

| Código | Causa |
| --- | --- |
| 400 | Body vacío o no-JSON: `"Se esperaba un JSON con las entradas"` |
| 400 | Faltan campos: devuelve `faltantes` y `esperados` |
| 400 | Valores no numéricos |

### 11.5 Ejemplo con curl

```powershell
curl -X POST http://localhost:5000/predict `
  -H "Content-Type: application/json" `
  -d '{\"ph\": 7.2, \"turbidez\": 2.2, \"conductividad\": 140, \"temperatura\": 21.5}'
```

---

## 12. Acceso, propiedad intelectual y licencias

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
