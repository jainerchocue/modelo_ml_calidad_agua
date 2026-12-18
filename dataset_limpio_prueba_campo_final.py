import sys
from getpass import getpass
from pathlib import Path

import pandas as pd
from pymongo import MongoClient
from pymongo.errors import PyMongoError


ARCHIVO_SALIDA = Path(__file__).parent / "Monitoreo_Agua.lecturas.csv"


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
    df.to_csv(ARCHIVO_SALIDA, index=False)
    print(f"Exportadas {len(df)} lecturas a {ARCHIVO_SALIDA.name}")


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
            else:
                exportar_lecturas(base)
    except (PyMongoError, ValueError) as error:
        raise SystemExit(f"Error: {error}") from error
