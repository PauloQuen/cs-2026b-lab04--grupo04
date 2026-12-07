# Lista de Verificación para Revisar Código Asistido por IA (ChacraSmart Majes)

- [ ] El cambio implementa **solo** la tarea pedida en `tasks.md` y cumple todos los escenarios Gherkin de `spec.md`.
- [ ] Las pruebas se escribieron antes del código y fallaron inicialmente (TDD Rojo -> Verde); ninguna prueba existente fue modificada para pasar.
- [ ] Reutiliza las reglas y funciones del dominio existente (`operaciones_campo.py`, `politicas.py`) en lugar de duplicar lógica de negocio.
- [ ] Ninguna dependencia nueva fuera de `calidad/dependencias_aprobadas.txt` (verificada contra *slopsquatting*).
- [ ] Sin `shell=True`, `eval`, `exec`, `pickle`, rutas/SQL construidos con datos externos, ni secretos o PII reales.
- [ ] Cumple QA-01 / ADR-003 (ningún turno supera 60 min y no existen superposiciones de riego en el mismo sector/parcela).
- [ ] El equipo entiende y puede explicar cada línea antes de fusionar.
- [ ] Las **8/8 compuertas de calidad** (`python calidad/verificar.py ...`) pasan en verde en GitHub Actions.
- [ ] El commit o Pull Request indica explícitamente la asistencia de IA (`Asistencia-IA: ...`).
