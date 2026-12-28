# Proyecto y Git

Los ejemplos usan PowerShell desde la carpeta de la skill, Git y Python 3.11+. Sustituye la raíz, el nombre y la versión por los reales. Para juegos existentes, empieza por `status` y conserva el flujo del repositorio. Antes de crear, revisa las carpetas hermanas, los permisos y el espacio.

```powershell
$raiz = "E:/Projects/unreal"
$juego = "$raiz/sample-game"
$wiki = "$juego-wiki"
python -B scripts/project.py create sample-game --root $raiz --language es --brief "Un juego sobre explorar cavernas" --concept-only
python -B scripts/project.py handoff $juego
```

Para empezar directamente con el proyecto en C++, cambia `--concept-only` por `--engine-version 5.9`. Usa `--name SampleGame` para fijar el identificador de módulo. Una imagen local y un lema para la portada se indican con `--concept RUTA --tagline TEXTO`. Revisa los archivos generados, la tarjeta inicial y los repositorios del juego y la wiki. Confirma los archivos iniciales por rutas antes de hacer worktrees. Mantén fuera de Git el directorio hermano de datos.

## Blueprints y tercera persona

Para crear un proyecto de Blueprints desde los archivos del propio motor, añade --third-person-template a la orden con la versión elegida.

```powershell
python -B scripts/project.py create harbor --root $raiz --language es --brief "Probar un rescate" --engine-version 5.9 --third-person-template D:/Epic/UE_5.9
```

Para ampliar un concepto existente, sustituye en el siguiente ejemplo la orden de scaffold por la misma orden seguida de ese argumento. Los archivos proceden de TP_ThirdPersonBP y sus tres paquetes compartidos. Verifica una revisión confirmada con python -B scripts/check_blueprint.py RUTA_JUEGO main --engine D:/Epic/UE_5.9. El programa comprueba que el mapa configurado existe en el commit y arranca el juego sin renderizado en un clon. Solo declara éxito si el proceso termina correctamente y el registro demuestra la carga del mapa. Revisa cámara, mandos, rendimiento y presentación por separado.

## Trabajo por tarjeta

Con una tarjeta ya en marcha y el árbol principal limpio, el ejemplo de la 42 es el siguiente. Evita crear una segunda rama si ya existe.

```powershell
$wt = "$raiz/_worktrees/sample-game/v0042"
git -C $juego worktree add -b card/0042 $wt main
python -B scripts/project.py scaffold $wt --engine-version 5.9
git -C $wt status --short
```

Usa `scaffold` una sola vez cuando el concepto pase a desarrollo. Verifica la instalación con `Build.version`. El inicio C++ crea los targets Game y Editor, un módulo con menú y guardado, pruebas y configuración con un mapa del motor. El mapa jugable y el control del personaje quedan para su propia tarea. Con proyectos Blueprint existentes respeta sus plugins, versión y rutas. No inyectes este módulo en un proyecto ya creado.

Revisa el diff, usa `git add -- RUTAS` y `git commit -m "0042 …" -- RUTAS` en la rama de tarjeta. Actualiza la rama frente a main con el árbol limpio, resuelve los conflictos preservando cambios ajenos y vuelve a comprobar. Integra por avance rápido. Retira solo worktrees terminados, limpios y contenidos en main. El trabajo sin confirmar se conserva.

## Editor y activos

Para una entrega sigue [Entrega](delivery.md). La carpeta del editor es un clon completo independiente en `_worktrees/sample-game-2` a `-5`. Nunca abras dos editores contra la misma copia. Consulta los turnos con `python -B scripts/turn.py show $juego`. Los procesos automatizados son silenciosos, supervisados y con límite de tiempo. Para edición interactiva explícitamente solicitada, usa un clon dedicado, confirma la ruta y guarda sus cambios en una rama recuperable antes de cualquier nuevo uso en automatización.

Versiona Source, Content, Config, el descriptor, plugins propios y los archivos de origen necesarios. Excluye Binaries, Saved, Intermediate y DerivedDataCache regenerables. Conserva binarios de plugins que dependan de su proveedor. Trata .uasset y .umap como binarios. Asigna un responsable por activo, mueve activos desde el editor, revisa referencias y redirectores y usa LFS cuando el repositorio ya lo admita. No mezcles un cambio de versión de motor con un cambio jugable.
