import argparse
import json
import os
from collections import Counter

import pandas as pd
import pyterrier as pt

from lib.CasoEstudio import CasoEstudio
from lib.IndiceLexico import IndiceLexico


def main():
    parser = argparse.ArgumentParser(
        description="Aplica el buscador a los componentes npm de SBOM CycloneDX y lo compara con Trivy."
    )
    parser.add_argument(
        "--imagenes",
        nargs="+",
        required=True,
        help="nombre=sbom.json:trivy.json, uno por imagen.",
    )
    parser.add_argument("--corpus", default="datos/nvd/cves.jsonl")
    parser.add_argument("--osv", default="datos/osv/npm/all.zip")
    parser.add_argument("--indice", default="datos/indices/ngramas4")
    parser.add_argument("--n", type=int, default=4)
    parser.add_argument("--b", type=float, required=True)
    parser.add_argument("--k1", type=float, required=True)
    parser.add_argument("--salida", default="resultados/caso-estudio")
    args = parser.parse_args()

    if not pt.java.started():
        pt.java.init()

    caso = CasoEstudio()
    for item in args.imagenes:
        nombre, rutas = item.split("=", 1)
        ruta_sbom, ruta_trivy = rutas.split(":", 1)
        caso.cargar_sbom(ruta_sbom, nombre)
        caso.cargar_trivy(ruta_trivy)

    nombres = caso.nombres()
    consultas = [{"qid": f"c{i}", "paquete": n} for i, n in enumerate(nombres)]
    indice = IndiceLexico(args.indice, tokenizacion="ngramas", n=args.n)
    corrida = indice.recuperador("BM25", b=args.b, k1=args.k1).transform(
        indice.consultas_df(consultas)
    )

    ranking = {}
    for qid, grupo in corrida.groupby("qid"):
        ranking[qid] = list(grupo.sort_values("score", ascending=False)["docno"])
    nombre_de = {c["qid"]: c["paquete"] for c in consultas}
    por_nombre = {nombre_de[q]: r for q, r in ranking.items()}

    print("[INFO] Leyendo OSV y el corpus...")
    rangos = CasoEstudio.rangos_osv(args.osv, set(nombres))
    sin_cpe, en_corpus = set(), set()
    with open(args.corpus, encoding="utf-8") as f:
        for linea in f:
            registro = json.loads(linea)
            en_corpus.add(registro["id"])
            if not registro["tiene_cpe_nvd"]:
                sin_cpe.add(registro["id"])

    filas = []
    for (nombre, version), imagenes in sorted(caso.componentes.items()):
        trivy = caso.trivy.get((nombre, version), set())
        top = por_nombre.get(nombre, [])
        clases = [
            CasoEstudio.clasificar(nombre, version, cve, trivy, rangos)
            for cve in top[:10]
        ]
        filas.append(
            {
                "paquete": nombre,
                "version": version,
                "imagenes": ",".join(sorted(imagenes)),
                "cve_trivy": len(trivy),
                "cve_trivy_en_corpus": len(trivy & en_corpus),
                "cve_trivy_sin_cpe": len(trivy & sin_cpe),
                "trivy_en_top10": len(trivy & set(top[:10])),
                "trivy_sin_cpe_en_top10": len(trivy & sin_cpe & set(top[:10])),
                "trivy_en_top100": len(trivy & set(top[:100])),
                "solo_ghsa": len(caso.solo_ghsa.get((nombre, version), set())),
                **{f"top10_{c}": clases.count(c) for c in CasoEstudio.CLASES},
                "cve_trivy_lista": " ".join(sorted(trivy)),
                "top10": " ".join(top[:10]),
            }
        )

    tabla = pd.DataFrame(filas)
    os.makedirs(os.path.dirname(args.salida) or ".", exist_ok=True)
    tabla.to_csv(f"{args.salida}-componentes.tsv", sep="\t", index=False)

    con_trivy = tabla[tabla.cve_trivy > 0]
    sin_trivy = tabla[tabla.cve_trivy == 0]
    total_trivy = int(tabla.cve_trivy.sum())
    resumen = {
        "componentes_npm": len(tabla),
        "paquetes_distintos": len(nombres),
        "componentes_con_cve_en_trivy": len(con_trivy),
        "cve_trivy": total_trivy,
        "cve_trivy_en_corpus": int(tabla.cve_trivy_en_corpus.sum()),
        "cve_trivy_sin_cpe_nvd": int(tabla.cve_trivy_sin_cpe.sum()),
        "solo_ghsa_sin_cve": int(tabla.solo_ghsa.sum()),
        "trivy_en_top10": int(tabla.trivy_en_top10.sum()),
        "trivy_sin_cpe_en_top10": int(tabla.trivy_sin_cpe_en_top10.sum()),
        "trivy_en_top100": int(tabla.trivy_en_top100.sum()),
        "top10_de_componentes_con_trivy": {
            c: int(con_trivy[f"top10_{c}"].sum()) for c in CasoEstudio.CLASES
        },
        "top10_de_componentes_sin_trivy": {
            c: int(sin_trivy[f"top10_{c}"].sum()) for c in CasoEstudio.CLASES
        },
        "componentes_sin_trivy_con_alguna_cve_osv_en_top10": int(
            (
                sin_trivy[["top10_otra_version", "top10_version_afectada"]].sum(axis=1)
                > 0
            ).sum()
        ),
    }
    with open(f"{args.salida}-resumen.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, indent=1, ensure_ascii=False)
    print(json.dumps(resumen, indent=1, ensure_ascii=False))
    columnas = [
        "paquete",
        "version",
        "cve_trivy",
        "cve_trivy_sin_cpe",
        "trivy_en_top10",
        "trivy_en_top100",
    ]
    print(con_trivy[columnas].to_string(index=False))


if __name__ == "__main__":
    main()
