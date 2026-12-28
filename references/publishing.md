# Publicación y copias

Una entrega local se verifica siguiendo [Entrega](delivery.md). Subir un proyecto, desplegar una build en otra máquina o abrir un repositorio a terceros son acciones independientes. Comprueba la autorización y el destino antes de transferir archivos. Mantén privadas las fuentes del juego y la wiki salvo decisión expresa.

Para sincronización privada ya autorizada, revisa las dos ramas, ambos orígenes, la cuenta de gh, los commits salientes, las licencias y el tamaño de los binarios. El comando `python -B scripts/sync_private.py RUTA_JUEGO` puede crear dos repositorios privados y subir ambas ramas. No lo uses para subir la skill ni un único repositorio. Revisa los SHA remotos tras cada operación y comunica si solo una de las copias llegó.

Para distribución del juego valida versión, clasificación, identidad, permisos de terceros, privacidad, créditos, configuración Shipping, instalación limpia, actualización desde una copia, controles, idiomas y reversión. No incluyas tokens, herramientas internas, datos de prueba o fuentes sin licencia. Una prueba Development por sí sola no certifica una versión comercial.
