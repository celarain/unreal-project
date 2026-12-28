# Del concepto al juego

Empieza por la decisión que debe sentir el jugador, una acción controlable y su consecuencia. Define un recorrido pequeño de principio a fin y un criterio de éxito. Valida una criatura, zona u objeto completo antes de multiplicar contenido. Registra lo elegido, las alternativas y las preguntas abiertas.

En Unreal, separa reglas comprobables en C++ de presentación y ajuste en Blueprint donde encaje con el proyecto. Mantén en los componentes el comportamiento reutilizable, en Data Assets las definiciones y en las instancias el estado mutable. Usa identificadores estables independientes de los nombres visibles. Evita búsquedas globales por fotograma y referencias duras a todo el catálogo. Prefiere eventos y cargas acotadas.

Prueba en aislamiento la transición de estados, límites de inventario, interrupciones y recuperación. Si una regla requiere reproducción exacta, define paso, orden y semilla y compruébalos en pruebas. La física no garantiza por sí sola determinismo. Separa versión de guardado y versión de build. Guarda por ID, comprueba migración desde una copia anterior y conserva intactos los datos incompatibles. En multijugador aprobado decide quién tiene autoridad, valida las órdenes relevantes y prueba varios clientes con latencia y reconexión.
