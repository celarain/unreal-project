# Wiki y diario

Trabaja desde la carpeta hermana terminada en `-wiki`. Lee `config.json` para el puerto, idioma e identificador. Usa el puerto asignado al proyecto y abre la dirección local. Comprueba antes si la wiki ya está activa. Lanza el servidor en segundo plano, sin ocupar la pantalla del usuario, y confirma que responde en loopback. Ejemplo de comandos para una sesión local con el puerto 8876 y la tarjeta 42.

```powershell
python -B tools/wiki_server.py 8876
python -B tools/card.py list
python -B tools/card.py new --lane gameplay --title "Probar una esquiva con mando" --milestone H1 --state doing --quote "Petición literal"
python -B tools/card.py note --help
python -B tools/card.py move 42 review --front --proof img/esquiva.png --caption "Recuperación tras la esquiva" --note "Se probó con mando en el mapa de inicio"
```

El servidor se ejecuta en su propio proceso. Consulta las opciones de la copia local antes de automatizar cambios. Usa siempre la CLI para mover o adjuntar pruebas sin sobrescribir `cards.json`. La revisión se lee en `/journal/index.html`, el tablero en `/journal/board.html`. La portada enlaza a ambos. Comprueba y conserva extensiones propias del juego como atlas o bestiarios. Haz que toda vista especializada permita volver al diario.

Conserva las decisiones aprobadas, fecha y cita por separado de las propuestas. Actualiza Vision, ShipBoard, Status, las reglas y el plan solo si cambia su contenido. Copia a la wiki las pruebas duraderas con un pie que aclare qué muestran. Antes del commit prueba rutas, navegación, búsqueda y legibilidad en móvil y escritorio. Evita incluir datos de cuenta, capturas del escritorio, cachés o partidas reales.
