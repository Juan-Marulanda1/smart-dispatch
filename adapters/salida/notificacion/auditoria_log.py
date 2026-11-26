from adapters.salida.notificacion.hospital_notificador import _FORMATEADORES
from domain.eventos import EventoDominio
from domain.puertos.salida import ObservadorEventosPort


class AuditoriaLogAdapter(ObservadorEventosPort):
    """Registra trazabilidad. Eventos sin formateador se registran de forma genérica."""

    def manejar(self, evento: EventoDominio) -> None:
        formateador = _FORMATEADORES.get(type(evento))
        texto = formateador(evento) if formateador else f"[EVENTO] {type(evento).__name__}"
        print(f"📋 [LOG AUDITORÍA]     {texto}")
