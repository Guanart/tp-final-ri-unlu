from collections import defaultdict

import pandas as pd


class Fusion:
    """
    Fusión de rankings. Por ahora solo Reciprocal Rank Fusion (Cormack, Clarke y
    Büttcher, 2009), que no necesita que los puntajes de los sistemas sean
    comparables porque solo usa las posiciones.
    """

    @staticmethod
    def rrf(
        corridas: list[pd.DataFrame], k: int = 60, profundidad: int = 1000
    ) -> pd.DataFrame:
        """
        Reciprocal Rank Fusion: puntaje(d) = suma sobre las corridas de 1 / (k + posición de d),
        con la posición contada desde 1. No mira los puntajes originales, solo las posiciones.
        """
        puntajes = defaultdict(float)
        for corrida in corridas:
            corrida = corrida.sort_values(["qid", "score"], ascending=[True, False])
            corrida["posicion"] = corrida.groupby("qid").cumcount() + 1
            for qid, docno, posicion in corrida[
                ["qid", "docno", "posicion"]
            ].itertuples(index=False):
                if posicion <= profundidad:
                    puntajes[(qid, docno)] += 1.0 / (k + posicion)

        filas = pd.DataFrame(
            [(qid, docno, puntaje) for (qid, docno), puntaje in puntajes.items()],
            columns=["qid", "docno", "score"],
        ).sort_values(["qid", "score"], ascending=[True, False])
        filas["rank"] = filas.groupby("qid").cumcount()
        return filas[filas["rank"] < profundidad]
