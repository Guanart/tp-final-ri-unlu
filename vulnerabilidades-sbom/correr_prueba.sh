#!/usr/bin/env bash
# Corre UNA vez la partición de prueba con la configuración de notas/configuracion-congelada.md.
# Ejecutar desde vulnerabilidades-sbom/ con el entorno virtual activado.
set -euo pipefail

P=prueba
R=resultados

python3 -m correr_lexicos --particion $P --modelos BM25 --b 0.75 --k1 0.3 --nombre=_ajustado
python3 -m correr_lexicos --particion $P --modelos TF_IDF
python3 -m correr_lexicos --particion $P --tokenizacion ngramas --n 4 \
    --indice datos/indices/ngramas4 --modelos TF_IDF --nombre=_ngramas4
python3 -m correr_lexicos --particion $P --tokenizacion ngramas --n 4 \
    --indice datos/indices/ngramas4 --modelos BM25 --b 0.75 --k1 0.3 --nombre=_ngramas4_ajustado
python3 -m correr_denso --particion $P --plantilla "{paquete}" --nombre denso_nombre
python3 -m fusionar --corridas $R/$P-BM25_ngramas4_ajustado.run $R/$P-denso_nombre.run \
    --k 10 --salida $R/$P-RRF_k10.run
python3 -m correr_denso --particion $P --plantilla "{paquete}" \
    --reordenar $R/$P-BM25_ngramas4_ajustado.run --profundidad 100 --nombre reorden100

python3 -m evaluar --particion $P --base BM25 --salida $R/$P-final --corridas \
    BM25=$R/$P-BM25_ajustado.run \
    TF_IDF=$R/$P-TF_IDF.run \
    TF_IDF_ng4=$R/$P-TF_IDF_ngramas4.run \
    BM25_ng4=$R/$P-BM25_ngramas4_ajustado.run \
    denso=$R/$P-denso_nombre.run \
    RRF=$R/$P-RRF_k10.run \
    reorden=$R/$P-reorden100.run
