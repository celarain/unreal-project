---
name: unreal-project
description: Create, design, resume, coordinate, test and deliver Unreal Engine 5 games in Windows workspaces. Use for UE5, .uproject, C++, Blueprints, creature animation, UMG, Unreal build, cook, packaging, gameplay design, or a project's bilingual wiki, journal, review board, Git worktrees and local releases. Also supports concept-only preproduction before creating the Unreal project.
---

# Unreal Project

Este flujo funciona desde una terminal y con cualquier agente que pueda leer archivos. Toma la carpeta de este SKILL.md como raíz de la skill. No presupongas un cliente, un directorio de instalación o un servicio de chat. Contesta en el idioma del usuario. Mantén en el repositorio de cada juego su dirección artística, alcance y decisiones. Lee primero las instrucciones de su `AGENTS.md`, la visión, el hito y las reglas aplicables de la wiki. Respeta las adaptaciones del proyecto y las instrucciones del usuario.

## Primero, ubica el trabajo

1. Identifica el juego, la rama y el alcance. Desde la carpeta de la skill ejecuta `python -B scripts/project.py handoff RUTA_JUEGO` y `python -B scripts/project.py status RUTA_JUEGO`. Un proyecto en concepto puede tener wiki y diario antes del primer .uproject. En proyectos externos que no tengan esa estructura, respeta su organización y sus herramientas.
2. Lee la guía del área. Conserva los cambios ajenos, las partidas y los ajustes de quien juega. Los datos están en una carpeta hermana fuera de Git. No arranques el editor para responder una consulta o modificar la wiki.
3. En este flujo registra el encargo en una tarjeta, trabaja en su rama y entrega pruebas reproducibles. Distingue entre una ilustración, una simulación, una compilación y una partida comprobada. Informa de los límites concretos y del próximo paso que dependa del usuario.
4. Si el encargo termina en una entrega, verifica el resultado en el destino y actualiza la wiki y el diario. Cualquier envío externo, publicación, compra u operación sobre cuentas requiere el alcance autorizado por el usuario.

## Selecciona la fase

- Si te preguntan por el estado, inspecciona el repositorio y las pruebas sin iniciar producción nueva.
- Para un concepto nuevo usa `create --concept-only`. Añade el motor en la tarjeta de producción, respetando el cuaderno y la wiki. Para un proyecto nuevo con motor elige versión instalada, tipo y carpeta según el encargo.
- Para un juego Blueprint que use la plantilla de tercera persona verifica la carga con `scripts/check_blueprint.py`. Para C++ consulta `scripts/deliver.py RUTA_JUEGO doctor`. Las verificaciones sin interfaz dejan pendientes los controles, el aspecto y el sonido.
- Ante un fallo, reproduce el caso más pequeño, guarda evidencia y comprueba el arreglo. Antes de una entrega distingue el candidato en pruebas de la última versión activa.
- Si solo necesitas reanudar, lee la tarjeta y la última prueba disponible. La salida JSON de handoff sirve para cualquier herramienta. Un cambio de cliente conserva la misma wiki y los mismos repositorios.

## Elige la guía antes de actuar

| Trabajo | Guía |
| --- | --- |
| Crear un proyecto, convertir un concepto, worktrees, editor, Git | [Proyecto y Git](references/unreal-and-git.md) |
| Encargos, coordinación, revisión y pruebas | [Equipo](references/team.md) |
| Diario, tablero, portada, evidencias, servidor | [Wiki](references/wiki.md) |
| Idea, prototipo, código, Blueprint, guardados y red | [Diseño](references/design.md) |
| Modelado, animación, importación, materiales y sonido | [Arte y sonido](references/art-and-sound.md) |
| UMG, lectura y accesibilidad | [Interfaz](references/interface.md) |
| Traducción y textos | [Idiomas](references/languages.md) |
| Entrada, mando y dispositivos portátiles | [Steam Deck](references/steam-deck.md) |
| Medición y presupuestos de rendimiento | [Rendimiento](references/performance.md) |
| Diagnóstico, compilación, Automation, paquetes, versión y recuperación | [Entrega](references/delivery.md) |
| Espacio, cachés y registros | [Almacenamiento](references/storage.md) |
| Copias remotas y distribución | [Publicación](references/publishing.md) |
| Recuperar contexto o pasar el trabajo | [Relevo](references/handoff.md) |
