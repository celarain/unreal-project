# Arte, modelos y sonido

Guarda una referencia aprobada y una hoja de escala con color, materiales y silueta. Separa arte conceptual, fuente editable y activo importado. Anota autoría, herramienta, modelo, licencia y limitaciones de uso. Para servicios externos verifica si el resultado será público, si permite descargar y el coste antes de subir. Un ensayo en visor aún requiere malla utilizable, licencia e importación.

## Criaturas y personajes

1. Diseña vistas compatibles de la misma anatomía, cuatro apoyos separados cuando corresponda y una pose de reposo. Separa partículas, fuego, hielo y sombras del cuerpo.
2. En Blender comprueba escala contra una regla de un metro, orientación, simetría, piezas flotantes y articulaciones. Reconstruye malla alrededor de ojos, boca, hombros, caderas y cola. Revisa UV, normales y costuras. Mantén una fuente de alta resolución y una versión de juego.
3. Comparte esqueletos solo entre anatomías compatibles. Revisa raíz, jerarquía, pesos, giros extremos, contactos y deslizamiento. Prueba reposo, desplazamiento, cambio de dirección, ataque e interacción. Revisa en especial accesorios y pelo. Las animaciones necesitan un modelo articulado.
4. Importa una prueba de [Skeletal Mesh y animación por FBX](https://dev.epicgames.com/documentation/en-us/unreal-engine/fbx-skeletal-mesh-pipeline-in-unreal-engine). Valida tamaño, ejes, esqueleto, Animation Blueprint, colisiones y materiales. Comprueba desde la cámara real, bajo dos iluminaciones y en un paquete de prueba. Define LOD y resolución de texturas tras medir un grupo simultáneo.
5. Para escenarios utiliza un módulo de escala primero, siluetas claras, colisión simple y materiales reutilizables. Decide streaming y partición según distancias, coste y forma de recorrer el nivel.

## Audio

Documenta propósito, variaciones y origen. Usa el flujo de audio autorizado y la herramienta Sound para música original cuando esté disponible por defecto. Conserva fuentes y licencias. Distingue sonidos de interfaz, ambiente, diálogo y música. Prueba atenuación, concurrencia, bucles, mezcla y subtítulos. Las pruebas automáticas no deben sonar en la sesión del usuario.
