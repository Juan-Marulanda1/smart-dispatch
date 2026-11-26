# Smart Dispatch - Motor de Triaje y Despacho de Emergencias Médicas

Proyecto Final 1 - Asignatura: Arquitectura Cliente Servidor.

## Estructura del Proyecto (Arquitectura Hexagonal)
- `domain/`: Entidades puras (`Emergencia`, `Ambulancia`), Patrón `State`, Patrón `Strategy` y Puertos (`Ports`). Sin dependencias externas.
- `application/`: Caso de uso principal (`DespachoService`) que coordina el flujo y notifica mediante el Patrón `Observer`.
- `adapters/`: Implementaciones concretas (`MemoriaRepositorioAdapter`, `HospitalNotificadorAdapter`, `AuditoriaLogAdapter`).
- `main.py`: Punto de entrada y ensamblaje por inyección de dependencias.

## Ejecución
```bash
python main.py
```
