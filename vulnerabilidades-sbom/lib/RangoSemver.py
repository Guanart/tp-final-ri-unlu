import re

PATRON = re.compile(
    r"^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$"
)


class RangoSemver:
    """
    Decide si una versión de npm cae en los rangos afectados de un aviso de OSV.
    - Las versiones se comparan con las reglas de precedencia de semver: una
      versión preliminar (1.0.0-beta) es menor que la final (1.0.0), y sus
      partes se comparan como números si son números y como texto si no.
    - Los eventos de OSV (introduced, fixed, last_affected) se recorren en orden
      de versión, como indica la especificación de OSV.
    Si una versión no se puede interpretar, se devuelve None (no se sabe).
    """

    @staticmethod
    def clave(version: str):
        m = PATRON.match(version.strip())
        if not m:
            return None
        mayor, menor, parche, previa = m.groups()
        numeros = (int(mayor), int(menor or 0), int(parche or 0))
        if previa is None:
            # la versión final va después de cualquier preliminar
            return numeros + ((1,),)
        partes = tuple(
            (0, int(p), "") if p.isdigit() else (1, 0, p) for p in previa.split(".")
        )
        return numeros + ((0,) + partes,)

    @classmethod
    def afectada(cls, version: str, rangos: list[dict], versiones: list[str]):
        if version in versiones:
            return True
        v = cls.clave(version)
        if v is None:
            return None
        hubo_rango = False
        for rango in rangos:
            if rango.get("type") not in ("SEMVER", "ECOSYSTEM"):
                continue
            hubo_rango = True
            eventos = []
            for evento in rango.get("events", []):
                tipo, valor = next(iter(evento.items()))
                clave = (0,) if valor == "0" else cls.clave(valor)
                if clave is None:
                    return None
                eventos.append((clave, tipo))
            afectada = False
            for clave, tipo in sorted(eventos, key=lambda e: e[0]):
                if tipo == "introduced" and (clave == (0,) or v >= clave):
                    afectada = True
                elif tipo == "fixed" and v >= clave:
                    afectada = False
                elif tipo == "last_affected" and v > clave:
                    afectada = False
            if afectada:
                return True
        return False if (hubo_rango or versiones) else None
