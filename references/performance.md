# Rendimiento

Fija antes de optimizar el escenario reproducible, resolución, dispositivo, perfil gráfico y objetivo. Para 60 fps hay unos 16,7 ms por fotograma y para 30 fps unos 33,3 ms. Registra el tiempo habitual y los peores tramos, además de picos de memoria, VRAM, carga y número de actores. Distingue primer arranque de recorrido en caliente.

Mide un paquete Development con stat unit, stat gpu, Unreal Insights o el perfilador apropiado. Separa hilo de juego, render y GPU antes de cambiar nada. Repite el recorrido con la misma cámara y carga. Comprueba navegación, actualizaciones de IA, animaciones lejanas, transparencias, sombras, materiales, streaming y compilación de shaders. Compara medidas y capturas lado a lado. Conserva la legibilidad y el comportamiento cuando baje la calidad.
