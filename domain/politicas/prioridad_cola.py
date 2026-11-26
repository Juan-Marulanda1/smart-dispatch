from domain.entidades.emergencia import Emergencia


class PoliticaPrioridadCola:
    """Ordena las emergencias en espera: primero por gravedad.prioridad y,
    con igual gravedad, la que lleva más tiempo esperando.

    Problema que resuelve: separar la regla de "a quién atiendo primero" de
    cómo se almacenan las pendientes. La cola no es una estructura aparte: son
    las emergencias EN_ESPERA del repositorio y esta política decide el orden.
    """

    def ordenar(self, pendientes: list[Emergencia]) -> list[Emergencia]:
        return sorted(
            pendientes, key=lambda e: (e.gravedad.prioridad, e.recibida_en, e.id)
        )
