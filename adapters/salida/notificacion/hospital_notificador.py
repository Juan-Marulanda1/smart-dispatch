from adapters.salida.notificacion.formateadores import FORMATEADORES
from domain.eventos import EventoDominio
from domain.puertos.salida import ObservadorEventosPort


class HospitalNotificadorAdapter(ObservadorEventosPort):
    """Notifica a la sala de urgencias. Eventos sin formateador se ignoran."""

    def manejar(self, evento: EventoDominio) -> None:
        formateador = FORMATEADORES.get(type(evento))
        if formateador is not None:
            print(f"🏥 [HOSPITAL RECEPTOR] {formateador(evento)}")
