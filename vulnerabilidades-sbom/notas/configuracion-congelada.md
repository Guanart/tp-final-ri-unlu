# Configuración congelada antes de correr la partición de prueba (29/11/2026)

Este archivo se commitea antes de correr cualquier sistema sobre la partición de prueba.
Todo lo que figura acá se eligió mirando solo la partición de desarrollo (601 consultas).

## Datos
- Corpus: volcados anuales de la NVD generados el 22/11/2026, 411.242 CVE sin las rechazadas.
- Juicios: OSV npm bajado el 22/11/2026.
- Colección (con los nombres en minúsculas): 3.004 consultas y 7.357 juicios.
  Desarrollo 601 consultas, prueba 2.403.

## Sistemas que se corren sobre prueba
Todos devuelven hasta 1.000 CVE por consulta.

| Nombre | Qué es | Parámetros |
|---|---|---|
| BM25 | BM25 por palabras, línea de base | b=0,75, k1=0,3 |
| TF_IDF | TF-IDF de Terrier por palabras | los de Terrier (k1=1,2, b=0,75) |
| TF_IDF_ng4 | TF-IDF con n-gramas de 4 caracteres | los de Terrier |
| BM25_ng4 | BM25 con n-gramas de 4 caracteres | b=0,75, k1=0,3 |
| denso | all-MiniLM-L6-v2 con FAISS exacto | consulta = nombre del paquete solo |
| RRF | fusión de BM25_ng4 y denso | k=10 |
| reorden | los 100 primeros de BM25_ng4 reordenados por el denso | profundidad 100 |

Cómo se eligieron, en desarrollo y maximizando MAP:
- b y k1 de BM25: grilla b ∈ {0,2; 0,4; 0,6; 0,75; 0,9} y k1 ∈ {0,6; 0,9; 1,2; 1,6; 2,0}.
  En las dos tokenizaciones el mejor quedó en el borde (k1=0,6), así que se extendió a
  k1 ∈ {0,2; 0,3; 0,45}. Con palabras: 0,8135 contra 0,8072 de los valores por defecto.
  Con n-gramas: 0,8518 contra 0,8433. La superficie es plana para k1 ≤ 0,6.
- n de los n-gramas: 3, 4 y 5 (22/11). 4 rinde igual que 5 con dos tercios del índice.
- Plantilla del denso: "npm package {paquete}" (MAP 0,499), "{paquete}" (0,638) y
  "security vulnerability in the {paquete} npm package" (0,454). Gana el nombre solo.
- k de RRF: 10, 30, 60 y 100. Gana 10 (MAP 0,815), pero ninguno supera a BM25_ng4 solo (0,852).
- El reordenamiento con el denso (lo que sugirió la cátedra: recuperación rala y reordenamiento
  denso) da MAP 0,727 en desarrollo. Se corre igual en prueba porque es una de las preguntas.

TF-IDF queda con los parámetros de Terrier. En Terrier ese modelo usa la tf de Robertson con
k1 y b, igual que BM25, y la idf de Spärck Jones; por eso da casi lo mismo que BM25 con los
valores por defecto.

## Evaluación
- Métricas: R@10, R@100, nDCG@10, MAP, MRR y P@10, en total y por estrato
  (todas, algunas o ninguna de las CVE relevantes nombran al paquete en la descripción).
- Comparación pareada de cada sistema contra BM25 (palabras, ajustado) en nDCG@10, MAP y R@100:
  t de Student y Wilcoxon, con corrección de Holm sobre las 18 comparaciones.
- La partición de prueba se corre una sola vez. Si aparece un error de código, se corrige, se
  anota acá y se vuelve a correr todo con los mismos parámetros.

## Sistema para el caso de estudio
El de mejor MAP en desarrollo: BM25_ng4 (b=0,75, k1=0,3).
