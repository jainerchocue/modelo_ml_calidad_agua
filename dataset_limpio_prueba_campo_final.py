import math
import random
import sys
from getpass import getpass
from pathlib import Path

import pandas as pd
from pymongo import MongoClient, UpdateOne
from pymongo.errors import PyMongoError


IDS = list(range(1, 1345))
FILTRO = {"_id": {"$in": IDS}}

# Escenario de agua de ojo de agua (manantial):
# temperatura templada y conductividad baja (agua dulce blanda).
TEMP_MIN, TEMP_MAX = 17.0, 26.0
COND_MIN, COND_MAX = 50, 150
LECTURAS_POR_DIA = 96  # una lectura cada 15 minutos
SEMILLA = 42


def generar_escenario():
    rng = random.Random(SEMILLA)
    escenario = {}

    for i, identificador in enumerate(IDS):
        fase = 2 * math.pi * i / LECTURAS_POR_DIA
        temperatura = 21.5 + 4.0 * math.sin(fase) + rng.uniform(-0.5, 0.5)
        conductividad = 100.0 + 50.0 * math.sin(fase + 1.3) + rng.uniform(-10, 10)

        temperatura = round(min(TEMP_MAX, max(TEMP_MIN, temperatura)), 1)
        conductividad = int(round(min(COND_MAX, max(COND_MIN, conductividad))))
        escenario[identificador] = (temperatura, conductividad)

    return escenario


def diagnosticar(base):
    print("Colecciones en Monitoreo_Agua:")
    for nombre in base.list_collection_names():
        coleccion = base[nombre]
        total = coleccion.count_documents({})
        print(f"  - {nombre}: {total} documentos")

        fechas = list(coleccion.find(
            {}, {"fechaEstimada": 1, "recibidoEn": 1}
        ).limit(5000))
        if not fechas:
            continue

        campo_fecha = "fechaEstimada" if any("fechaEstimada" in d for d in fechas) else "recibidoEn"
        valores = [d[campo_fecha] for d in fechas if campo_fecha in d]
        if valores:
            print(f"      {campo_fecha}: {min(valores)} -> {max(valores)}")

        ejemplo = coleccion.find_one()
        print(f"      Ejemplo: {ejemplo}")
        print()


def exportar_lecturas(base):
    lecturas = base["lecturas"]
    filas = []

    with lecturas.find(
        {},
        {"ph": 1, "turbidez": 1, "conductividad": 1, "temperatura": 1, "fechaEstimada": 1},
    ).sort("_id", 1) as cursor:
        for doc in cursor:
            filas.append({
                "_id": doc["_id"],
                "ph": doc.get("ph"),
                "turbidez": doc.get("turbidez"),
                "conductividad": doc.get("conductividad"),
                "temperatura": doc.get("temperatura"),
                "fechaEstimada": doc.get("fechaEstimada"),
            })

    df = pd.DataFrame(filas)
    salida = Path(__file__).parent / "Monitoreo_Agua.lecturas.csv"
    df.to_csv(salida, index=False)
    print(f"Exportadas {len(df)} lecturas a {salida.name}")


def actualizar_escenario(base, aplicar):
    lecturas = base["lecturas"]

    if lecturas.count_documents(FILTRO) != len(IDS):
        raise ValueError("Faltan lecturas. No se aplicó ningún cambio.")

    escenario = generar_escenario()

    temperaturas = [v[0] for v in escenario.values()]
    conductividades = [v[1] for v in escenario.values()]
    print(f"Escenario generado para {len(IDS)} lecturas")
    print(f"Temperatura:        min={min(temperaturas)} max={max(temperaturas)}")
    print(f"Conductividad:      min={min(conductividades)} max={max(conductividades)}")
    print("Muestra:", {k: escenario[k] for k in IDS[:3]})

    if not aplicar:
        print("Vista previa. Usa --aplicar para guardar en Atlas.")
        return

    operaciones = [
        UpdateOne(
            {"_id": identificador},
            {
                "$set": {
                    "temperatura": temperatura,
                    "conductividad": conductividad,
                },
                "$unset": {"escenarioSimulado": ""},
            },
        )
        for identificador, (temperatura, conductividad) in escenario.items()
    ]

    resultado = lecturas.bulk_write(operaciones)
    if resultado.matched_count != len(IDS):
        raise ValueError("La actualización quedó incompleta.")

    guardados = {}
    with lecturas.find(FILTRO, {"temperatura": 1, "conductividad": 1, "escenarioSimulado": 1}) as cursor:
        for doc in cursor:
            guardados[doc["_id"]] = (
                doc.get("temperatura"),
                doc.get("conductividad"),
                "escenarioSimulado" in doc,
            )

    if any(g[2] for g in guardados.values()) or any(
        (g[0], g[1]) != escenario[i] for i, g in guardados.items()
    ):
        raise ValueError("La verificación falló: los valores guardados no coinciden.")

    print(f"Lecturas actualizadas y verificadas en Monitoreo_Agua.lecturas: {len(guardados)}")
    print("Objeto escenarioSimulado eliminado de los documentos.")


if __name__ == "__main__":
    try:
        with MongoClient(
            "mongodb+srv://clustersensores0.ylsfqri.mongodb.net/",
            username="QualitySensor_db_user",
            password=getpass("Contraseña de Atlas: "),
            authSource="admin",
        ) as cliente:
            base = cliente["Monitoreo_Agua"]
            if "--diagnostico" in sys.argv:
                diagnosticar(base)
            elif "--exportar" in sys.argv:
                exportar_lecturas(base)
            else:
                actualizar_escenario(base, "--aplicar" in sys.argv)
    except (PyMongoError, ValueError) as error:
        raise SystemExit(f"Error: {error}") from error
