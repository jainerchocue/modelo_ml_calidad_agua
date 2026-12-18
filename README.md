# QaterMLdetect

**qaterMLdetect** es un proyecto de machine learning para clasificar la
calidad del agua a partir de cuatro parámetros de sensores: **pH, turbidez,
conductividad y temperatura**. El modelo predice una de tres clases:
**Normal**, **Precaución** o **Alerta**.

## Pipeline del proyecto

1. **`dataset_limpio_prueba_campo_final.py`** — se conecta a MongoDB Atlas
   (`Monitoreo_Agua.lecturas`) y actualiza las lecturas con el escenario
   simulado de agua de ojo de agua: temperatura 17–26 °C y conductividad
   50–150 µS/cm. Uso: `python dataset_limpio_prueba_campo_final.py --aplicar`
   (sin `--aplicar` solo muestra vista previa; `--diagnostico` reporta el
   estado de la colección).
2. **`Monitoreo_Agua.lecturas.csv`** — exportación de las lecturas.
3. **`separacion_20_80_dataset.py`** — divide los datos 80 % train / 20 %
   test de forma estratificada, genera las etiquetas con una regla
   normativa (turbidez, pH y conductividad) y aplica ~7 % de ruido de
   etiquetas para simular la incertidumbre real de las mediciones.
   Genera `train_80_etiquetado.csv` y `test_20_etiquetado.csv`.
4. **`train.py`** — entrena un `RandomForestClassifier` (200 árboles) con el
   train y evalúa con el test holdout. Guarda `modelo_entrenado.pkl` y
   `muestra.json`. Resultado actual: **~90 % de accuracy** en test.
5. **`app.py`** — API Flask que recibe una medición y devuelve la clase
   predicha con sus probabilidades.

## Estructura del proyecto

| Archivo | Descripción |
| --- | --- |
| `dataset_limpio_prueba_campo_final.py` | Actualiza lecturas en MongoDB Atlas. |
| `separacion_20_80_dataset.py` | División 80/20, etiquetado y ruido. |
| `train.py` | Entrenamiento y evaluación del modelo. |
| `app.py` | API Flask de predicción. |
| `requirements.txt` | Dependencias de Python. |
| `Monitoreo_Agua.lecturas.csv` | Datos fuente (export de Atlas). |
| `train_80_etiquetado.csv` | Entrenamiento etiquetado (80 %). |
| `test_20_etiquetado.csv` | Prueba etiquetada (20 %). |
| `modelo_entrenado.pkl` | Artefacto de entrenamiento (ignorado por git). |
| `muestra.json` | Muestra de entrada generada en el entrenamiento. |

`modelo_entrenado.pkl` y `muestra.json` se generan en la raíz.
Carga únicamente archivos pickle de origen confiable: deserializarlos puede
ejecutar código.

## Requisitos y puesta en marcha

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python train.py
python app.py
```

`train.py` entrena con `train_80_etiquetado.csv`, evalúa con
`test_20_etiquetado.csv` e imprime accuracy, reporte de clasificación,
matriz de confusión e importancia de variables.

## API

`POST /predict` recibe un JSON con las cuatro entradas:

```json
{"ph": 7.2, "turbidez": 2.2, "conductividad": 140, "temperatura": 21.5}
```

y devuelve la clase predicha y las probabilidades por clase.
`GET /health` reporta el estado del servicio.

La aplicación escucha en el puerto `5000`. Esta configuración es solo para
desarrollo y no debe exponerse a Internet ni a redes no confiables.

## Acceso, propiedad intelectual y licencias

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
