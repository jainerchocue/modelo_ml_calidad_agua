from pathlib import Path

import joblib
import pandas as pd
from flask import Flask, jsonify, request

# API de qaterMLdetect: recibe una medicion de calidad del agua y devuelve
# la clase predicha (Normal, Precaución, Alerta) junto con las
# probabilidades de cada clase.

CARPETA = Path(__file__).parent
ARCHIVO_MODELO = CARPETA / "modelo_entrenado.pkl"

app = Flask(__name__)

artifacts = joblib.load(ARCHIVO_MODELO)
modelo = artifacts["modelo"]
ENTRADAS = artifacts["entradas"]
CLASES = artifacts["clases"]


@app.route("/predict", methods=["POST"])
def predict():
    datos = request.get_json(silent=True)

    if not datos:
        return jsonify({"error": "Se esperaba un JSON con las entradas"}), 400

    faltantes = [c for c in ENTRADAS if c not in datos]
    if faltantes:
        return jsonify({
            "error": "Faltan campos",
            "faltantes": faltantes,
            "esperados": ENTRADAS,
        }), 400

    try:
        x = pd.DataFrame([{c: float(datos[c]) for c in ENTRADAS}], columns=ENTRADAS)
    except (TypeError, ValueError):
        return jsonify({"error": "Los valores deben ser numericos"}), 400

    clase = modelo.predict(x)[0]
    probabilidades = modelo.predict_proba(x)[0]

    return jsonify({
        "objetivo": artifacts["objetivo"],
        "prediccion": str(clase),
        "probabilidades": {
            str(c): round(float(p), 4) for c, p in zip(CLASES, probabilidades)
        },
        "entradas": x.to_dict(orient="records")[0],
    }), 200


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"estado": "ok", "entradas": ENTRADAS, "clases": CLASES}), 200


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5000)
