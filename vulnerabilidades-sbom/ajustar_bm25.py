import argparse
import itertools
import os

import pandas as pd
import pyterrier as pt

from lib.ColeccionPrueba import ColeccionPrueba
from lib.Evaluacion import Evaluacion
from lib.IndiceLexico import IndiceLexico


def main():
    parser = argparse.ArgumentParser(
        description="Grilla de b y k1 de BM25 sobre la partición de desarrollo."
    )
    parser.add_argument("--coleccion", default="datos/coleccion")
    parser.add_argument("--indice", default="datos/indices/palabras")
    parser.add_argument(
        "--tokenizacion", default="palabras", choices=["palabras", "ngramas"]
    )
    parser.add_argument("--n", type=int, default=4)
    parser.add_argument(
        "--b", nargs="+", type=float, default=[0.2, 0.4, 0.6, 0.75, 0.9]
    )
    parser.add_argument(
        "--k1", nargs="+", type=float, default=[0.6, 0.9, 1.2, 1.6, 2.0]
    )
    parser.add_argument(
        "--metrica", default="AP", help="Métrica que se maximiza (por defecto MAP)."
    )
    parser.add_argument("--salida", required=True, help="Archivo TSV con la grilla.")
    args = parser.parse_args()

    if not pt.java.started():
        pt.java.init()

    indice = IndiceLexico(args.indice, tokenizacion=args.tokenizacion, n=args.n)
    # la grilla se corre SOLO sobre desarrollo; la partición de prueba no se mira acá
    consultas = [
        c
        for c in ColeccionPrueba.cargar_consultas(args.coleccion)
        if c["particion"] == "desarrollo"
    ]
    evaluacion = Evaluacion(f"{args.coleccion}/qrels.txt", consultas)
    topicos = indice.consultas_df(consultas)

    filas = []
    for b, k1 in itertools.product(args.b, args.k1):
        corrida = indice.recuperador("BM25", b=b, k1=k1).transform(topicos)
        medias = evaluacion.por_consulta(corrida).mean().to_dict()
        filas.append({"b": b, "k1": k1, **medias})
        print(f"[INFO] b={b} k1={k1}: {args.metrica}={medias[args.metrica]:.4f}")

    tabla = pd.DataFrame(filas).sort_values(args.metrica, ascending=False)
    os.makedirs(os.path.dirname(args.salida) or ".", exist_ok=True)
    tabla.to_csv(args.salida, sep="\t", index=False)
    mejor = tabla.iloc[0]
    print(
        f"[INFO] Mejor: b={mejor['b']} k1={mejor['k1']} "
        f"({args.metrica}={mejor[args.metrica]:.4f}, nDCG@10={mejor['nDCG@10']:.4f})"
    )


if __name__ == "__main__":
    main()
