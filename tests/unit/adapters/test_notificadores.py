from adapters.salida.notificacion.auditoria_log import AuditoriaLogAdapter
from adapters.salida.notificacion.hospital_notificador import HospitalNotificadorAdapter
from domain.eventos import AmbulanciaLiberada, HospitalAsignado
from tests.dobles import RelojFijo
from domain.value_objects import Gravedad


def _asignado(uci: bool) -> HospitalAsignado:
    return HospitalAsignado(
        ocurrido_en=RelojFijo().ahora(), emergencia_id="EMG-0001", hospital_id="H-1",
        hospital_nombre="Clínica del Norte", ambulancia_id="AMB-03", paciente="Carlos Pérez",
        gravedad=Gravedad.ROJO, requiere_uci=uci,
    )


def test_hospital_notifica_al_hospital_concreto(capsys):
    HospitalNotificadorAdapter().manejar(_asignado(uci=True))
    salida = capsys.readouterr().out
    assert "[Clínica del Norte] Recibirá a Carlos Pérez (ROJO, UCI) en AMB-03" in salida


def test_hospital_ignora_eventos_que_no_le_incumben(capsys):
    HospitalNotificadorAdapter().manejar(AmbulanciaLiberada(ocurrido_en=RelojFijo().ahora(), ambulancia_id="A"))
    assert capsys.readouterr().out == ""


def test_auditoria_registra_hospital_y_eventos_genericos(capsys):
    AuditoriaLogAdapter().manejar(_asignado(uci=False))
    assert "Clínica del Norte" in capsys.readouterr().out
