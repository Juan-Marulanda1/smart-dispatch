"""Datos semilla: flota con coordenadas reales del área de Pereira."""
from domain.entidades.ambulancia import Ambulancia
from domain.value_objects import TipoAmbulancia, Ubicacion


def flota_inicial() -> list[Ambulancia]:
    return [
        Ambulancia("AMB-01", TipoAmbulancia.BASICA, Ubicacion(4.8143, -75.6946)),
        Ambulancia("AMB-02", TipoAmbulancia.MEDICALIZADA, Ubicacion(4.8394, -75.6700)),
        Ambulancia("AMB-03", TipoAmbulancia.MEDICALIZADA, Ubicacion(4.8087, -75.7050)),
    ]
