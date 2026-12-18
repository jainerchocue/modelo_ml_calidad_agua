from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

# Entrenamiento del modelo: clasifica la calidad del agua
# (Normal, Precaución, Alerta) a partir de pH, turbidez, conductividad
# y temperatura. Entrena con train_80_etiquetado.csv y evalua con
# test_20_etiquetado.csv (holdout real generado por separacion_20_80_dataset.py).


CARPETA = Path(__file__).parent
ARCHIVO_TRAIN = CARPETA / "train_80_etiquetado.csv"
ARCHIVO_TEST = CARPETA / "test_20_etiquetado.csv"
ARCHIVO_MODELO = CARPETA / "modelo_entrenado.pkl"

ENTRADAS = ["ph", "turbidez", "conductividad", "temperatura"]
OBJETIVO = "class"


def cargar(ruta):
    df = pd.read_csv(ruta)
    x = df[ENTRADAS]
    y = df[OBJETIVO]

    if x.isna().any().any() or y.isna().any():
        raise ValueError(f"Error: {ruta.name} contiene valores NaN")

    return x, y


def main():
    x_train, y_train = cargar(ARCHIVO_TRAIN)
    x_test, y_test = cargar(ARCHIVO_TEST)

    modelo = RandomForestClassifier(
        n_estimators=200, random_state=42, n_jobs=-1, class_weight="balanced"
    )
    modelo.fit(x_train, y_train)

    predicciones = modelo.predict(x_test)

    print(f"Train: {len(x_train)} registros | Test: {len(x_test)} registros")
    print("Clases:", list(modelo.classes_))
    print()
    print("Accuracy (test):", round(accuracy_score(y_test, predicciones), 4))
    print()
    print(classification_report(y_test, predicciones))
    print("Matriz de confusion:")
    print(confusion_matrix(y_test, predicciones, labels=modelo.classes_))
    print()
    print("Importancia de variables:")
    for nombre, importancia in sorted(
        zip(ENTRADAS, modelo.feature_importances_), key=lambda p: -p[1]
    ):
        print(f"  {nombre:15s}: {importancia:.4f}")

    joblib.dump(
        {
            "modelo": modelo,
            "entradas": ENTRADAS,
            "objetivo": OBJETIVO,
            "clases": list(modelo.classes_),
        },
        ARCHIVO_MODELO,
    )

    # Muestra de entrada para probar el endpoint /predict
    muestra = x_test.iloc[[0]]
    muestra.to_json(CARPETA / "muestra.json", orient="records", indent=2)

    print()
    print("Modelo entrenado y guardado en", ARCHIVO_MODELO.name)
    print("Etiqueta real:", y_test.iloc[0])
    print("Prediccion:", predicciones[0])
    print("Muestra de entrada:", muestra.to_dict(orient="records")[0])


if __name__ == "__main__":
    main()
