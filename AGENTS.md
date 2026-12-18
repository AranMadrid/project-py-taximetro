# AGENTS.md

## Alcance
- Repositorio Python pequeño (CLI, sin build/packaging). Código principal: `taximetro.py`; tests: `test_taximetro.py`.
- Fuentes de verdad funcional: `ENUNCIADO.md` (requisitos por fases/US) y `README.md` (comportamiento actual documentado). Si hay conflicto, seguir `ENUNCIADO.md` y conservar comportamiento correcto ya implementado.

## Comandos (PowerShell, raíz del repo)
- Ejecutar app: `python taximetro.py`
- Ejecutar tests (preferido en este workspace): `.\.venv\Scripts\python.exe -m pytest -q`
- Ejecutar un test: `.\.venv\Scripts\python.exe -m pytest -q test_taximetro.py::test_parado_10_segundos`
- No hay lint/format/typecheck/CI configurados.

## Hechos del código que importan
- `taximetro.py` es un módulo único con CLI stateful: `main()` maneja el REPL/comandos (`i/p/m/f/h/a/s`); la lógica pura de precio está en `importe_tramo(segundos, estado, tarifas)`.
- Rutas runtime relativas a `taximetro.py` (`Path(__file__).parent`), no al CWD: `config.json`, `historial.csv`, `taximetro.log`.
- `cargar_tarifas()` lee `config.json` al inicio; ante archivo faltante/inválido hace fallback a `TARIFAS_POR_DEFECTO` (`0.02` parado, `0.05` movimiento) y registra warning.
- `cerrar_tramo()` usa `time.monotonic()` y muta `carrera` (`estado`, `desde`, `importe`); el inicio real de carrera se guarda en `inicio` (datetime) y `inicio_mono`.
- `guardar_carrera()` añade filas a `historial.csv` y escribe cabecera solo si el archivo no existe. `carreras_de_hoy()` filtra por fecha local `YYYY-MM-DD`.

## Reglas obligatorias de trabajo

### 1. Organización del equipo
- El **agente principal** desarrolla el proyecto siguiendo el plan de fases aprobado y los requisitos de `ENUNCIADO.md` y `README.md`.
- El **subagente `code-reviewer`** revisa el trabajo del agente principal, detecta errores y propone correcciones.
- Ambos colaboran automáticamente, sin que el usuario tenga que invocar manualmente al subagente en cada tarea.

### 2. Flujo obligatorio por fase
Para cada fase, el agente principal debe:
1. Consultar requisitos de `ENUNCIADO.md`.
2. Identificar tareas de la fase.
3. Implementar funcionalidades.
4. Crear/actualizar tests necesarios.
5. Ejecutar pruebas automatizadas.
6. Invocar al subagente `code-reviewer` para revisar el código implementado.
7. Analizar y corregir errores detectados por el subagente.
8. Ejecutar nuevamente los tests.
9. Solicitar nueva revisión al subagente si hubo correcciones.
10. Realizar commits cuando tests y revisión sean satisfactorios.
11. Informar al usuario del trabajo realizado.
12. Continuar automáticamente con la siguiente fase aprobada.

No pasar de fase si hay errores pendientes o pruebas fallidas.

### 3. Responsabilidades del subagente `code-reviewer`
- Revisar: cumplimiento del enunciado, errores de programación/lógica, seguridad/vulnerabilidades, rendimiento/optimización, arquitectura, calidad/legibilidad/mantenibilidad, buenas prácticas, cobertura/validez de tests, regresiones y gestión de errores/excepciones.
- Debe indicar archivo, línea afectada, gravedad y solución propuesta.
- **No** modifica código ni realiza commits; el agente principal aplica correcciones.

### 4. Control de errores y ciclos
- Máximo **3 ciclos** de revisión/corrección por fase.
- Si tras 3 ciclos persisten errores: detener desarrollo e informar al usuario con problema, archivos afectados, soluciones intentadas, pendientes y alternativa propuesta.
- No ocultar errores ni modificar tests solo para que pasen.
- No eliminar funcionalidades existentes que sean correctas.

### 5. Gestión de Git y commits/push automáticos
- Repositorio: `https://github.com/AranMadrid/project-py-taximetro` (remoto `origin`, rama `feature/opencode`).
- El agente principal está autorizado a realizar commits y push automáticamente (sin pedir autorización), cuando la tarea esté completada, probada y revisada.
- Después de cada tarea completada, probada y revisada: (1) commit, (2) `git push origin feature/opencode` inmediatamente, (3) comprobar publicación, (4) continuar con la siguiente tarea.
- Si la rama no existe en remoto, publicar con `git push -u origin feature/opencode`.
- Commits pequeños, coherentes y descriptivos; uno por tarea/conjunto lógico completado tras tests + revisión satisfactoria.
- Usar Conventional Commits con identificador `Ag--` después del tipo. Descripciones en español.
- Antes de cada commit: revisar `git status` y `git diff`.
- Añadir solo archivos relacionados con la tarea (no `git add .` indiscriminado). No incluir cambios previos del usuario ajenos a la tarea.
- No incluir credenciales, contraseñas, archivos temporales, logs, cachés ni entornos virtuales.
- No hacer merge, rebase ni cambios de rama sin autorización. No modificar/eliminar historial de Git.
- El subagente `code-reviewer` no realiza commits ni push.
- Formato: `tipo: Ag-- descripción del cambio`
- Ejemplos: `feat: Ag-- implementar nueva funcionalidad`, `fix: Ag-- corregir error de cálculo`, `test: Ag-- añadir pruebas unitarias`, `docs: Ag-- actualizar documentación`, `refactor: Ag-- mejorar arquitectura`, `chore: Ag-- actualizar configuración`.

### 6. Seguridad y conservación del proyecto
- Conservar funcionalidades correctas existentes y respetar requisitos originales.
- No eliminar archivos del usuario sin autorización.
- No introducir dependencias innecesarias ni exponer credenciales/información sensible.
- No modificar archivos externos al proyecto sin autorización.
- Pedir autorización antes de operaciones destructivas.
- No inventar resultados de pruebas ni revisiones.
- Si no se puede ejecutar una prueba o invocar al subagente, informar del problema y detener la fase.

### 7. Comunicación y documentación
- Comunicarse siempre en español.
- Documentar funciones/clases cuando sea necesario con comentarios claros.
- Al finalizar cada fase, presentar resumen: fase completada, funcionalidades implementadas, archivos creados/modificados, tests ejecutados y resultados, problemas detectados por el subagente, correcciones realizadas, resultado de la revisión final, commits realizados e identificadores, próxima fase.

### 8. Plan de desarrollo aprobado (orden obligatorio)
- **Fase 0**: corregir errores y alinear tests con las tarifas reales.
- **Fase 1**: completar y probar el flujo CLI (US-01 a US-04).
- **Fase 2**: configuración, logs, historial y pruebas de E/S (US-05 a US-07).
- **Fase 3**: POO, autenticación segura e interfaz gráfica no bloqueante (US-08 a US-09).
- **Fase 4**: base de datos, API, panel y Docker Compose.

## Gotchas conocidos
- `test_taximetro.py::test_parado_10_segundos` está desalineado con la tarifa real (`0.02 €/s` => 0.20€ para 10s; el test espera 0.25€). Verificar antes de cambiar código/tests.
- Tests actuales cubren solo `importe_tramo()`; no cubren CLI, config, CSV ni logging.
- Archivos locales/ignorados por git: `.venv/`, `__pycache__/`, `.pytest_cache/`, `taximetro.log`, `historial.csv`, `prueba_*.py`. No tratarlos como fuente ni commitearlos.
