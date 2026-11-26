from collections.abc import Callable

from domain.eventos import EventoDominio, HospitalAsignado
from domain.puertos.salida import ObservadorEventosPort


def _recibira(e: HospitalAsignado) -> str:
    nivel = f"{e.gravedad.name}, UCI" if e.requiere_uci else e.gravedad.name
    return f"🏥 [{e.hospital_nombre}] Recibirá a {e.paciente} ({nivel}) en {e.ambulancia_id}"


_FORMATEADORES: dict[type[EventoDominio], Callable[..., str]] = {
    HospitalAsignado: _recibira,
}


class HospitalNotificadorAdapter(ObservadorEventosPort):
    """Notifica al hospital concreto que recibirá al paciente. Los demás eventos se ignoran."""

    def manejar(self, evento: EventoDominio) -> None:
        formateador = _FORMATEADORES.get(type(evento))
        if formateador is not None:
            print(formateador(evento))
