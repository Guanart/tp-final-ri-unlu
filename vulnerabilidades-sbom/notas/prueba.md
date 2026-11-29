# Partición de prueba (29/11/2026)

Se corrió una sola vez, con lo que fija `configuracion-congelada.md` (commiteado antes de tocar
prueba). No hubo errores ni hubo que volver a correr; `correr_prueba.sh` tardó 5 minutos.
2.403 consultas y 5.878 juicios: 1.895 consultas en el estrato "todas", 133 en "algunas" y 375 en
"ninguna".

| Sistema | nDCG@10 | MAP | MRR | R@10 | R@100 |
|---|---|---|---|---|---|
| BM25 (base) | 0,846 | 0,822 | 0,838 | 0,898 | 0,966 |
| TF_IDF | 0,846 | 0,821 | 0,838 | 0,901 | 0,967 |
| TF_IDF_ng4 | 0,872 | 0,852 | 0,867 | 0,916 | 0,978 |
| BM25_ng4 | 0,876 | 0,856 | 0,870 | 0,918 | 0,975 |
| denso | 0,680 | 0,639 | 0,682 | 0,771 | 0,905 |
| RRF | 0,850 | 0,818 | 0,842 | 0,920 | 0,979 |
| reorden | 0,769 | 0,729 | 0,759 | 0,868 | 0,975 |

Los valores son casi los mismos que en desarrollo (BM25_ng4 tenía 0,873 de nDCG@10 y 0,852 de MAP),
así que no hay señales de que el ajuste sobre desarrollo haya sobreajustado.

## Significancia
Cada sistema contra BM25, con Holm sobre las 18 comparaciones (`prueba-final-significancia.tsv`).

- N-gramas: TF_IDF_ng4 y BM25_ng4 mejoran nDCG@10 y MAP con las dos pruebas (p < 0,001 después de
  Holm). BM25_ng4 suma 0,030 de nDCG@10 y 0,034 de MAP. En desarrollo la mejora en nDCG@10 no
  llegaba a ser significativa; con cuatro veces más consultas, una diferencia del mismo tamaño sí.
- TF_IDF da lo mismo que BM25 (p = 1 en las tres métricas). Era lo esperable: en Terrier los dos
  usan la tf de Robertson.
- R@100: las subas de los n-gramas (0,009 y 0,012) y de RRF (0,013) son significativas con la t
  pero no con Wilcoxon. Casi todas las consultas empatan, porque la base ya está en 0,966, y las
  pocas que cambian cambian mucho.
- Denso: peor en las tres métricas (0,166 menos de nDCG@10).
- RRF: en promedio queda igual que BM25 en nDCG@10 y MAP (+0,004 y -0,004, la t no ve diferencia),
  pero Wilcoxon sí la marca en MAP (p = 0,014 con Holm): empeora 505 consultas y mejora 388. Contra
  BM25_ng4 solo, pierde en 546 consultas y gana en 263.
- Reorden: peor que la base (0,077 menos de nDCG@10 y 0,093 menos de MAP). Su R@100 es el de
  BM25_ng4 por construcción, porque solo reordena esos 100.

## Por consulta
`graficos.py` deja las curvas de precisión y exhaustividad (`prueba-final-curvas-pr.png`) y la
diferencia de AP de cada sistema contra BM25, consulta por consulta (`prueba-final-ap-por-consulta.png`).

| Sistema | Mejora | Empata | Empeora |
|---|---|---|---|
| TF_IDF | 84 | 2.217 | 102 |
| TF_IDF_ng4 | 376 | 1.788 | 239 |
| BM25_ng4 | 377 | 1.801 | 225 |
| denso | 283 | 1.108 | 1.012 |
| RRF | 388 | 1.510 | 505 |
| reorden | 361 | 1.281 | 761 |

- Tres de cada cuatro consultas empatan entre BM25 y BM25_ng4: la mejora sale del 16 % de las
  consultas, contra un 9 % que empeora.
- Consultas sin ninguna CVE relevante entre las 1.000 devueltas: 43 con BM25, 18 con BM25_ng4,
  13 con RRF y 76 con el denso.
- Las curvas son casi planas. La mediana es una CVE relevante por consulta, así que la precisión
  interpolada depende casi solo de la posición de esa CVE. BM25_ng4 queda arriba en todos los
  niveles; RRF arranca igual que BM25 y termina un poco por debajo.

## Por estrato (nDCG@10)

| Estrato | Consultas | BM25 | BM25_ng4 | denso | RRF | reorden |
|---|---|---|---|---|---|---|
| todas | 1.895 | 0,876 | 0,916 | 0,713 | 0,888 | 0,806 |
| algunas | 133 | 0,818 | 0,837 | 0,653 | 0,807 | 0,718 |
| ninguna | 375 | 0,701 | 0,686 | 0,522 | 0,674 | 0,602 |

El mismo patrón que en desarrollo: los n-gramas ganan en "todas" (+0,040) y pierden un poco en
"ninguna" (-0,015), y el denso tampoco ayuda en "ninguna", que era donde se esperaba que sirviera.
Por estrato no se hicieron pruebas de significancia (no estaban en lo congelado), así que estos
números son descriptivos.

## Para el informe
- Respuesta a la pregunta del TP: con esta colección, el mejor sistema es léxico, con n-gramas de 4
  caracteres. El denso sin ajuste no aporta, ni solo, ni fusionado, ni reordenando.
- Lo difícil es el estrato "ninguna" (16 % de las consultas), donde todos quedan en 0,70 o menos.
  Lo que se recupera ahí sale de los productos de la CNA y de las URL de las referencias
  (ver `linea-de-base.md`).
- Los juicios son incompletos (ver `auditoria.md`), así que todas las métricas están algo por
  debajo de lo que darían con juicios completos.
