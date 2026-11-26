"""Datos semilla: flota y hospitales FICTICIOS con coordenadas del área de Pereira/Dosquebradas."""
from domain.entidades.ambulancia import Ambulancia
from domain.entidades.hospital import Hospital
from domain.value_objects import Especialidad, TipoAmbulancia, Ubicacion

E = Especialidad


def flota_inicial() -> list[Ambulancia]:
    return [
        Ambulancia("AMB-01", TipoAmbulancia.BASICA, Ubicacion(4.8143, -75.6946)),
        Ambulancia("AMB-02", TipoAmbulancia.MEDICALIZADA, Ubicacion(4.8394, -75.6700)),
        Ambulancia("AMB-03", TipoAmbulancia.MEDICALIZADA, Ubicacion(4.8087, -75.7050)),
        Ambulancia("AMB-04", TipoAmbulancia.BASICA, Ubicacion(4.8330, -75.6780)),
        Ambulancia("AMB-05", TipoAmbulancia.BASICA, Ubicacion(4.8000, -75.6900)),
        Ambulancia("AMB-06", TipoAmbulancia.MEDICALIZADA, Ubicacion(4.8250, -75.7150)),
        Ambulancia("AMB-07", TipoAmbulancia.BASICA, Ubicacion(4.7950, -75.7050)),
    ]


def hospitales_iniciales() -> list[Hospital]:
    return [
        # Cercano a Dosquebradas, sin UCI: un ROJO de la zona NO debe terminar aquí.
        Hospital("HOS-01", "Clínica del Norte", Ubicacion(4.8350, -75.6800),
                 frozenset({E.GENERAL, E.TRAUMA}), camas_disponibles=10, camas_uci_disponibles=0),
        Hospital("HOS-02", "Hospital Central del Eje", Ubicacion(4.8133, -75.6961),
                 frozenset({E.GENERAL, E.CARDIOLOGIA, E.NEUROLOGIA}),
                 camas_disponibles=8, camas_uci_disponibles=3),
        Hospital("HOS-03", "Clínica Pediátrica Arcoíris", Ubicacion(4.8050, -75.7100),
                 frozenset({E.GENERAL, E.PEDIATRIA}), camas_disponibles=4, camas_uci_disponibles=1),
        Hospital("HOS-04", "Centro de Quemados del Sur", Ubicacion(4.7900, -75.7000),
                 frozenset({E.GENERAL, E.QUEMADOS, E.TRAUMA}),
                 camas_disponibles=3, camas_uci_disponibles=2),
        # Hospital lleno: nunca debe ser elegido.
        Hospital("HOS-05", "Clínica La Pradera", Ubicacion(4.8200, -75.7200),
                 frozenset({E.GENERAL}), camas_disponibles=0, camas_uci_disponibles=0,
                 capacidad_camas=6, capacidad_uci=1),
    ]
