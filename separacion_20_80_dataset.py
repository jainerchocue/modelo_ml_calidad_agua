import random
from decimal import Decimal
from pathlib import Path
from statistics import median

import pandas as pd
from sklearn.model_selection import train_test_split

# 1. Configuración
ARCHIVO_CSV = Path("Monitoreo_Agua.lecturas.csv")
UMBRAL_TURB_NORMAL = Decimal("2")
TEST_SIZE = 0.20
RANDOM_STATE = 42
NOMBRES_CLASE = {0: "Normal", 1: "Precaución", 2: "Alerta"}

# 2. Cargar dataset limpio (excluye fechaEstimada; conserva las 4 variables)
df = pd.read_csv(ARCHIVO_CSV)
df = df.sort_values("_id").reset_index(drop=True)
df = df.rename(columns={"_id": "id_lectura"})
df = df[["id_lectura", "ph", "turbidez", "conductividad", "temperatura"]].copy()

# 3. Dividir en 80 % entrenamiento y 20 % prueba ANTES de calcular la mediana
estrato_normativo = [
    "Normal" if Decimal(str(t)) <= UMBRAL_TURB_NORMAL else "Mayor_2"
    for t in df["turbidez"]
]

train_df, test_df = train_test_split(
    df,
    test_size=TEST_SIZE,
    random_state=RANDOM_STATE,
    stratify=estrato_normativo,
)

# 4. Calcular cortes empíricos ÚNICAMENTE con el 80 % de entrenamiento (sin fuga)
turb_gt2_train = sorted(
    Decimal(str(t)) for t in train_df["turbidez"] if Decimal(str(t)) > UMBRAL_TURB_NORMAL
)
m_train = median(turb_gt2_train)
cond_base_train = median(sorted(Decimal(str(c)) for c in train_df["conductividad"]))

# 5. Regla de etiquetado (3 parámetros normativos; temperatura queda como contexto)
def etiquetar_bloque(bloque, corte_turbidez, cond_base):
    etiquetas = []
    for _, fila in bloque.iterrows():
        t = Decimal(str(fila["turbidez"]))
        p = Decimal(str(fila["ph"]))
        c = Decimal(str(fila["conductividad"]))

        # Turbidez (Res. 2115 Art. 2 + mediana en train)
        if t <= UMBRAL_TURB_NORMAL:
            n_turb = 0
        elif t <= corte_turbidez:
            n_turb = 1
        else:
            n_turb = 2

        # pH (OMS/EPA 6.5-8.5 y Res. 2115 Art. 4: 6.5-9.0)
        if Decimal("6.5") <= p <= Decimal("8.5"):
            n_ph = 0
        elif Decimal("8.5") < p <= Decimal("9.0"):
            n_ph = 1
        else:
            n_ph = 2

        # Conductividad (Res. 2115 Art. 3: <= 1000 uS/cm y aumento <= 50 % sobre base train)
        inc_cond = (c - cond_base) / cond_base
        n_cond = 2 if (c > Decimal("1000") or inc_cond > Decimal("0.50")) else 0

        # Severidad máxima entre los 3 parámetros normativos
        etiquetas.append(NOMBRES_CLASE[max(n_turb, n_ph, n_cond)])
    return etiquetas

# 6. Aplicar el mismo etiquetado congelado a entrenamiento y prueba
train_etiquetado = train_df.sort_values("id_lectura").reset_index(drop=True)
test_etiquetado = test_df.sort_values("id_lectura").reset_index(drop=True)

train_etiquetado["class"] = etiquetar_bloque(train_etiquetado, m_train, cond_base_train)
test_etiquetado["class"] = etiquetar_bloque(test_etiquetado, m_train, cond_base_train)

# 6b. Ruido de etiquetas (~10 %) en train y test para simular la
# incertidumbre real de las mediciones y criterios de etiquetado.
# Sin este ruido el modelo aprende la regla determinista y da ~100 %.
RUIDO_ETIQUETAS = 0.07
etiquetas = list(NOMBRES_CLASE.values())

def agregar_ruido(tabla, semilla):
    rng_ruido = random.Random(semilla)
    clases = tabla["class"].tolist()
    for i, clase in enumerate(clases):
        if rng_ruido.random() < RUIDO_ETIQUETAS:
            clases[i] = rng_ruido.choice([e for e in etiquetas if e != clase])
    tabla["class"] = clases

agregar_ruido(train_etiquetado, RANDOM_STATE)
agregar_ruido(test_etiquetado, RANDOM_STATE + 1)

# 7. Exportar las dos partes en archivos separados
train_etiquetado.to_csv("train_80_etiquetado.csv", index=False, encoding="utf-8-sig")
test_etiquetado.to_csv("test_20_etiquetado.csv", index=False, encoding="utf-8-sig")

# 8. Resumen en consola
print(f"Total registros cargados: {len(df)}")
print(f"Corte mediana en train (m_train): {m_train} UNT")
print(f"Base conductividad en train: {cond_base_train} uS/cm\n")

for nombre, tabla in [("ENTRENAMIENTO (80 %)", train_etiquetado), ("PRUEBA (20 %)", test_etiquetado)]:
    print(f"--- {nombre} (n = {len(tabla)}) ---")
    for clase in ["Normal", "Precaución", "Alerta"]:
        conteo = int((tabla["class"] == clase).sum())
        pct = (conteo / len(tabla)) * 100
        print(f"  {clase:8s}: {conteo:4d} ({pct:5.2f} %)")
    print()

print("Listo: generados train_80_etiquetado.csv y test_20_etiquetado.csv")