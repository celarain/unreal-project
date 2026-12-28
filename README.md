# Unreal Project

Skill de Codex para organizar un juego de Unreal Engine 5 en Windows. Incluye preproducción, plantilla C++ Game y Editor, wiki local en español o inglés, diario, tablero, trabajo por ramas, pruebas y entregas locales para Windows.

## Instalación

Con Git y Python 3.11 o posterior, ejecuta en PowerShell lo siguiente y abre una sesión nueva de Codex.

```powershell
git clone https://github.com/celarain/unreal-project.git "$HOME/.codex/skills/unreal-project"
Set-Location "$HOME/.codex/skills/unreal-project"
python -B scripts/project.py --help
```

Usa `$unreal-project` seguido de tu encargo. Para una primera prueba sin motor, sigue [Proyecto y Git](references/unreal-and-git.md) con `--concept-only`. Consulta [SKILL.md](SKILL.md) para el índice de guías y [Entrega](references/delivery.md) para ver requisitos y comandos. El flujo de compilación necesita Unreal Engine 5 instalado, un compilador C++ compatible y Windows SDK. El juego debe implementar su propio escenario automatizado para poder hacer una entrega verificada.

## Comprobaciones

```powershell
python -B scripts/test_project.py -v
python -B scripts/test_deliver.py -v
```

Las pruebas usan proyectos temporales y simulan los procesos del motor. No certifican el funcionamiento de una instalación de Unreal. La wiki funciona en loopback y las entregas se guardan en local. La sincronización externa es opcional, con GitHub CLI y autorización para los dos repositorios privados.

Comparte el enfoque de [unity-project](https://github.com/celarain/unity-project). Cada motor mantiene plantillas, compilación y controles de proyecto propios.
