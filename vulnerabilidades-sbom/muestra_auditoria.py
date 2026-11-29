import argparse
import os

import pyterrier as pt

from lib.ColeccionPrueba import ColeccionPrueba
from lib.MuestraAuditoria import MuestraAuditoria


def main():
    parser = argparse.ArgumentParser(
        description="Arma la muestra de juicios para revisar a mano (TSV)."
    )
    parser.add_argument("--coleccion", default="datos/coleccion")
    parser.add_argument("--corpus", default="datos/nvd/cves.jsonl")
    parser.add_argument("--osv", default="datos/osv/npm/all.zip")
    parser.add_argument(
        "--corrida",
        required=True,
        help="Corrida de desarrollo de la que salen los casos 'faltante'.",
    )
    parser.add_argument("--cantidad", type=int, default=50, help="Casos de cada tipo.")
    parser.add_argument("--semilla", type=int, default=2026)
    parser.add_argument("--salida", default="auditoria/muestra.tsv")
    args = parser.parse_args()

    consultas = ColeccionPrueba.cargar_consultas(args.coleccion)
    corrida = pt.io.read_results(args.corrida)
    filas = list(corrida[["qid", "docno", "score"]].itertuples(index=False, name=None))

    muestra = MuestraAuditoria(args.semilla)
    casos = muestra.armar(
        consultas, f"{args.coleccion}/qrels.txt", filas, args.cantidad
    )
    print("[INFO] Leyendo los avisos de OSV...")
    MuestraAuditoria.completar(
        casos, args.corpus, MuestraAuditoria.avisos_por_cve(args.osv)
    )
    os.makedirs(os.path.dirname(args.salida) or ".", exist_ok=True)
    MuestraAuditoria.guardar(casos, args.salida)
    print(f"[INFO] {len(casos)} casos en {args.salida}")


if __name__ == "__main__":
    main()
