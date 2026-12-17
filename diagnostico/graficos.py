"""Gráficos de la línea base. Sin título interno: en el informe el título va encima de la figura (APA 7)."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

COLORES = {"Beneficiarios": "#1f4e79", "Visitas": "#2e8b57", "Tamizajes": "#c0504d", "Asistencia": "#d4a017"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.dpi": 200})


def _linea_base(ruta: Path, filas: list[dict]):
    indicadores = ["Completitud", "Unicidad", "Validez", "Consistencia", "Exactitud"]
    conjuntos = list(COLORES)
    fig, ejes = plt.subplots(1, len(indicadores), figsize=(9, 2.9), sharey=True)
    for eje, indicador in zip(ejes, indicadores):
        datos = {f["conjunto"]: f for f in filas if f["indicador"] == indicador}
        valores = [datos[c]["valor"] or 0 for c in conjuntos]
        eje.barh(conjuntos, valores, color=[COLORES[c] for c in conjuntos], height=0.6)
        meta = datos[conjuntos[0]]["meta"]
        eje.axvline(meta, color="black", linestyle="--", linewidth=1)
        eje.set_xlim(0, 105)
        eje.set_title(f"{indicador}\n(meta {meta:.0f} %)", fontsize=9)
        for y, v in enumerate(valores):
            if v >= 12:
                eje.text(3, y, f"{v:.1f}".replace(".", ","), va="center", ha="left", color="white", fontsize=8,
                         fontweight="bold")
            else:
                eje.text(v + 2, y, f"{v:.1f}".replace(".", ","), va="center", ha="left", fontsize=8)
        eje.set_xticks([0, 50, 100])
        eje.invert_yaxis()
    fig.supxlabel("Porcentaje de registros o valores que cumplen", fontsize=9)
    fig.tight_layout()
    fig.savefig(ruta)
    plt.close(fig)


def _deteccion(ruta: Path, filas: list[dict]):
    totales: dict[str, list[int]] = {}
    for f in filas:
        if f["sembrados"]:
            t = totales.setdefault(f["error"], [0, 0])
            t[0] += f["sembrados"]
            t[1] += f["detectados"]
    errores = sorted(totales, key=lambda e: int(e[1:]))
    x = range(len(errores))
    fig, eje = plt.subplots(figsize=(7, 3))
    eje.bar([i - 0.2 for i in x], [totales[e][0] for e in errores], width=0.4, color="#9aa5b1", label="Sembrados")
    eje.bar([i + 0.2 for i in x], [totales[e][1] for e in errores], width=0.4, color="#1f4e79",
            label="Detectados por el perfilado")
    for i, e in zip(x, errores):
        porcentaje = 100 * totales[e][1] / totales[e][0]
        eje.text(i + 0.2, totales[e][1], f"{porcentaje:.0f} %", ha="center", va="bottom", fontsize=7)
    eje.set_xticks(list(x), errores)
    eje.set_ylabel("Registros")
    eje.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(ruta)
    plt.close(fig)


def _formatos(ruta: Path, filas: list[dict]):
    etiquetas = {"asistencia_norte.csv": "Asistencia Norte (CSV)", "asistencia_sur.csv": "Asistencia Sur (CSV)",
                 "v1": "formulario v1", "v2": "formulario v2"}
    grupos: dict[str, dict[str, int]] = {}
    for f in filas:
        nombre = f"{f['conjunto']} {etiquetas.get(f['variante'], f['variante'])}" \
            if f["conjunto"] != "Asistencia" else etiquetas[f["variante"]]
        grupos.setdefault(nombre, {})[f["formato"]] = f["registros"]
    formatos = ["dd/mm/aaaa", "aaaa-mm-dd", "mm-dd-aaaa", "vacía", "otro"]
    colores = ["#1f4e79", "#2e8b57", "#d4a017", "#9aa5b1", "#c0504d"]
    nombres = list(grupos)
    fig, eje = plt.subplots(figsize=(7, 2.8))
    izquierda = [0.0] * len(nombres)
    for formato, color in zip(formatos, colores):
        partes = [100 * grupos[n].get(formato, 0) / sum(grupos[n].values()) for n in nombres]
        if not any(partes):
            continue
        eje.barh(nombres, partes, left=izquierda, color=color, label=formato, height=0.6)
        izquierda = [a + b for a, b in zip(izquierda, partes)]
    eje.set_xlim(0, 100)
    eje.set_xlabel("Porcentaje de registros")
    eje.invert_yaxis()
    eje.legend(frameon=False, ncol=5, loc="upper center", bbox_to_anchor=(0.45, -0.25), fontsize=8)
    fig.tight_layout()
    fig.savefig(ruta)
    plt.close(fig)


def generar(carpeta: Path, linea_base: list[dict], deteccion: list[dict], formatos: list[dict]) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    _linea_base(carpeta / "linea_base.png", linea_base)
    _deteccion(carpeta / "deteccion_errores.png", deteccion)
    _formatos(carpeta / "formatos_fecha.png", formatos)
