import argparse
import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import pyterrier as pt
from ir_measures import AP

from lib.ColeccionPrueba import ColeccionPrueba
from lib.Evaluacion import CURVA_PR, Evaluacion

# Un color y un marcador fijos por sistema, en el orden en que se pasan las corridas,
# así cada sistema se ve igual en los dos gráficos.
COLORES = [
    "#257de0",
    "#f47230",
    "#00b894",
    "#f2a600",
    "#ee7fac",
    "#008a17",
    "#6a4ce2",
    "#ec4647",
]
MARCADORES = ["o", "s", "^", "D", "v", "P", "X", "*"]
TINTA_SECUNDARIA = "#666666"
GRILLA = "#e7e7e7"
EJE = "#c2c2c2"
# diferencias de AP más chicas que esto cuentan como empate
TOLERANCIA = 1e-9


def estilo(ax):
    """Grilla y ejes discretos, para que se lean los datos y no el marco."""
    ax.grid(True, color=GRILLA, linewidth=0.8)
    ax.set_axisbelow(True)
    for lado in ["top", "right"]:
        ax.spines[lado].set_visible(False)
    for lado in ["left", "bottom"]:
        ax.spines[lado].set_color(EJE)
    ax.tick_params(colors=TINTA_SECUNDARIA)


def main():
    parser = argparse.ArgumentParser(
        description="Curvas de precisión y exhaustividad y diferencias de AP por consulta contra la base."
    )
    parser.add_argument(
        "--corridas", nargs="+", required=True, help="nombre=archivo.run"
    )
    parser.add_argument("--base", default="BM25", help="Nombre de la corrida de base.")
    parser.add_argument("--coleccion", default="datos/coleccion")
    parser.add_argument(
        "--particion", default="desarrollo", choices=["desarrollo", "prueba"]
    )
    parser.add_argument(
        "--salida", required=True, help="Prefijo para los gráficos y las tablas."
    )
    args = parser.parse_args()

    if len(args.corridas) > len(COLORES):
        parser.error(f"se pueden graficar hasta {len(COLORES)} corridas")

    consultas = [
        c
        for c in ColeccionPrueba.cargar_consultas(args.coleccion)
        if c["particion"] == args.particion
    ]
    evaluacion = Evaluacion(f"{args.coleccion}/qrels.txt", consultas)

    niveles = [str(m) for m in CURVA_PR]
    exhaustividad = [float(n.split("@")[1]) for n in niveles]
    curvas, ap = {}, {}
    for item in args.corridas:
        nombre, ruta = item.split("=", 1)
        detalle = evaluacion.por_consulta(pt.io.read_results(ruta), CURVA_PR + [AP])
        curvas[nombre] = detalle[niveles].mean()
        ap[nombre] = detalle["AP"]
    if args.base not in ap:
        parser.error(f"no hay ninguna corrida llamada {args.base}")
    nombres = list(curvas)

    # Curvas de precisión interpolada en los 11 niveles de exhaustividad
    tabla = pd.DataFrame(curvas).T
    tabla.columns = [f"{r:.1f}" for r in exhaustividad]
    tabla.index.name = "sistema"
    tabla.to_csv(f"{args.salida}-curvas-pr.tsv", sep="\t")
    print(tabla.round(4).to_string())

    plt.figure(figsize=(10, 6))
    ax = plt.gca()
    for i, nombre in enumerate(nombres):
        ax.plot(
            exhaustividad,
            curvas[nombre].values,
            label=nombre,
            color=COLORES[i],
            marker=MARCADORES[i],
            linewidth=1.5,
            markersize=6,
        )
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xlabel("Exhaustividad")
    ax.set_ylabel("Precisión interpolada")
    ax.set_title(
        f"Curvas de precisión y exhaustividad (partición de {args.particion}, "
        f"{len(consultas)} consultas)"
    )
    estilo(ax)
    ax.legend(frameon=False)
    plt.tight_layout()
    archivo = f"{args.salida}-curvas-pr.png"
    plt.savefig(archivo, dpi=150)
    plt.close()
    print(f"[INFO] Gráfico guardado en {archivo}")

    # Diferencia de AP por consulta contra la base, de mayor a menor
    otros = [n for n in nombres if n != args.base]
    columnas = min(3, len(otros))
    filas = math.ceil(len(otros) / columnas)
    fig, ejes = plt.subplots(
        filas, columnas, figsize=(12, 3.5 * filas), sharey=True, squeeze=False
    )
    conteos = []
    for k, nombre in enumerate(otros):
        ax = ejes[k // columnas][k % columnas]
        dif = (ap[nombre] - ap[args.base]).sort_values(ascending=False)
        mejor = int((dif > TOLERANCIA).sum())
        peor = int((dif < -TOLERANCIA).sum())
        igual = len(dif) - mejor - peor
        conteos.append(
            {"sistema": nombre, "mejora": mejor, "empata": igual, "empeora": peor}
        )
        ax.fill_between(
            range(len(dif)),
            dif.values,
            0,
            step="mid",
            color=COLORES[nombres.index(nombre)],
            linewidth=0,
        )
        ax.axhline(0, color=EJE, linewidth=0.8)
        ax.set_xlim(0, len(dif))
        ax.set_ylim(-1, 1)
        ax.set_title(
            f"{nombre}: mejora {mejor}, empata {igual}, empeora {peor}", fontsize=10
        )
        estilo(ax)
    for k in range(len(otros), filas * columnas):
        ejes[k // columnas][k % columnas].axis("off")
    fig.supxlabel("Consultas, ordenadas por la diferencia")
    fig.supylabel(f"AP del sistema - AP de {args.base}")
    fig.suptitle(
        f"Diferencia de AP por consulta contra {args.base} (partición de {args.particion})"
    )
    plt.tight_layout()
    archivo = f"{args.salida}-ap-por-consulta.png"
    plt.savefig(archivo, dpi=150)
    plt.close()
    print(f"[INFO] Gráfico guardado en {archivo}")

    conteos = pd.DataFrame(conteos)
    conteos.to_csv(f"{args.salida}-ap-por-consulta.tsv", sep="\t", index=False)
    print(conteos.to_string(index=False))


if __name__ == "__main__":
    main()
