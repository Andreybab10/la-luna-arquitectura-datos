"""Catálogo de errores del ACA 1 (Tabla 3) y su siembra en los registros de cada fuente.

Cada error sembrado queda en un registro con la fuente, el registro, el campo, el valor antes y después.
Ese registro permite comprobar después si el diagnóstico encuentra lo que se sembró.
"""
import copy
import random
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from . import catalogos as cat
from .formatos import ENCABEZADOS, FECHA_PROPIA, FORMATO_FECHA

CATALOGO = {
    "E1": ("Documento escrito con puntos o espacios", "Validez y unicidad"),
    "E2": ("Nombre sin tildes, abreviado o con error de digitación", "Consistencia y unicidad"),
    "E3": ("Misma persona o mismo evento registrado más de una vez", "Unicidad"),
    "E4": ("Campo obligatorio vacío", "Completitud"),
    "E5": ("Fecha en un formato distinto al de la fuente", "Validez"),
    "E6": ("Encabezados y separadores distintos entre sedes", "Consistencia"),
    "E7": ("Dos versiones del formulario con campos renombrados", "Consistencia"),
    "E8": ("Barrio o teléfono distinto al del sistema de inscripción", "Consistencia y exactitud"),
    "E9": ("Registro sin autorización de tratamiento de datos", "Cumplimiento"),
    # Agregado tras la prueba piloto: sin estos casos, las reglas de rango del perfilado no se podían comprobar.
    "E10": ("Valor fuera de rango o en otra unidad", "Validez"),
}

# Proporción de registros que recibe cada error. Los formularios de campo y las planillas de los talleres
# se diligencian con prisa, por eso tienen más errores que el sistema de inscripción.
TASAS = {
    "E1": {"postgres": 0.06, "mongo": 0.12, "csv": 0.15},
    "E2": {"postgres": 0.04, "mongo": 0.10, "csv": 0.12},
    "E3": {"postgres": 0.025, "mongo": 0.02, "csv": 0.03},
    "E4": {"postgres": 0.04, "mongo": 0.04, "csv": 0.05},
    "E5": {"mongo": 0.10, "csv": 0.12},
    "E8": {"mongo": 0.06},
    "E9": {"postgres": 0.03, "mongo": 0.03, "csv": 0.04},
    "E10": {"mongo": 0.02},
}


@dataclass(frozen=True)
class Rutas:
    documento: str
    nombre: tuple[str, ...]
    autoriza: str
    obligatorios: tuple[str, ...]
    fecha: str | None = None
    barrio: str | None = None
    telefono: str | None = None
    medida: str | None = None


RUTAS = {
    ("beneficiarios", None): Rutas("documento", ("nombres", "apellidos"), "autoriza_tratamiento",
                                   ("documento", "fecha_nacimiento", "telefono")),
    ("visitas_domiciliarias", 1): Rutas("documento", ("nombre_beneficiario",), "autoriza_tratamiento",
                                        ("documento", "fecha", "promotor"), "fecha", "barrio", "telefono",
                                        "duracion_min"),
    ("visitas_domiciliarias", 2): Rutas("beneficiario.documento", ("beneficiario.nombre_completo",),
                                        "consentimiento.tratamiento_datos",
                                        ("beneficiario.documento", "fecha_visita", "promotor_codigo"),
                                        "fecha_visita", "ubicacion.barrio", "contacto.telefono", "duracion_minutos"),
    ("tamizajes_salud", 1): Rutas("documento", ("nombre",), "autoriza_datos_sensibles",
                                  ("documento", "fecha", "promotor"), "fecha", medida="talla_cm"),
    ("tamizajes_salud", 2): Rutas("beneficiario.documento", ("beneficiario.nombre_completo",),
                                  "consentimiento.datos_sensibles",
                                  ("beneficiario.documento", "fecha_tamizaje", "promotor_codigo"), "fecha_tamizaje",
                                  medida="mediciones.talla_cm"),
    ("asistencia_norte.csv", None): Rutas("documento", ("nombre_asistente",), "autoriza_datos",
                                          ("fecha", "codigo_taller", "documento"), "fecha"),
    ("asistencia_sur.csv", None): Rutas("Cedula", ("Nombre y apellidos",), "Autoriza tratamiento",
                                        ("Fecha", "Taller", "Cedula"), "Fecha"),
}

SEDE_DE_BARRIO = {barrio: sede for sede, lista in cat.BARRIOS.items() for barrio, _, _ in lista}


def leer(registro: dict, ruta: str):
    actual = registro
    for parte in ruta.split("."):
        if not isinstance(actual, dict) or parte not in actual:
            return None
        actual = actual[parte]
    return actual


def escribir(registro: dict, ruta: str, valor, borrar: bool = False):
    *padres, ultimo = ruta.split(".")
    actual = registro
    for parte in padres:
        actual = actual.setdefault(parte, {})
    if borrar:
        actual.pop(ultimo, None)
    else:
        actual[ultimo] = valor


def sin_tildes(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def vacio(valor) -> bool:
    return valor is None or (isinstance(valor, str) and not valor.strip())


class Sembrador:
    def __init__(self, semilla: int, fecha_corte):
        # Generador aleatorio propio: cambiar una tasa no altera el mundo correcto.
        self.rng = random.Random(semilla * 7919 + 1)
        self.corte = fecha_corte
        self.registro: list[dict] = []

    def anotar(self, fuente, objeto, registro, campo, error, antes, despues):
        self.registro.append(dict(fuente=fuente, objeto=objeto, registro=registro, campo=campo, error=error,
                                  antes=None if antes is None else str(antes),
                                  despues=None if despues is None else str(despues)))

    def elegir(self, n: int, tasa: float) -> list[int]:
        return sorted(self.rng.sample(range(n), round(n * tasa))) if n else []

    def elegir_donde(self, registros: list[dict], tasa: float, posible) -> list[int]:
        """Elige solo entre los registros donde el error se puede producir (por ejemplo, documento no vacío)."""
        candidatos = [i for i, r in enumerate(registros) if posible(r)]
        return sorted(self.rng.sample(candidatos, min(len(candidatos), round(len(registros) * tasa))))

    def uid(self) -> str:
        return str(uuid.UUID(int=self.rng.getrandbits(128), version=4))

    # Variantes --------------------------------------------------------------------------------

    def documento_con_formato(self, documento: str) -> str:
        if self.rng.random() < 0.6:
            return f"{int(documento):,}".replace(",", ".")
        grupos = []
        while documento:
            grupos.insert(0, documento[-3:])
            documento = documento[:-3]
        return " ".join(grupos)

    def variante_nombre(self, nombre: str) -> str:
        partes = nombre.split()
        opciones = []
        if sin_tildes(nombre) != nombre:
            opciones += ["tildes", "tildes"]
        if len(partes) >= 2:
            opciones.append("abreviado")
        opciones.append("digitacion")
        tipo = self.rng.choice(opciones)
        if tipo == "tildes":
            return sin_tildes(nombre)
        if tipo == "abreviado":
            if len(partes) >= 3 and self.rng.random() < 0.5:
                return " ".join(partes[:-1])
            return " ".join([partes[0], partes[1][0] + "."] + partes[2:])
        largas = [i for i, p in enumerate(partes) if len(p) >= 4] or [0]
        i = self.rng.choice(largas)
        palabra = partes[i]
        j = self.rng.randint(1, max(1, len(palabra) - 2))
        if j + 1 < len(palabra) and palabra[j] != palabra[j + 1]:
            palabra = palabra[:j] + palabra[j + 1] + palabra[j] + palabra[j + 2:]
        else:
            palabra = palabra[:j] + palabra[j + 1:]
        partes[i] = palabra
        return " ".join(partes)

    def otra_fecha(self, texto: str, propio: str) -> str:
        d = datetime.strptime(texto, FORMATO_FECHA[propio]).date()
        otro = self.rng.choice([f for f in FORMATO_FECHA if f != propio])
        return d.strftime(FORMATO_FECHA[otro])

    def telefono(self) -> str:
        return "3" + self.rng.choice(["00", "01", "10", "11", "12", "13", "14", "15", "20", "21"]) + \
            f"{self.rng.randint(0, 9_999_999):07d}"

    # Aplicación por registro ------------------------------------------------------------------

    def _e4(self, fuente, objeto, reg, rutas, clave, nulo):
        campo = self.rng.choice(rutas.obligatorios)
        antes = leer(reg, campo)
        if vacio(antes):
            return
        if fuente == "mongo" and self.rng.random() < 0.5:
            escribir(reg, campo, None, borrar=True)
            despues = "(campo ausente)"
        else:
            escribir(reg, campo, nulo)
            despues = nulo
        self.anotar(fuente, objeto, clave, campo, "E4", antes, despues)

    def _e1(self, fuente, objeto, reg, rutas, clave):
        antes = leer(reg, rutas.documento)
        if vacio(antes):
            return
        despues = self.documento_con_formato(antes)
        escribir(reg, rutas.documento, despues)
        self.anotar(fuente, objeto, clave, rutas.documento, "E1", antes, despues)

    def _e2(self, fuente, objeto, reg, rutas, clave):
        campo = self.rng.choice(rutas.nombre)
        antes = leer(reg, campo)
        if vacio(antes):
            return
        despues = self.variante_nombre(antes)
        if despues != antes:
            escribir(reg, campo, despues)
            self.anotar(fuente, objeto, clave, campo, "E2", antes, despues)

    def _e5(self, fuente, objeto, reg, rutas, clave, propio):
        antes = leer(reg, rutas.fecha)
        if vacio(antes):
            return
        despues = self.otra_fecha(antes, propio)
        escribir(reg, rutas.fecha, despues)
        self.anotar(fuente, objeto, clave, rutas.fecha, "E5", antes, despues)

    def _e8(self, fuente, objeto, reg, rutas, clave):
        if self.rng.random() < 0.5:
            antes = leer(reg, rutas.barrio)
            sede = SEDE_DE_BARRIO.get(antes, "Sur")
            despues = self.rng.choice([b for b, _, _ in cat.BARRIOS[sede] if b != antes])
            escribir(reg, rutas.barrio, despues)
            self.anotar(fuente, objeto, clave, rutas.barrio, "E8", antes, despues)
        else:
            antes = leer(reg, rutas.telefono)
            despues = self.telefono()
            escribir(reg, rutas.telefono, despues)
            self.anotar(fuente, objeto, clave, rutas.telefono, "E8", antes, despues)

    def _e10(self, fuente, objeto, reg, rutas, clave):
        """La talla se anota en metros (1.62 en lugar de 162) o la duración con un cero de más."""
        antes = leer(reg, rutas.medida)
        if antes is None:
            return
        despues = round(antes / 100, 2) if "talla" in rutas.medida else antes * 10
        escribir(reg, rutas.medida, despues)
        self.anotar(fuente, objeto, clave, rutas.medida, "E10", antes, despues)

    def heredar(self, original: str, copia: str):
        """La copia de un registro repite sus errores: se anotan también para la copia."""
        for entrada in [e for e in self.registro if e["registro"] == original and e["error"] != "E3"]:
            self.registro.append(dict(entrada, registro=copia))

    def _e9(self, fuente, objeto, reg, rutas, clave, negativo):
        antes = leer(reg, rutas.autoriza)
        if self.rng.random() < 0.7:
            escribir(reg, rutas.autoriza, negativo)
            despues = negativo
        elif fuente == "mongo":
            escribir(reg, rutas.autoriza, None, borrar=True)
            despues = "(campo ausente)"
        else:
            nulo = None if fuente == "postgres" else ""
            escribir(reg, rutas.autoriza, nulo)
            despues = nulo
        self.anotar(fuente, objeto, clave, rutas.autoriza, "E9", antes, despues)

    # Fuentes ----------------------------------------------------------------------------------

    def postgres(self, tablas: dict[str, list[dict]]) -> dict[str, list[dict]]:
        tablas = copy.deepcopy(tablas)
        benef = tablas["beneficiarios"]
        rutas = RUTAS[("beneficiarios", None)]
        n = len(benef)
        clave = lambda r: f"beneficiarios:{r['beneficiario_id']}"  # noqa: E731
        for i in self.elegir(n, TASAS["E4"]["postgres"]):
            self._e4("postgres", "beneficiarios", benef[i], rutas, clave(benef[i]), None)
        for i in self.elegir_donde(benef, TASAS["E1"]["postgres"], lambda r: not vacio(r["documento"])):
            self._e1("postgres", "beneficiarios", benef[i], rutas, clave(benef[i]))
        for i in self.elegir_donde(benef, TASAS["E2"]["postgres"], lambda r: not vacio(r["nombres"])):
            self._e2("postgres", "beneficiarios", benef[i], rutas, clave(benef[i]))
        for i in self.elegir(n, TASAS["E9"]["postgres"]):
            self._e9("postgres", "beneficiarios", benef[i], rutas, clave(benef[i]), False)

        hogares = tablas["hogares"]
        for i in self.elegir(len(hogares), TASAS["E4"]["postgres"]):
            h = hogares[i]
            campo = self.rng.choice(["barrio", "direccion"])
            self.anotar("postgres", "hogares", f"hogares:{h['hogar_id']}", campo, "E4", h[campo], None)
            h[campo] = None

        # Duplicados: la persona vuelve a inscribirse y alguien crea un registro nuevo en lugar de buscarla.
        siguiente = max(b["beneficiario_id"] for b in benef) + 1
        inscripciones = tablas["inscripciones"]
        for i in self.elegir(n, TASAS["E3"]["postgres"]):
            original = benef[i]
            clave_original, clave_copia = f"beneficiarios:{original['beneficiario_id']}", f"beneficiarios:{siguiente}"
            copia = dict(original, beneficiario_id=siguiente)
            self.heredar(clave_original, clave_copia)
            if self.rng.random() < 0.5 and not vacio(copia["documento"]) and copia["documento"].isdigit():
                antes = copia["documento"]
                copia["documento"] = self.documento_con_formato(antes)
                self.anotar("postgres", "beneficiarios", clave_copia, "documento", "E1", antes, copia["documento"])
            if self.rng.random() < 0.4 and not vacio(copia["nombres"]):
                antes = copia["nombres"]
                copia["nombres"] = self.variante_nombre(antes)
                if copia["nombres"] != antes:
                    self.anotar("postgres", "beneficiarios", clave_copia, "nombres", "E2", antes, copia["nombres"])
            if self.rng.random() < 0.3:
                copia["telefono"] = self.telefono()
            nueva = min(original["fecha_registro"] + timedelta(days=self.rng.randint(30, 200)),
                        self.corte - timedelta(days=10))
            copia["fecha_registro"] = copia["fecha_autorizacion"] = nueva
            benef.append(copia)
            self.anotar("postgres", "beneficiarios", clave_copia, "beneficiario_id", "E3", clave_original, clave_copia)
            propias = [x for x in inscripciones if x["beneficiario_id"] == original["beneficiario_id"]]
            if len(propias) >= 2:
                movida = propias[-1]
                self.anotar("postgres", "inscripciones", f"inscripciones:{movida['inscripcion_id']}",
                            "beneficiario_id", "E3", movida["beneficiario_id"], siguiente)
                movida["beneficiario_id"] = siguiente
            siguiente += 1
        return tablas

    def mongo(self, colecciones: dict[str, list[dict]]) -> dict[str, list[dict]]:
        colecciones = copy.deepcopy(colecciones)
        for nombre, docs in colecciones.items():
            n = len(docs)
            rutas = lambda d: RUTAS[(nombre, d["version"])]  # noqa: E731
            for i in self.elegir(n, TASAS["E4"]["mongo"]):
                self._e4("mongo", nombre, docs[i], rutas(docs[i]), docs[i]["_id"], "")
            for i in self.elegir_donde(docs, TASAS["E1"]["mongo"], lambda d: not vacio(leer(d, rutas(d).documento))):
                self._e1("mongo", nombre, docs[i], rutas(docs[i]), docs[i]["_id"])
            for i in self.elegir_donde(docs, TASAS["E2"]["mongo"], lambda d: not vacio(leer(d, rutas(d).nombre[0]))):
                self._e2("mongo", nombre, docs[i], rutas(docs[i]), docs[i]["_id"])
            for i in self.elegir_donde(docs, TASAS["E5"]["mongo"], lambda d: not vacio(leer(d, rutas(d).fecha))):
                self._e5("mongo", nombre, docs[i], rutas(docs[i]), docs[i]["_id"],
                         FECHA_PROPIA[("mongo", docs[i]["version"])])
            if nombre == "visitas_domiciliarias":
                for i in self.elegir(n, TASAS["E8"]["mongo"]):
                    self._e8("mongo", nombre, docs[i], rutas(docs[i]), docs[i]["_id"])
            for i in self.elegir(n, TASAS["E9"]["mongo"]):
                self._e9("mongo", nombre, docs[i], rutas(docs[i]), docs[i]["_id"], False)
            for i in self.elegir(n, TASAS["E10"]["mongo"]):
                self._e10("mongo", nombre, docs[i], rutas(docs[i]), docs[i]["_id"])
            versiones = {v: sum(1 for d in docs if d["version"] == v) for v in (1, 2)}
            self.anotar("mongo", nombre, None, "version", "E7", None,
                        f"v1={versiones[1]}; v2={versiones[2]}")
            # Reenvío del mismo formulario: la aplicación crea otro documento con el mismo contenido.
            elegidos = set(self.elegir(n, TASAS["E3"]["mongo"]))
            resultado = []
            for i, d in enumerate(docs):
                resultado.append(d)
                if i in elegidos:
                    copia = copy.deepcopy(d)
                    copia["_id"] = self.uid()
                    if "enviado_en" in copia:
                        enviado = datetime.strptime(copia["enviado_en"][:16], "%Y-%m-%dT%H:%M")
                        copia["enviado_en"] = (enviado + timedelta(minutes=self.rng.randint(1, 20))).strftime(
                            "%Y-%m-%dT%H:%M:00-05:00")
                    resultado.append(copia)
                    self.heredar(d["_id"], copia["_id"])
                    self.anotar("mongo", nombre, copia["_id"], "_id", "E3", d["_id"], copia["_id"])
            colecciones[nombre] = resultado
        return colecciones

    def csv(self, archivos: dict[str, list[dict]]) -> dict[str, list[dict]]:
        archivos = copy.deepcopy(archivos)
        negativos = {"asistencia_norte.csv": "NO", "asistencia_sur.csv": "N"}
        for nombre, filas in archivos.items():
            rutas = RUTAS[(nombre, None)]
            n = len(filas)
            for i in self.elegir(n, TASAS["E4"]["csv"]):
                self._e4("csv", nombre, filas[i], rutas, filas[i]["_uid"], "")
            for i in self.elegir_donde(filas, TASAS["E1"]["csv"], lambda f: not vacio(f[rutas.documento])):
                self._e1("csv", nombre, filas[i], rutas, filas[i]["_uid"])
            for i in self.elegir_donde(filas, TASAS["E2"]["csv"], lambda f: not vacio(f[rutas.nombre[0]])):
                self._e2("csv", nombre, filas[i], rutas, filas[i]["_uid"])
            for i in self.elegir_donde(filas, TASAS["E5"]["csv"], lambda f: not vacio(f[rutas.fecha])):
                self._e5("csv", nombre, filas[i], rutas, filas[i]["_uid"], FECHA_PROPIA[("csv", nombre)])
            for i in self.elegir(n, TASAS["E9"]["csv"]):
                self._e9("csv", nombre, filas[i], rutas, filas[i]["_uid"], negativos[nombre])
            self.anotar("csv", nombre, None, "encabezado", "E6", None, "|".join(ENCABEZADOS[nombre]))
            # Doble digitación: la misma fila aparece dos veces seguidas en la planilla.
            elegidos = set(self.elegir(n, TASAS["E3"]["csv"]))
            resultado = []
            for i, f in enumerate(filas):
                resultado.append(f)
                if i in elegidos:
                    copia = dict(f, _uid=f["_uid"] + "#copia")
                    resultado.append(copia)
                    self.heredar(f["_uid"], copia["_uid"])
                    self.anotar("csv", nombre, copia["_uid"], "fila", "E3", f["_uid"], copia["_uid"])
            archivos[nombre] = resultado
        return archivos
