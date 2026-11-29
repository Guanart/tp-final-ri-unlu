import argparse
import csv
import math
from collections import Counter


def wilson(exitos: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de confianza de Wilson para una proporción (95 % por defecto)."""
    if n == 0:
        return (0.0, 0.0)
    p = exitos / n
    centro = (p + z * z / (2 * n)) / (1 + z * z / n)
    margen = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, centro - margen), min(1.0, centro + margen))


def main():
    parser = argparse.ArgumentParser(
        description="Resume la auditoría: proporción de juicios erróneos con su intervalo."
    )
    parser.add_argument("--muestra", default="auditoria/muestra.tsv")
    parser.add_argument(
        "--columna", default="juicio", help="Columna con el juicio (si / no / dudoso)."
    )
    args = parser.parse_args()

    with open(args.muestra, encoding="utf-8") as f:
        casos = list(csv.DictReader(f, delimiter="\t"))

    for tipo, error in [("positivo", "no"), ("faltante", "si")]:
        del_tipo = [c for c in casos if c["tipo"] == tipo]
        conteo = Counter(c[args.columna].strip().lower() for c in del_tipo)
        juzgados = sum(conteo[v] for v in ["si", "no", "dudoso"])
        errores = conteo[error]
        bajo, alto = wilson(errores, juzgados)
        etiqueta = (
            "juicios positivos que no corresponden"
            if tipo == "positivo"
            else "no relevantes del top 10 que en realidad son relevantes"
        )
        print(
            f"{tipo}: {juzgados} juzgados de {len(del_tipo)} "
            f"(si={conteo['si']}, no={conteo['no']}, dudoso={conteo['dudoso']})"
        )
        if juzgados:
            print(
                f"  {etiqueta}: {errores}/{juzgados} = {errores / juzgados:.1%} "
                f"(IC 95 % de Wilson: {bajo:.1%} a {alto:.1%})"
            )
            # cota pesimista: los dudosos se cuentan como errores del juicio automático
            peor = errores + conteo["dudoso"]
            bajo, alto = wilson(peor, juzgados)
            print(
                f"  contando los dudosos como errores: {peor}/{juzgados} = {peor / juzgados:.1%} "
                f"(IC 95 %: {bajo:.1%} a {alto:.1%})"
            )


if __name__ == "__main__":
    main()
