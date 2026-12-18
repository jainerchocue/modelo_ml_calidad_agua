import math
import random
import sys
from getpass import getpass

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
    lecturas = base["lecturas"]

    total = lecturas.count_documents({})
    en_rango = lecturas.count_documents(FILTRO)
    con_escenario = lecturas.count_documents({"escenarioSimulado": {"$exists": True}})
    en_rango_con_escenario = lecturas.count_documents({
        **FILTRO,
        "escenarioSimulado": {"$exists": True},
    })

    print(f"Total de documentos en lecturas:        {total}")
    print(f"Con _id numerico 1-1344:                 {en_rango}")
    print(f"Con escenarioSimulado (todas):          {con_escenario}")
    print(f"En rango 1-1344 con escenarioSimulado:  {en_rango_con_escenario}")

    fuera = lecturas.find_one({"_id": {"$nin": IDS}, "escenarioSimulado": {"$exists": True}})
    if fuera:
        print("Ejemplo fuera de rango:", fuera)
    else:
        muestra = lecturas.find_one({"escenarioSimulado": {"$exists": True}})
        print("Ejemplo con escenarioSimulado:", muestra)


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
            else:
                actualizar_escenario(base, "--aplicar" in sys.argv)
    except (PyMongoError, ValueError) as error:
        raise SystemExit(f"Error: {error}") from error
