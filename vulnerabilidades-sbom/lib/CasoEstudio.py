import json
from collections import defaultdict
from urllib.parse import unquote

from lib.LectorOSV import LectorOSV
from lib.RangoSemver import RangoSemver


class CasoEstudio:
    """
    Junta lo necesario para comparar el buscador con Trivy sobre un inventario real:
    - los componentes de npm de uno o más SBOM en formato CycloneDX,
    - las CVE que Trivy reporta para cada componente (con su versión),
    - y, desde OSV, qué CVE están vinculadas a cada paquete y si la versión
      instalada cae en los rangos afectados.
    Las CVE de Trivy y las de OSV salen de la misma fuente para npm (los avisos de
    GitHub), así que la comparación muestra el uso del buscador, no lo valida de
    forma independiente.
    """

    CLASES = ["trivy", "version_afectada", "otra_version", "no_vinculada"]

    componentes: dict[tuple[str, str], set[str]]
    trivy: dict[tuple[str, str], set[str]]
    solo_ghsa: dict[tuple[str, str], set[str]]

    def __init__(self):
        self.componentes = defaultdict(set)
        self.trivy = defaultdict(set)
        self.solo_ghsa = defaultdict(set)

    @staticmethod
    def leer_purl(purl: str):
        """pkg:npm/%40scope/nombre@1.2.3 -> ("@scope/nombre", "1.2.3")."""
        if not purl.startswith("pkg:npm/"):
            return None
        resto = purl[len("pkg:npm/") :].split("?")[0].split("#")[0]
        nombre, _, version = resto.rpartition("@")
        if not nombre:
            return None
        return unquote(nombre).lower(), version

    def cargar_sbom(self, ruta: str, imagen: str):
        with open(ruta, encoding="utf-8") as f:
            sbom = json.load(f)
        for componente in sbom.get("components", []):
            leido = self.leer_purl(componente.get("purl", ""))
            if leido:
                self.componentes[leido].add(imagen)

    def cargar_trivy(self, ruta: str):
        with open(ruta, encoding="utf-8") as f:
            reporte = json.load(f)
        for resultado in reporte.get("Results", []):
            if resultado.get("Type") != "node-pkg":
                continue
            for v in resultado.get("Vulnerabilities") or []:
                clave = (v["PkgName"].lower(), v["InstalledVersion"])
                if v["VulnerabilityID"].startswith("CVE-"):
                    self.trivy[clave].add(v["VulnerabilityID"])
                else:
                    self.solo_ghsa[clave].add(v["VulnerabilityID"])

    def nombres(self) -> list[str]:
        return sorted({nombre for nombre, _ in self.componentes})

    @staticmethod
    def rangos_osv(ruta_osv: str, nombres: set[str]) -> dict:
        """(paquete, CVE) -> lista de (rangos, versiones) de los avisos que los vinculan."""
        rangos = defaultdict(list)
        for aviso in LectorOSV(ruta_osv).avisos_con_cve():
            for paquete in aviso.paquetes:
                nombre = paquete.nombre.lower()
                if paquete.ecosistema != "npm" or nombre not in nombres:
                    continue
                for cve in aviso.cves:
                    rangos[(nombre, cve)].append((paquete.rangos, paquete.versiones))
        return rangos

    @staticmethod
    def clasificar(nombre: str, version: str, cve: str, trivy: set[str], rangos: dict):
        """
        - "trivy": Trivy la reporta para esa versión.
        - "otra_version": OSV la vincula al paquete pero la versión instalada no
          está afectada (un filtro por versión la sacaría).
        - "version_afectada": OSV la vincula y la versión está afectada, pero
          Trivy no la reporta (diferencia de bases o de fechas).
        - "no_vinculada": OSV no la vincula a ese paquete.
        """
        if cve in trivy:
            return "trivy"
        avisos = rangos.get((nombre, cve))
        if not avisos:
            return "no_vinculada"
        if any(RangoSemver.afectada(version, r, v) for r, v in avisos):
            return "version_afectada"
        return "otra_version"
