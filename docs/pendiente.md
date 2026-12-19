# Pendiente

Cosas que bloquean o que solo puede hacer Joaquín. Al resolver una, bórrala de aquí.

## Validación de la receta sin acceso a schema.blue-build.org (19-12-2026)

Las dos recetas pasan la validación. La red de la sesión en la nube no permite `schema.blue-build.org`, de donde `bluebuild validate` descarga los esquemas. Se validó con los mismos esquemas compilados en local desde el repositorio `blue-build/schema` y una copia de `bluebuild` que los lee de ahí. GitHub Actions hace la comprobación definitiva al compilar.

## Publicar los paquetes como públicos

Después de la primera compilación en `main`, cambiar la visibilidad de los paquetes `medleyos` y `medleyos-nvidia` a pública en GitHub (Packages > Package settings). Sin eso, `bluebuild generate-iso` y `bootc` necesitan credenciales para descargar la imagen.
