"""Construye el mundo correcto: lo que la Fundación habría registrado si no hubiera errores.

Este mundo es la copia de referencia contra la que se mide la exactitud.
"""
import random
import uuid
from datetime import date, datetime, timedelta

from faker import Faker

from . import catalogos as cat
from .parametros import Parametros

PROGRAMAS = {p[1]: p for p in cat.PROGRAMAS}


def edad(nacimiento: date, referencia: date) -> int:
    return referencia.year - nacimiento.year - ((referencia.month, referencia.day) < (nacimiento.month, nacimiento.day))


def dia_habil(d: date, hacia_atras: bool = False) -> date:
    paso = timedelta(days=-1 if hacia_atras else 1)
    while d.weekday() >= 5 or d in cat.FESTIVOS:
        d += paso
    return d


def cumple(nacimiento: date, anios: int) -> date:
    try:
        return nacimiento.replace(year=nacimiento.year + anios)
    except ValueError:
        return date(nacimiento.year + anios, 3, 1)


class Mundo:
    def __init__(self, p: Parametros):
        self.p = p
        self.rng = random.Random(p.semilla)
        self.fk = Faker("es_CO")
        self.fk.seed_instance(p.semilla)
        self._documentos: set[str] = set()
        self._telefonos: set[str] = set()
        self.programas: list[dict] = []
        self.promotores: list[dict] = []
        self.hogares: list[dict] = []
        self.beneficiarios: list[dict] = []
        self.inscripciones: list[dict] = []
        self.visitas: list[dict] = []
        self.tamizajes: list[dict] = []
        self.asistencias: list[dict] = []
        self.externos: list[dict] = []

    # Utilidades -----------------------------------------------------------------------------

    def uid(self) -> str:
        return str(uuid.UUID(int=self.rng.getrandbits(128), version=4))

    def fecha_entre(self, a: date, b: date) -> date:
        return a if b <= a else a + timedelta(days=self.rng.randint(0, (b - a).days))

    def documento(self, tipo: str, nacimiento: date) -> str:
        r = self.rng
        while True:
            if tipo == "CC" and nacimiento.year >= 1985:
                numero = "10" + f"{r.randint(0, 99_999_999):08d}"
            elif tipo == "CC":
                numero = r.choice(cat.PREFIJOS_CC_ANTIGUA) + f"{r.randint(0, 999_999):06d}"
            elif tipo == "TI":
                numero = r.choice(["10", "11"]) + f"{r.randint(0, 99_999_999):08d}"
            elif tipo == "RC":
                numero = r.choice(["11", "12"]) + f"{r.randint(0, 99_999_999):08d}"
            elif tipo == "PPT":
                numero = str(r.randint(1_000_000, 9_999_999))
            else:
                numero = str(r.randint(100_000, 999_999))
            if numero not in self._documentos:
                self._documentos.add(numero)
                return numero

    def telefono(self) -> str:
        while True:
            numero = "3" + self.rng.choice(["00", "01", "02", "04", "05", "10", "11", "12", "13", "14",
                                            "15", "16", "17", "18", "19", "20", "21", "50"]) + f"{self.rng.randint(0, 9_999_999):07d}"
            if numero not in self._telefonos:
                self._telefonos.add(numero)
                return numero

    def nombres(self, sexo: str) -> str:
        crear = self.fk.first_name_female if sexo == "F" else self.fk.first_name_male
        nombre = crear()
        if self.rng.random() < 0.55:
            segundo = crear()
            if segundo != nombre:
                nombre = f"{nombre} {segundo}"
        return nombre

    def nacimiento(self, anios: int) -> date:
        corte = self.p.fecha_corte
        base = date(corte.year - anios, corte.month, min(corte.day, 28))
        # Un bebé tiene al menos 75 días al corte, para que alcance a registrarse después de nacer.
        return base - timedelta(days=self.rng.randint(75 if anios == 0 else 1, 360))

    # Construcción ---------------------------------------------------------------------------

    def construir(self) -> "Mundo":
        self._programas_y_promotores()
        self._hogares_y_beneficiarios()
        self._inscripciones()
        self._visitas()
        self._tamizajes()
        self._asistencias()
        return self

    def _programas_y_promotores(self):
        for pid, codigo, nombre, linea, emin, emax, _ in cat.PROGRAMAS:
            self.programas.append(dict(programa_id=pid, codigo=codigo, nombre=nombre, linea=linea,
                                       edad_minima=emin, edad_maxima=emax))
        for i in range(12):
            sexo = self.rng.choice("FM")
            self.promotores.append(dict(
                promotor_id=i + 1, codigo=f"P{i + 1:02d}", nombres=self.nombres(sexo),
                apellidos=f"{self.fk.last_name()} {self.fk.last_name()}", sede="Norte" if i < 6 else "Sur",
                fecha_ingreso=self.fecha_entre(date(2023, 1, 9), date(2025, 12, 15))))

    def _hogares_y_beneficiarios(self):
        r, corte = self.rng, self.p.fecha_corte
        while len(self.beneficiarios) < self.p.beneficiarios:
            sede = r.choices(["Norte", "Sur"], weights=[45, 55])[0]
            barrio, municipio, zona = r.choice(cat.BARRIOS[sede])
            hogar_id = len(self.hogares) + 1
            registro = self.fecha_entre(date(2025, 2, 3), corte - timedelta(days=60))
            if zona == "rural":
                direccion = f"Vereda {barrio}, finca {self.fk.last_name()}"
            else:
                direccion = self.fk.street_address()
            hogar = dict(
                hogar_id=hogar_id, direccion=direccion, barrio=barrio, municipio_codigo=municipio, zona=zona,
                estrato=1 if zona == "rural" else r.choices([1, 2, 3], weights=[45, 40, 15])[0],
                tipo_vivienda=r.choices(cat.TIPOS_VIVIENDA, weights=[50, 25, 18, 7])[0], sede=sede,
                promotor_id=r.choice([p["promotor_id"] for p in self.promotores if p["sede"] == sede]),
                fecha_registro=registro)
            self.hogares.append(hogar)

            migrante = r.random() < 0.08
            tamanio = r.choices([1, 2, 3, 4, 5, 6], weights=[8, 20, 28, 24, 13, 7])[0]
            edad_jefe = r.randint(20, 70)
            edades = [edad_jefe]
            if tamanio >= 2 and r.random() < 0.7:
                edades.append(max(18, min(80, edad_jefe + r.randint(-8, 8))))
            while len(edades) < tamanio:
                if r.random() < 0.8 and edad_jefe >= 18:
                    edades.append(r.randint(0, max(0, min(17, edad_jefe - 16))))
                else:
                    edades.append(r.randint(60, 88))

            apellido_hogar = self.fk.last_name()
            representante = None
            for orden, anios in enumerate(edades):
                if len(self.beneficiarios) >= self.p.beneficiarios:
                    break
                sexo = "F" if (orden == 0 and r.random() < 0.65) else r.choice("FM")
                nacimiento = self.nacimiento(anios)
                menor = edad(nacimiento, corte) < 18
                if migrante:
                    tipo = "CE" if r.random() < 0.2 and not menor else "PPT"
                elif edad(nacimiento, corte) < 7:
                    tipo = "RC"
                elif menor:
                    tipo = "TI"
                else:
                    tipo = "CC"
                apellidos = (f"{apellido_hogar} {self.fk.last_name()}" if menor or orden == 0
                             else f"{self.fk.last_name()} {self.fk.last_name()}")
                registro_persona = min(registro + timedelta(days=r.choice([0, 0, 0, r.randint(1, 90)])),
                                       corte - timedelta(days=30))
                # Quien nació después de que se registró su hogar se registra unas semanas después de nacer.
                registro_persona = max(registro_persona, nacimiento + timedelta(days=r.randint(15, 45)))
                beneficiario = dict(
                    beneficiario_id=len(self.beneficiarios) + 1, hogar_id=hogar_id, tipo_documento=tipo,
                    documento=self.documento(tipo, nacimiento), nombres=self.nombres(sexo), apellidos=apellidos,
                    fecha_nacimiento=nacimiento, sexo=sexo,
                    telefono=representante["telefono"] if menor and representante else self.telefono(),
                    es_menor_de_edad=menor,
                    representante_id=representante["beneficiario_id"] if menor and representante else None,
                    autoriza_tratamiento=True, autoriza_datos_sensibles=True,
                    fecha_autorizacion=registro_persona,
                    medio_autorizacion=r.choices(["formulario físico", "formulario digital"], weights=[60, 40])[0],
                    fecha_registro=registro_persona)
                self.beneficiarios.append(beneficiario)
                if representante is None and not menor:
                    representante = beneficiario

    def _inscripciones(self):
        r, corte = self.rng, self.p.fecha_corte
        hogares_con_menores = {b["hogar_id"] for b in self.beneficiarios if b["es_menor_de_edad"]}
        for b in self.beneficiarios:
            inscripcion = self.fecha_entre(b["fecha_registro"], min(b["fecha_registro"] + timedelta(days=30),
                                                                    corte - timedelta(days=20)))
            anios = edad(b["fecha_nacimiento"], inscripcion)
            codigos = []
            if anios <= 5:
                if r.random() < 0.9:
                    codigos.append("INF01")
                if r.random() < 0.4:
                    codigos.append("SAL01")
            elif anios <= 15:
                codigos.append("SAL01")
            elif anios <= 17:
                codigos.append("SAL01")
                if r.random() < 0.3:
                    codigos.append("FOR01")
            elif anios <= 59:
                if r.random() < 0.5:
                    codigos.append("SAL01")
                if r.random() < 0.35:
                    codigos.append("FOR01")
                if b["hogar_id"] in hogares_con_menores and r.random() < 0.45:
                    codigos.append("FAM01")
            else:
                if r.random() < 0.8:
                    codigos.append("MAY01")
                if r.random() < 0.45:
                    codigos.append("SAL01")
            if not codigos:
                codigos.append("SAL01")
            for codigo in codigos:
                estado = r.choices(["activa", "finalizada", "retirada"], weights=[85, 8, 7])[0]
                retiro = None
                if estado != "activa":
                    if inscripcion + timedelta(days=60) < corte - timedelta(days=5):
                        retiro = self.fecha_entre(inscripcion + timedelta(days=60), corte - timedelta(days=5))
                    else:
                        estado = "activa"
                self.inscripciones.append(dict(
                    inscripcion_id=len(self.inscripciones) + 1, beneficiario_id=b["beneficiario_id"],
                    programa_id=PROGRAMAS[codigo][0], fecha_inscripcion=inscripcion, estado=estado,
                    fecha_retiro=retiro))

    def _visitas(self):
        r, corte = self.rng, self.p.fecha_corte
        por_id = {b["beneficiario_id"]: b for b in self.beneficiarios}
        hogares = {h["hogar_id"]: h for h in self.hogares}
        programas = {p["programa_id"]: p for p in self.programas}
        # Uno de cada siete beneficiarios recibe visitas con mucha menos frecuencia: son los casos
        # que el indicador de seguimiento pendiente debe encontrar.
        atencion = {b["beneficiario_id"]: (3.0 if r.random() < 0.15 else 1.0) for b in self.beneficiarios}
        ocupadas: set[tuple[int, date]] = set()
        for ins in self.inscripciones:
            programa = programas[ins["programa_id"]]
            intervalo = PROGRAMAS[programa["codigo"]][6]
            if intervalo is None:
                continue
            b = por_id[ins["beneficiario_id"]]
            hogar = hogares[b["hogar_id"]]
            inicio = max(ins["fecha_inscripcion"], cat.INICIO_PERIODO)
            fin = min(ins["fecha_retiro"] or corte, corte)
            media = intervalo * atencion[b["beneficiario_id"]]
            d = inicio + timedelta(days=r.randint(0, int(media * 0.5)))
            primera = ins["fecha_inscripcion"] >= cat.INICIO_PERIODO
            while True:
                d = dia_habil(d)
                if d > fin:
                    break
                if (b["beneficiario_id"], d) not in ocupadas:
                    self._agregar_visita(b, hogar, programa, d, "ingreso" if primera else "seguimiento")
                    ocupadas.add((b["beneficiario_id"], d))
                    primera = False
                d += timedelta(days=max(7, int(r.gauss(media, media * 0.25))))
            if ins["fecha_retiro"] and ins["fecha_retiro"] >= cat.INICIO_PERIODO:
                # La visita de cierre se hace el último día hábil antes del retiro, nunca después.
                d = dia_habil(ins["fecha_retiro"], hacia_atras=True)
                if inicio <= d <= corte and (b["beneficiario_id"], d) not in ocupadas:
                    self._agregar_visita(b, hogar, programa, d, "cierre")
                    ocupadas.add((b["beneficiario_id"], d))
        self.visitas.sort(key=lambda v: (v["fecha"], v["enviado_en"]))

    def _agregar_visita(self, b: dict, hogar: dict, programa: dict, fecha: date, motivo: str):
        r = self.rng
        promotores_sede = [p["codigo"] for p in self.promotores if p["sede"] == hogar["sede"]]
        propio = next(p["codigo"] for p in self.promotores if p["promotor_id"] == hogar["promotor_id"])
        observacion = r.choice(cat.OBSERVACIONES)
        if r.random() < 0.02:
            observacion = cat.OBSERVACION_CON_TELEFONO.format(telefono=b["telefono"])
        self.visitas.append(dict(
            uid=self.uid(), beneficiario_id=b["beneficiario_id"], documento=b["documento"],
            nombre=f"{b['nombres']} {b['apellidos']}", promotor=propio if r.random() < 0.9 else r.choice(promotores_sede),
            programa_codigo=programa["codigo"], programa_nombre=programa["nombre"], fecha=fecha,
            barrio=hogar["barrio"], municipio=hogar["municipio_codigo"], telefono=b["telefono"],
            duracion=r.randint(30, 90) if programa["codigo"] == "INF01" else r.randint(20, 75),
            motivo=motivo, observaciones=observacion, autoriza=b["autoriza_tratamiento"],
            enviado_en=datetime(fecha.year, fecha.month, fecha.day, r.randint(8, 17), r.randint(0, 59))))

    def _tamizajes(self):
        r, corte = self.rng, self.p.fecha_corte
        programas = {p["programa_id"]: p["codigo"] for p in self.programas}
        por_id = {b["beneficiario_id"]: b for b in self.beneficiarios}
        hogares = {h["hogar_id"]: h for h in self.hogares}
        visitas_por_persona: dict[int, list[dict]] = {}
        for v in self.visitas:
            visitas_por_persona.setdefault(v["beneficiario_id"], []).append(v)
        ya_tamizados: set[int] = set()
        for ins in self.inscripciones:
            if programas[ins["programa_id"]] not in ("SAL01", "MAY01"):
                continue
            b = por_id[ins["beneficiario_id"]]
            if b["beneficiario_id"] in ya_tamizados or edad(b["fecha_nacimiento"], corte) < 18:
                continue
            ya_tamizados.add(b["beneficiario_id"])
            # La edad se cuenta en la fecha del tamizaje: quien cumplió 18 en el año solo se tamiza desde ese día.
            inicio = max(ins["fecha_inscripcion"], cat.INICIO_PERIODO, cumple(b["fecha_nacimiento"], 18))
            fin = min(ins["fecha_retiro"] or corte, corte)
            if fin <= inicio:
                continue
            fechas: set[date] = set()
            for _ in range(r.choice([1, 1, 2, 2, 3])):
                propias = [v for v in visitas_por_persona.get(b["beneficiario_id"], []) if inicio <= v["fecha"] <= fin]
                if propias and r.random() < 0.7:
                    visita = r.choice(propias)
                    fecha = visita["fecha"]
                    if visita["motivo"] == "seguimiento":
                        visita["motivo"] = "tamizaje"
                else:
                    fecha = dia_habil(self.fecha_entre(inicio, fin))
                    if fecha > fin:
                        continue
                if fecha in fechas:
                    continue
                fechas.add(fecha)
                self.tamizajes.append(self._medicion(b, hogares[b["hogar_id"]], fecha))
        self.tamizajes.sort(key=lambda t: (t["fecha"], t["enviado_en"]))

    def _medicion(self, b: dict, hogar: dict, fecha: date) -> dict:
        r = self.rng
        anios = edad(b["fecha_nacimiento"], fecha)
        talla = min(195, max(140, round(r.gauss(157, 6.5) if b["sexo"] == "F" else r.gauss(170, 7))))
        imc_objetivo = min(44.0, max(16.5, r.gauss(26.8, 4.6)))
        peso = round(imc_objetivo * (talla / 100) ** 2, 1)
        imc = round(peso / (talla / 100) ** 2, 1)
        sistolica = int(min(200, max(90, r.gauss(118 + 0.45 * (anios - 40), 14))))
        diastolica = int(min(120, max(55, r.gauss(76 + 0.15 * (anios - 40), 9))))
        if sistolica >= 160 or diastolica >= 100:
            resultado = "remision"
        elif sistolica >= 130 or diastolica >= 85 or imc >= 30 or imc < 18.5:
            resultado = "alerta"
        else:
            resultado = "normal"
        promotor = next(p["codigo"] for p in self.promotores if p["promotor_id"] == hogar["promotor_id"])
        return dict(uid=self.uid(), beneficiario_id=b["beneficiario_id"], documento=b["documento"],
                    nombre=f"{b['nombres']} {b['apellidos']}", promotor=promotor, fecha=fecha, peso=peso,
                    talla=talla, imc=imc, sistolica=sistolica, diastolica=diastolica, resultado=resultado,
                    autoriza=b["autoriza_datos_sensibles"],
                    enviado_en=datetime(fecha.year, fecha.month, fecha.day, r.randint(8, 17), r.randint(0, 59)))

    def _asistencias(self):
        r, corte = self.rng, self.p.fecha_corte
        por_id = {b["beneficiario_id"]: b for b in self.beneficiarios}
        sede_de = {h["hogar_id"]: h["sede"] for h in self.hogares}
        codigo_de = {p["programa_id"]: p["codigo"] for p in self.programas}
        compromiso = {b["beneficiario_id"]: r.betavariate(1.2, 4) for b in self.beneficiarios}
        for codigo_taller, nombre_taller, programa, dia_semana in cat.TALLERES:
            for sede in ("Norte", "Sur"):
                d = date(2026, 2, 2)
                while d.weekday() != dia_semana:
                    d += timedelta(days=1)
                while d <= corte:
                    if d in cat.FESTIVOS:
                        d += timedelta(days=14)
                        continue
                    vistos: set[int] = set()
                    for ins in self.inscripciones:
                        if codigo_de[ins["programa_id"]] != programa or ins["fecha_inscripcion"] > d:
                            continue
                        if ins["fecha_retiro"] and ins["fecha_retiro"] < d:
                            continue
                        b = por_id[ins["beneficiario_id"]]
                        if sede_de[b["hogar_id"]] != sede:
                            continue
                        if programa == "INF01":
                            # A pautas de crianza asiste el representante del niño inscrito.
                            if not b["representante_id"]:
                                continue
                            b = por_id[b["representante_id"]]
                        elif programa == "SAL01" and edad(b["fecha_nacimiento"], d) < 12:
                            continue
                        if b["beneficiario_id"] in vistos or r.random() >= compromiso[b["beneficiario_id"]]:
                            continue
                        vistos.add(b["beneficiario_id"])
                        self.asistencias.append(dict(
                            uid=self.uid(), sede=sede, fecha=d, taller_codigo=codigo_taller, taller_nombre=nombre_taller,
                            documento=b["documento"], nombre=f"{b['nombres']} {b['apellidos']}",
                            autoriza=b["autoriza_tratamiento"], beneficiario_id=b["beneficiario_id"]))
                    # Personas de la comunidad que asisten sin estar inscritas: no son errores de captura.
                    # Son unas cuatro por cada cien asistentes inscritos.
                    for _ in range(sum(1 for _ in vistos if r.random() < 0.04)):
                        sexo = r.choice("FM")
                        externo = dict(documento=self.documento("CC", self.nacimiento(r.randint(18, 70))),
                                       nombre=f"{self.nombres(sexo)} {self.fk.last_name()} {self.fk.last_name()}")
                        self.externos.append(externo)
                        self.asistencias.append(dict(
                            uid=self.uid(), sede=sede, fecha=d, taller_codigo=codigo_taller, taller_nombre=nombre_taller,
                            documento=externo["documento"], nombre=externo["nombre"], autoriza=True, beneficiario_id=None))
                    d += timedelta(days=14)
        self.asistencias.sort(key=lambda a: (a["sede"], a["fecha"], a["taller_codigo"], a["nombre"]))
