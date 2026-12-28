# Compilación y entrega local con Unreal Engine 5

Usa la ruta de la raíz del juego en los comandos. El script trabaja con una revisión de Git en el clon asignado por el turno. Si la tarjeta está en otro worktree, confirma sus cambios e indica su SHA en lugar de `main`. Para la entrega, integra primero las tarjetas terminadas en `main`.

## Comprobar el entorno

```powershell
$entrega = "$HOME/.codex/skills/unreal-project/scripts/deliver.py"
$juego = "E:/Projects/unreal/my-game"
python $entrega $juego doctor
python $entrega $juego main compile --dry-run
python $entrega $juego main package --dry-run
```

`doctor` lee el disco. Busca un único `.uproject` y los targets C++ `Source/MyGame.Target.cs` y `Source/MyGameEditor.Target.cs`. Si el proyecto sigue en fase de concepto, es normal que falten. Comprueba `Build.version`, `Build.bat`, `RunUAT.bat` y `UnrealEditor-Cmd.exe`. La detección de MSVC y Windows SDK es orientativa. La compatibilidad real se comprueba al compilar.

Para escoger el motor usa `--engine "D:/Epic/UE_5.6"` con la carpeta que contiene `Engine/` o define `UE_ROOT`. En su defecto se consulta la asociación del proyecto en el registro, el catálogo de Epic y la carpeta de instalación habitual. Las asociaciones numéricas deben coincidir en versión mayor y menor. Si es un GUID, comprueba que la instalación indicada corresponde a esa compilación.

`--dry-run` lee el commit y muestra las órdenes previstas. Si falta una instalación automática, usa `UE_ROOT` como ejemplo y muestra un aviso. El clon y la ruta de registros son ilustrativos hasta que se asigne el turno. Ni el diagnóstico ni la vista previa instalan software, crean clones, abren ventanas o reservan versiones.

## Qué ejecutar

| Encargo | Orden | Resultado |
| --- | --- | --- |
| Compilar la tarjeta | `python $entrega $juego HEAD compile` | Compila el target Editor en Development Win64 |
| Preparar paquete técnico | `python $entrega $juego main package` | Ejecuta BuildCookRun con build, cook, stage, pak, package y archive. Queda en `Builds/.staging-…/Windows/` sin activar |
| Entregar novedad o arreglo | `python $entrega $juego main feature` o `fix` | Prepara y comprueba el ejecutable. Actualiza la copia local si pasa |
| Pruebas de Automation | `python $entrega $juego main suite --tests MyGame` | Ejecuta el prefijo indicado con NullRHI. Sin filtro usa el nombre del proyecto |
| Recuperar una entrega | `python $entrega $juego --install 10` | Verifica la versión 0.0010 archivada y vuelve a activarla en local |

`--clone my-game-2` pide un clon concreto. Las acciones reales requieren Windows y usan turno, escritorio oculto y límites de tiempo. Usa rutas cortas y sin metacaracteres de cmd.exe. Un clon con cambios queda bloqueado para revisión. Si aparece `.delivery.lock` tras una interrupción, comprueba qué proceso y qué copia quedaron antes de intervenir.

Cada persona compila su tarjeta. Solo quien entrega ejecuta una prueba final por versión. Reserva `suite` para antes de publicar o cuando se pida. Revisa `Logs/<ejecución>/Report/index.json` si no hay casos, hay alguno pendiente o falla una prueba. NullRHI deja fuera la comprobación visual. Para pruebas gráficas sigue la guía de QA del proyecto.

## Contrato de la prueba final

El juego debe implementar este modo para la compilación Development. Añade al commit `Tools/batch/playtest.json` únicamente cuando esté listo.

```json
{"protocol": 1, "seconds": 180}
```

`seconds` limita cada proceso entre 10 y 900 segundos. La entrega lanza el binario de Win64 oculto, sin sonido y a 1280 × 800. Pasa `-UEProjectSmoke=<paso>`, `-UEExpectedVersion=0.0010`, `-UserDir=<perfil>`, `-UEProfile=<perfil>` y `-abslog=<archivo>`.

1. Antes de abrir cualquier partida, ajuste, cuenta o servicio en la nube, comprueba que el modo está autorizado, que ambas rutas de perfil coinciden y que todo lo persistente queda dentro de esa carpeta. Falla si hay una discrepancia. Desactiva los servicios externos en este modo.
2. En `new` comprueba la versión real del menú, inicia la partida y crea `<perfil>/Saved/SaveGames/Smoke.sav`. En `continue` carga ese archivo, prueba el cambio y guarda de nuevo.
3. En `previous` abre una copia del guardado de prueba de la última entrega activa, aislada en otro perfil. Este paso solo se omite si aún no hay una entrega activa. Conserva los originales en `<juego>-data/Playtest/NNNN.sav`. Mantén migraciones por versión de formato y rechaza guardados más nuevos sin modificarlos.
4. Si el paso ha pasado, escribe en el log una línea como `UE_SMOKE_OK new 0.0010` con el paso y la versión realmente comprobados y cierra con código cero. Ante un fallo, devuelve error. La entrega exige marcador, guardado no vacío, código cero y registros sin errores graves.

La versión de menú se lee de `ProjectVersion` en los ajustes generales. El script la fija temporalmente en `Config/DefaultGame.ini` del clon para el empaquetado. Al terminar restituye el archivo original. La plantilla mínima requiere implementar menú, guardado y la prueba antes de entregar.

## Versiones y archivos

`fix` suma 0.0001 y `feature` suma 0.0010. Los números reservados en `<juego>-data/version.txt` se consumen aunque falle el empaquetado. Mantén la misma versión en menú, diario y comunicación al usuario.

La versión aprobada queda en `<juego>-data/Builds/NNNN/` con `BUILD.json` y `MyGame-<revisión>-Windows.zip`. Se comprueba el ZIP con SHA-256. `Builds/latest/MyGame.exe` es la ruta estable. `FROM.txt` identifica el origen y `<juego>-wiki/windows.json` permite servir la versión en la wiki local. Si falla la prueba, la copia activa anterior permanece. Si falla solo la activación de un archivo válido, cierra el juego cuando corresponda y usa `--install`. No se envía nada a la red, tiendas ni dispositivos con estas órdenes.

Consulta las guías de Epic de [BuildCookRun](https://dev.epicgames.com/documentation/en-us/unreal-engine/build-operations-cooking-packaging-deploying-and-running-projects-in-unreal-engine), [Automation](https://dev.epicgames.com/documentation/en-us/unreal-engine/run-automation-tests-in-unreal-engine) y [UserDir](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Core/FPaths/CustomUserDirArgument).
