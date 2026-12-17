"""Prueba del esquema de generación: reglas de coherencia que el mundo correcto debe cumplir.

Si una regla falla, los datos ficticios tendrían errores que nadie sembró a propósito y el diagnóstico
los confundiría con los del catálogo.
"""
from collections import Counter, defaultdict
from datetime import timedelta

from . import catalogos as cat
from .entidades import Mundo, edad
from .errores import TASAS

RANGOS = {"talla": (135, 200), "peso": (30, 180), "imc": (15, 50), "sistolica": (80, 220), "diastolica": (45, 130)}


def verificar(m: Mundo, sembrados: list[dict], tamanos: dict[tuple[str, str], int]) -> list[dict]:
    corte = m.p.fecha_corte
    resultados: list[dict] = []

    def regla(nombre: str, fallas: int, revisados: int, detalle: str = ""):
        resultados.append(dict(regla=nombre, revisados=revisados, fallas=fallas, cumple=fallas == 0, detalle=detalle))

    por_id = {b["beneficiario_id"]: b for b in m.beneficiarios}
    programas = {p["programa_id"]: p for p in m.programas}
    codigo_programa = {p["programa_id"]: p["codigo"] for p in m.programas}

    adultos_por_hogar = Counter(b["hogar_id"] for b in m.beneficiarios if not b["es_menor_de_edad"])
    regla("Todo hogar tiene al menos un adulto",
          sum(1 for h in m.hogares if adultos_por_hogar[h["hogar_id"]] == 0), len(m.hogares))

    menores = [b for b in m.beneficiarios if b["es_menor_de_edad"]]
    malos = [b for b in menores if not b["representante_id"]
             or por_id[b["representante_id"]]["hogar_id"] != b["hogar_id"]
             or por_id[b["representante_id"]]["es_menor_de_edad"]
             or b["telefono"] != por_id[b["representante_id"]]["telefono"]]
    regla("Todo menor tiene un representante adulto de su hogar y comparte su teléfono", len(malos), len(menores))

    fuera = [i for i in m.inscripciones
             if not programas[i["programa_id"]]["edad_minima"]
             <= edad(por_id[i["beneficiario_id"]]["fecha_nacimiento"], i["fecha_inscripcion"])
             <= programas[i["programa_id"]]["edad_maxima"]]
    regla("La edad al inscribirse está dentro del rango del programa", len(fuera), len(m.inscripciones))

    regla("La inscripción es igual o posterior al registro de la persona",
          sum(1 for i in m.inscripciones if i["fecha_inscripcion"] < por_id[i["beneficiario_id"]]["fecha_registro"]),
          len(m.inscripciones))
    regla("Nadie se registra antes de nacer",
          sum(1 for b in m.beneficiarios if b["fecha_registro"] < b["fecha_nacimiento"]), len(m.beneficiarios))

    vigencia = {(i["beneficiario_id"], codigo_programa[i["programa_id"]]): i for i in m.inscripciones}
    fuera = [v for v in m.visitas
             if not (vigencia[(v["beneficiario_id"], v["programa_codigo"])]["fecha_inscripcion"] <= v["fecha"]
                     <= (vigencia[(v["beneficiario_id"], v["programa_codigo"])]["fecha_retiro"] or corte))]
    regla("Cada visita ocurre durante la vigencia de su inscripción", len(fuera), len(m.visitas))
    def inhabil(d):
        return d.weekday() >= 5 or d in cat.FESTIVOS
    regla("Las visitas caen en días hábiles (sin fines de semana ni festivos)",
          sum(1 for v in m.visitas if inhabil(v["fecha"])), len(m.visitas))
    regla("Los tamizajes y las sesiones de taller caen en días hábiles",
          sum(1 for t in m.tamizajes if inhabil(t["fecha"])) + sum(1 for a in m.asistencias if inhabil(a["fecha"])),
          len(m.tamizajes) + len(m.asistencias))
    repetidas = Counter((v["beneficiario_id"], v["fecha"]) for v in m.visitas)
    regla("Una persona recibe como máximo una visita por día",
          sum(c - 1 for c in repetidas.values() if c > 1), len(m.visitas))

    malos = [t for t in m.tamizajes
             if edad(por_id[t["beneficiario_id"]]["fecha_nacimiento"], t["fecha"]) < 18 or not t["autoriza"]]
    regla("Los tamizajes son de mayores de edad con autorización de datos sensibles", len(malos), len(m.tamizajes))
    malos = [t for t in m.tamizajes if any(not lo <= t[c] <= hi for c, (lo, hi) in RANGOS.items())]
    regla("Las mediciones están en rangos fisiológicos plausibles", len(malos), len(m.tamizajes))
    malos = [t for t in m.tamizajes if abs(t["imc"] - t["peso"] / (t["talla"] / 100) ** 2) > 0.1]
    regla("El IMC corresponde al peso y la talla", len(malos), len(m.tamizajes))

    sede_de = {h["hogar_id"]: h["sede"] for h in m.hogares}
    inscritos = defaultdict(set)
    for i in m.inscripciones:
        inscritos[codigo_programa[i["programa_id"]]].add(i["beneficiario_id"])
    representantes_inf = {por_id[b]["representante_id"] for b in inscritos["INF01"] if por_id[b]["representante_id"]}
    programa_taller = {"T01": "SAL01", "T02": "INF01", "T03": "FOR01", "T04": "FAM01", "T05": "MAY01"}
    malos = []
    for a in m.asistencias:
        if a["beneficiario_id"] is None:
            continue
        b = por_id[a["beneficiario_id"]]
        programa = programa_taller[a["taller_codigo"]]
        valido = b["beneficiario_id"] in (representantes_inf if programa == "INF01" else inscritos[programa])
        if not valido or sede_de[b["hogar_id"]] != a["sede"]:
            malos.append(a)
    regla("Cada asistente inscrito pertenece al programa y a la sede del taller", len(malos), len(m.asistencias))
    externos = sum(1 for a in m.asistencias if a["beneficiario_id"] is None)
    proporcion = externos / max(1, len(m.asistencias))
    regla("Los asistentes no inscritos son entre el 1 % y el 10 % de la asistencia",
          0 if 0.01 <= proporcion <= 0.10 else 1, len(m.asistencias), f"{proporcion:.1%}")

    documentos = Counter(b["documento"] for b in m.beneficiarios)
    regla("Cada documento pertenece a una sola persona", sum(c - 1 for c in documentos.values() if c > 1),
          len(m.beneficiarios))

    def tipo_esperado(b):
        anios = edad(b["fecha_nacimiento"], corte)
        return {"PPT", "CE"} if b["tipo_documento"] in ("PPT", "CE") else ({"RC"} if anios < 7 else {"TI"} if anios < 18 else {"CC"})
    regla("El tipo de documento corresponde a la edad",
          sum(1 for b in m.beneficiarios if b["tipo_documento"] not in tipo_esperado(b)), len(m.beneficiarios))

    con_visitas = {(i["beneficiario_id"]) for i in m.inscripciones
                   if codigo_programa[i["programa_id"]] in ("SAL01", "INF01", "FAM01", "MAY01")
                   and i["estado"] == "activa" and i["fecha_inscripcion"] <= corte - timedelta(days=90)}
    ultima = {}
    for v in m.visitas:
        ultima[v["beneficiario_id"]] = max(ultima.get(v["beneficiario_id"], v["fecha"]), v["fecha"])
    pendientes = sum(1 for b in con_visitas if b not in ultima or ultima[b] < corte - timedelta(days=90))
    proporcion = pendientes / max(1, len(con_visitas))
    regla("Entre el 5 % y el 50 % de los beneficiarios lleva más de 90 días sin visita",
          0 if 0.05 <= proporcion <= 0.50 else 1, len(con_visitas), f"{proporcion:.1%}")

    # Las tasas se comparan sobre los registros originales: las copias (E3) heredan errores y no cuentan.
    copias = {s["registro"] for s in sembrados if s["error"] == "E3"}
    conteo = Counter((s["error"], s["fuente"], s["objeto"]) for s in sembrados
                     if s["registro"] is not None and (s["error"] == "E3" or s["registro"] not in copias))
    desvios = []
    for error, por_fuente in TASAS.items():
        for (fuente, objeto), n in tamanos.items():
            if fuente not in por_fuente or (error == "E8" and objeto != "visitas_domiciliarias"):
                continue
            if fuente == "postgres" and objeto != "beneficiarios":
                continue
            real = conteo[(error, fuente, objeto)] / n
            if abs(real - por_fuente[fuente]) > 0.01:
                desvios.append(f"{error} {objeto}: {real:.1%} frente a {por_fuente[fuente]:.1%}")
    regla("Cada error se sembró en la proporción configurada (±1 punto)", len(desvios),
          sum(1 for s in sembrados if s["registro"] is not None), "; ".join(desvios))
    return resultados
