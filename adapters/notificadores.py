from domain.ports import ObservadorEmergenciaPort

class HospitalNotificadorAdapter(ObservadorEmergenciaPort):
    """Adaptador de Salida: Notifica a la sala de urgencias del hospital."""
    def notificar(self, mensaje: str) -> None:
        print(f"🏥 [HOSPITAL RECEPTOR] {mensaje}")


class AuditoriaLogAdapter(ObservadorEmergenciaPort):
    """Adaptador de Salida: Registra trazabilidad en log de auditoría."""
    def notificar(self, mensaje: str) -> None:
        print(f"📋 [LOG AUDITORÍA]     {mensaje}")
