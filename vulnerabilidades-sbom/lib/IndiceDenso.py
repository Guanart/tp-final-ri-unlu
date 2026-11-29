import json
import os

import faiss
import numpy as np
import pandas as pd


class IndiceDenso:
    """
    Recuperador denso: cada CVE se codifica con un modelo de Sentence-BERT y
    los vectores se guardan en un índice exacto de FAISS (producto interno
    sobre vectores normalizados, o sea similitud coseno).

    El texto del documento es "productos. descripción": las URL de las
    referencias no se usan acá porque no son lenguaje natural.
    La consulta sale de una plantilla con el nombre del paquete; por defecto
    "npm package {paquete}", para que el modelo tenga algo de contexto además
    del nombre suelto. La plantilla se elige sobre la partición de desarrollo.

    Además de buscar en todo el corpus, sirve para reordenar los primeros
    documentos de una corrida léxica (reordenar).
    """

    MODELO = "sentence-transformers/all-MiniLM-L6-v2"
    PLANTILLA = "npm package {paquete}"

    carpeta: str
    nombre_modelo: str
    plantilla: str

    def __init__(
        self, carpeta: str, nombre_modelo: str = MODELO, plantilla: str = PLANTILLA
    ):
        self.carpeta = carpeta
        self.nombre_modelo = nombre_modelo
        self.plantilla = plantilla
        self._modelo = None
        self._indice = None
        self._ids = None

    def modelo(self):
        if self._modelo is None:
            from sentence_transformers import SentenceTransformer

            self._modelo = SentenceTransformer(self.nombre_modelo, device="cpu")
        return self._modelo

    @staticmethod
    def texto_de(registro: dict) -> str:
        productos = ", ".join(registro["productos"])
        return (
            f"{productos}. {registro['descripcion']}"
            if productos
            else registro["descripcion"]
        )

    def texto_consulta(self, paquete: str) -> str:
        return self.plantilla.format(paquete=paquete)

    def cargar(self):
        if self._indice is None:
            self._indice = faiss.read_index(os.path.join(self.carpeta, "faiss.index"))
            with open(os.path.join(self.carpeta, "ids.txt"), encoding="utf-8") as f:
                self._ids = [linea.strip() for linea in f]
        return self._indice, self._ids

    def vectores_consultas(self, consultas: list[dict]) -> np.ndarray:
        textos = [self.texto_consulta(c["paquete"]) for c in consultas]
        return (
            self.modelo()
            .encode(textos, convert_to_numpy=True, normalize_embeddings=True)
            .astype("float32")
        )

    def existe(self) -> bool:
        return os.path.exists(os.path.join(self.carpeta, "faiss.index"))

    def construir(self, ruta_jsonl: str, lote: int = 256):
        os.makedirs(self.carpeta, exist_ok=True)
        ids, textos = [], []
        with open(ruta_jsonl, encoding="utf-8") as f:
            for linea in f:
                registro = json.loads(linea)
                ids.append(registro["id"])
                textos.append(self.texto_de(registro))

        vectores = (
            self.modelo()
            .encode(
                textos,
                batch_size=lote,
                show_progress_bar=True,
                convert_to_numpy=True,
                normalize_embeddings=True,
            )
            .astype("float32")
        )

        indice = faiss.IndexFlatIP(vectores.shape[1])
        indice.add(vectores)
        faiss.write_index(indice, os.path.join(self.carpeta, "faiss.index"))
        with open(os.path.join(self.carpeta, "ids.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(ids) + "\n")

    def buscar(self, consultas: list[dict], k: int = 1000) -> pd.DataFrame:
        indice, ids = self.cargar()
        puntajes, posiciones = indice.search(self.vectores_consultas(consultas), k)

        filas = []
        for c, fila_puntajes, fila_posiciones in zip(consultas, puntajes, posiciones):
            for rank, (puntaje, posicion) in enumerate(
                zip(fila_puntajes, fila_posiciones)
            ):
                filas.append(
                    {
                        "qid": c["qid"],
                        "docno": ids[posicion],
                        "rank": rank,
                        "score": float(puntaje),
                    }
                )
        return pd.DataFrame(filas)

    def reordenar(
        self, corrida: pd.DataFrame, consultas: list[dict], profundidad: int = 100
    ) -> pd.DataFrame:
        """
        Reordena los primeros `profundidad` documentos de cada consulta de una
        corrida (por ejemplo la de BM25) según la similitud coseno con la
        consulta. Del puesto profundidad+1 en adelante se deja el orden original,
        así que R@profundidad no cambia y lo que se mide es el reordenamiento.
        """
        indice, ids = self.cargar()
        posicion_de = {docno: i for i, docno in enumerate(ids)}
        vectores = dict(
            zip([c["qid"] for c in consultas], self.vectores_consultas(consultas))
        )

        filas = []
        for qid, grupo in corrida.groupby("qid", sort=False):
            grupo = grupo.sort_values("score", ascending=False)
            arriba = grupo.head(profundidad)
            abajo = grupo.iloc[profundidad:]
            docs = indice.reconstruct_batch(
                np.array([posicion_de[d] for d in arriba["docno"]], dtype="int64")
            )
            similitud = docs @ vectores[qid]
            orden = np.argsort(-similitud, kind="stable")
            nuevos = list(arriba["docno"].iloc[orden]) + list(abajo["docno"])
            # puntaje decreciente para que el orden se conserve al escribir la corrida
            for rank, docno in enumerate(nuevos):
                filas.append(
                    {"qid": qid, "docno": docno, "rank": rank, "score": -float(rank)}
                )
        return pd.DataFrame(filas)
