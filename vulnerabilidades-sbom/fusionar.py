import argparse

import pyterrier as pt

from lib.Fusion import Fusion


def main():
    parser = argparse.ArgumentParser(description="Fusiona corridas TREC con RRF.")
    parser.add_argument("--corridas", nargs="+", required=True)
    parser.add_argument("--k", type=int, default=60)
    parser.add_argument("--salida", required=True)
    args = parser.parse_args()

    corridas = [pt.io.read_results(r) for r in args.corridas]
    pt.io.write_results(Fusion.rrf(corridas, args.k), args.salida)
    print(f"[INFO] Fusión de {len(corridas)} corridas con k={args.k} en {args.salida}")


if __name__ == "__main__":
    main()
