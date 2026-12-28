# Espacio y registros

Ejecuta `python -B scripts/project.py storage RUTA_JUEGO` para medir ocupación. `python -B scripts/project.py clean RUTA_JUEGO --days 30` lista los registros antiguos de Saved/Logs de los clones locales, en simulación. Con autorización, `--apply` los mueve a una carpeta fechada y recuperable de datos fuera de Git. Esto ordena los clones pero no libera espacio hasta que se retire la copia.

No limpies con el editor abierto o una entrega en marcha. Conserva las capturas elegidas, paquetes, partidas, configuraciones, fuentes y trabajo pendiente. Un clon de editor se puede regenerar solo cuando esté limpio, sin turnos, y se haya verificado su origen y su revisión. Revisa el espacio de DerivedDataCache e Intermediate del proyecto por separado. Evita limpiar la caché compartida de todo el equipo por una sola tarea.
