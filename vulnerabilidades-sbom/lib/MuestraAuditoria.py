import csv
import json
import random
from collections import defaultdict

from lib.LectorOSV import LectorOSV


class MuestraAuditoria:
    """
    Arma la muestra para revisar a mano los juicios que salen de OSV.
    Hay dos tipos de casos, porque los juicios automáticos pueden fallar
    de dos maneras:
    - "positivo": un par paquete-CVE que está en los qrels. Se revisa si la CVE
      afecta de verdad al paquete (estima cuántos relevantes sobran).
    - "faltante": la primera CVE no relevante que un sistema pone entre los
      primeros 10 de una consulta. Se revisa si en realidad afecta al paquete
      (estima cuántos relevantes faltan justo donde más pesan las métricas).
    La muestra sale de una semilla fija, así cualquiera la puede regenerar.
    """

    semilla: int

    def __init__(self, semilla: int = 2026):
        self.semilla = semilla

    @staticmethod
    def leer_qrels(ruta: str) -> dict[str, set[str]]:
        relevantes = defaultdict(set)
        with open(ruta, encoding="utf-8") as f:
            for linea in f:
                qid, _, cve, rel = linea.split()
                if int(rel) > 0:
                    relevantes[qid].add(cve)
        return relevantes

    @staticmethod
    def avisos_por_cve(ruta_osv: str) -> dict[str, list[dict]]:
        """CVE -> avisos de OSV que la nombran, con su resumen y sus paquetes."""
        avisos = defaultdict(list)
        for registro in LectorOSV(ruta_osv).registros():
            ids = [registro["id"]] + registro.get("aliases", [])
            paquetes = sorted(
                {
                    a.get("package", {}).get("name", "").lower()
                    for a in registro.get("affected", [])
                }
            )
            for cve in {i for i in ids if i.startswith("CVE-")}:
                avisos[cve].append(
                    {
                        "id": registro["id"],
                        "resumen": registro.get("summary", ""),
                        "paquetes": paquetes,
                        "retirado": bool(registro.get("withdrawn")),
                    }
                )
        return avisos

    def armar(
        self,
        consultas: list[dict],
        ruta_qrels: str,
        corrida: list[tuple[str, str, float]],
        cantidad: int = 50,
    ) -> list[dict]:
        """
        corrida: (qid, docno, puntaje) de un sistema sobre la partición de
        desarrollo; de ahí salen los casos "faltante".
        """
        azar = random.Random(self.semilla)
        relevantes = self.leer_qrels(ruta_qrels)
        paquete_de = {c["qid"]: c["paquete"] for c in consultas}

        pares = sorted((qid, cve) for qid, cves in relevantes.items() for cve in cves)
        casos = [
            {
                "tipo": "positivo",
                "qid": qid,
                "paquete": paquete_de[qid],
                "cve": cve,
                "posicion": "",
            }
            for qid, cve in azar.sample(pares, cantidad)
        ]

        por_consulta = defaultdict(list)
        for qid, docno, puntaje in corrida:
            por_consulta[qid].append((puntaje, docno))
        candidatos = []
        for qid in sorted(por_consulta):
            ranking = [d for _, d in sorted(por_consulta[qid], reverse=True)][:10]
            for posicion, docno in enumerate(ranking, start=1):
                if docno not in relevantes[qid]:
                    candidatos.append((qid, docno, posicion))
                    break
        for qid, cve, posicion in azar.sample(candidatos, cantidad):
            casos.append(
                {
                    "tipo": "faltante",
                    "qid": qid,
                    "paquete": paquete_de[qid],
                    "cve": cve,
                    "posicion": posicion,
                }
            )
        return casos

    @staticmethod
    def completar(casos: list[dict], ruta_corpus: str, avisos: dict[str, list[dict]]):
        """Agrega el texto que hace falta para decidir cada caso."""
        buscadas = {c["cve"] for c in casos}
        registros = {}
        with open(ruta_corpus, encoding="utf-8") as f:
            for linea in f:
                registro = json.loads(linea)
                if registro["id"] in buscadas:
                    registros[registro["id"]] = registro
        for caso in casos:
            registro = registros[caso["cve"]]
            caso["descripcion"] = registro["descripcion"]
            caso["productos_cna"] = " | ".join(registro["productos"])
            caso["referencias"] = " ".join(registro["referencias"][:4])
            caso["avisos_osv_npm"] = " || ".join(
                f"{a['id']} [{', '.join(a['paquetes'])}] {a['resumen']}"
                for a in avisos.get(caso["cve"], [])
            )
            caso["juicio"] = ""
            caso["notas"] = ""

    @staticmethod
    def guardar(casos: list[dict], ruta: str):
        columnas = [
            "tipo",
            "qid",
            "paquete",
            "cve",
            "posicion",
            "juicio",
            "notas",
            "descripcion",
            "productos_cna",
            "referencias",
            "avisos_osv_npm",
        ]
        with open(ruta, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=columnas, delimiter="\t")
            w.writeheader()
            for caso in casos:
                w.writerow({k: caso[k] for k in columnas})
