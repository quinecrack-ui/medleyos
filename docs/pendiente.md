# Pendiente

Cosas que bloquean o que solo puede hacer Joaquín. Al resolver una, bórrala de aquí.

## El repositorio no estaba conectado a la sesión (19-12-2026)

La sesión de Claude que preparó la fase 1 no tenía acceso a ningún repositorio con `cosign.pub` y el secreto `SIGNING_SECRET`. Todo el trabajo se hizo en una rama local (`fase-1-base`) y se guardó como paquete git en los archivos del proyecto.

Para terminar la fase 1 hace falta:

1. Crear el repositorio `quinecrack-ui/medleyos` en GitHub desde la plantilla de BlueBuild ("Use this template"), público.
2. Si no está hecho ya: generar las claves de cosign en tu equipo (`cosign generate-key-pair`), guardar `cosign.key` como secreto `SIGNING_SECRET` en Settings > Secrets and variables > Actions, y subir `cosign.pub` a la raíz. La clave privada no se pega nunca en el chat.
3. Comprobar que la app de Claude en GitHub tiene acceso a ese repositorio y añadirlo al proyecto en la configuración del proyecto.
4. Avisar en el hilo para que Claude suba la rama y abra el pull request.

## Validación de la receta sin acceso a schema.blue-build.org (19-12-2026)

Las dos recetas pasan la validación. La red de la sesión en la nube no permite `schema.blue-build.org`, de donde `bluebuild validate` descarga los esquemas. Se validó con los mismos esquemas compilados en local desde el repositorio `blue-build/schema` y una copia de `bluebuild` que los lee de ahí. Cuando el repositorio esté conectado, GitHub Actions hará la comprobación definitiva.

## Publicar los paquetes como públicos

Después de la primera compilación en `main`, cambiar la visibilidad de los paquetes `medleyos` y `medleyos-nvidia` a pública en GitHub (Packages > Package settings). Sin eso, `bluebuild generate-iso` y `bootc` necesitan credenciales para descargar la imagen.
