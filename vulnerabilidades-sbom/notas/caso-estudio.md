# Caso de estudio: Online Boutique (29/11/2026)

Online Boutique es la aplicación de microservicios que corre en el clúster del laboratorio de la
tesina. Tiene dos servicios en Node.js, currencyservice y paymentservice. Se tomaron sus imágenes
v0.10.7 (las del chart 0.10.7 que usa el laboratorio) y con Trivy v0.69.3 se generó el SBOM en
CycloneDX y se escaneó cada imagen, todo el 29/11/2026 (`caso-estudio/escanear.sh`). Antes de usar
Trivy se verificó el binario con el checksum y la firma de sigstore de la release, por el incidente
de marzo de 2026 (GHSA-69fq-xp46-6x23).

Se hizo una consulta por cada nombre de paquete de npm con el sistema elegido en
`configuracion-congelada.md`: BM25_ng4 (b=0,75, k1=0,3). Sin filtro por versión ni umbral: el
sistema siempre devuelve sus 10 primeras CVE. Trivy reporta además 61 hallazgos del sistema
operativo (Alpine 3.24.1) por imagen, que quedan afuera porque las consultas son paquetes de npm.

## Inventario
- 315 componentes de npm (nombre y versión) entre los dos SBOM: 270 están en las dos imágenes.
  274 nombres distintos, o sea 274 consultas.
- Trivy encuentra CVE en 16 componentes: 43 pares componente-CVE, 40 CVE distintas. Además reporta
  un aviso que solo tiene identificador GHSA (markdown-it), que no está en la NVD.
- Las 43 están en el corpus. 11 no tienen CPE en la NVD al 22/11: son las que un escáner que cruza
  solo por CPE no encontraría.

## ¿Aparecen las CVE de Trivy?

| | En el top 10 | En el top 100 |
|---|---|---|
| CVE de Trivy (43) | 33 | 43 |
| De ellas, sin CPE en la NVD (11) | 10 | 11 |

Las 10 que no entran en el top 10 están entre las posiciones 11 y 20: 6 de protobufjs 6.11.4 (tiene
11, no entran en 10 lugares), las 2 de lodash 4.17.21, una de brace-expansion y una de tmp. Las de
lodash quedan en las posiciones 11 y 13 porque el top 10 se llena con otras 8 CVE de lodash que
afectan a otras versiones: 7 se corrigieron antes de la 4.17.21 y la otra empieza en la 4.17.23.

## Qué más hay en el top 10
Para cada CVE del top 10 se mira si Trivy la reporta y, si no, si OSV la vincula al paquete y si la
versión instalada cae en los rangos afectados (`lib/RangoSemver.py`).

| Componentes | Trivy | OSV, versión afectada | OSV, otra versión | No vinculada |
|---|---|---|---|---|
| Con hallazgos de Trivy (16) | 33 | 2 | 35 | 90 |
| Sin hallazgos (299) | 0 | 0 | 65 | 2.925 |

- Los 2 de "versión afectada" son la misma CVE, CVE-2026-41988, en uuid 8.3.2 y 9.0.1. Es un alias
  de CVE-2026-41907 dentro del mismo aviso (GHSA-w5hq-g745-h8pq) y Trivy reporta solo uno de los
  dos identificadores. Fuera de eso Trivy y OSV coinciden en todo: cada CVE que reporta Trivy está
  vinculada en OSV con la versión instalada dentro de los rangos afectados.
- "Otra versión" (100 lugares): CVE del paquete que no afectan a la versión instalada. Un filtro
  por versión con los rangos de OSV o con el bloque "affected" de la CNA las sacaría. 32 de los
  componentes sin hallazgos tienen al menos una de estas en el top 10.
- "No vinculada" (3.015 lugares) es la mayoría. Como no hay umbral, el sistema siempre devuelve 10
  CVE, y para un paquete sin vulnerabilidades las 10 son coincidencias de texto.

## Para el informe
- Como recuperación de candidatas para paquetes sin CPE, funciona: 10 de las 11 CVE sin CPE
  aparecen en el top 10 y las 11 en el top 100.
- Como escáner, no: sin filtro por versión ni umbral, de los 3.150 lugares del top 10 solo 35
  corresponden a la versión instalada (33 que reporta Trivy y el alias de uuid). El filtro por
  versión es el paso que sigue y queda fuera del alcance del TP.
- Limitación: en npm, Trivy y OSV toman las vulnerabilidades de la misma fuente (los avisos de
  GitHub), así que el caso muestra cómo se usa el sistema, no lo valida de forma independiente.
  Además el corpus es del 22/11 y la base de Trivy del 29/11; aun así, ninguna CVE de Trivy faltó
  en el corpus.
