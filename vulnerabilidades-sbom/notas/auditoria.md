# Auditoría de los juicios (29/11/2026)

Los juicios salen de OSV: una CVE es relevante para un paquete si algún aviso de OSV con esa CVE
lista al paquete como afectado. Para estimar cuánto error trae eso se revisó a mano una muestra de
100 casos, armada con `muestra_auditoria.py` (semilla 2026):

- 50 juicios positivos al azar de toda la colección. Pregunta: ¿la CVE afecta de verdad al paquete?
- 50 faltantes: en 50 consultas de desarrollo al azar, la primera CVE no relevante que BM25_ng4 pone
  entre las 10 primeras. Pregunta: ¿es de verdad no relevante, o es una CVE del paquete que OSV no
  vincula?

Para cada caso se miró la descripción, los productos de la CNA, las referencias y los avisos de OSV
del paquete, que vienen en `auditoria/muestra.tsv`. Criterio: "si" si la CVE afecta al código que se
publica en npm con ese nombre, "no" si no lo afecta y "dudoso" si para decidir hay que leer el código.

## Resultado preliminar
Falta la revisión final caso por caso; cuando esté completa la columna `juicio`, los números salen
de `python3 -m resumir_auditoria`.

| Tipo | Si | No | Dudoso | Error de OSV | IC 95 % (Wilson) |
|---|---|---|---|---|---|
| Positivos | 50 | 0 | 0 | 0/50 = 0 % | 0 % a 7,1 % |
| Faltantes | 4 | 41 | 5 | 4/50 = 8 % | 3,2 % a 18,8 % |

Si los dudosos se cuentan como errores, los faltantes llegan a 9/50 = 18 % (9,8 % a 30,8 %).

- Faltantes que sí son relevantes: @usebruno/cli (CVE-2026-85665), @backstage/plugin-techdocs-node
  (CVE-2026-106507), @nocobase/plugin-collection-sql (CVE-2026-112306) y
  @nocobase/plugin-action-custom-request (CVE-2026-40346). Para las tres primeras OSV no tiene
  ningún aviso de npm con esa CVE; en la cuarta, el aviso lista otro plugin del mismo proyecto.
- Dudosos: paquetes que cambiaron de nombre (@keystone-next/auth, hoy @keystone-6/auth;
  fastify-http-proxy, hoy @fastify/http-proxy), un paquete del mismo proyecto que el afectado
  (slp-validate y slpjs), código que está en la aplicación web y no en el paquete de npm
  (trigger.dev) y una nota de SAP que no nombra el paquete (@sap/approuter).

## Lectura
- Los positivos son confiables: ningún error en 50, o sea como mucho un 7 % con 95 % de confianza.
- El problema es la incompletitud: entre el 8 % y el 18 % de las CVE "no relevantes" que el mejor
  sistema pone en el top 10 son relevantes o podrían serlo. 7 de esos 9 casos son CVE de 2026:
  OSV todavía no las vinculó o el aviso lista solo algunos de los paquetes afectados.
- Efecto en la evaluación: las métricas subestiman a los sistemas. Los faltantes de la muestra
  están en el top 10 de BM25_ng4, así que corregirlos lo subiría a él (y a los que también los
  traen); la incompletitud no explica su ventaja sobre la base.
