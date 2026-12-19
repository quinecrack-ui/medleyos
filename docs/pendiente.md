# Pendiente

Cosas que bloquean o que solo puede hacer Joaquín. Al resolver una, bórrala de aquí.

## La clave de firma es todavía la de la plantilla (19-12-2026)

El `cosign.pub` que hay en `main` es idéntico al de la plantilla de BlueBuild, es decir, la clave pública de BlueBuild y no la nuestra. Con ella, nadie podrá comprobar que las imágenes de MedleyOS las firmamos nosotros, y si `SIGNING_SECRET` contiene otra clave, la firma en `main` fallará o no coincidirá. Además, el secreto `SIGNING_SECRET` no existe o está vacío: en el flujo de Actions del PR 2 (19-12-2026) la variable `COSIGN_PRIVATE_KEY` llega vacía y BlueBuild se detiene con "Unable to find private/public key pair" antes de compilar. Hasta que no estén la clave y el secreto, ninguna compilación puede terminar.

Pasos, en tu equipo (la clave privada no sale nunca de él ni se pega en el chat):

1. Instala cosign. En Ubuntu: `sudo apt install cosign`, o descarga el binario de las versiones de [sigstore/cosign](https://github.com/sigstore/cosign/releases).
2. En una carpeta fuera del repositorio, ejecuta `cosign generate-key-pair`. Pide una contraseña: déjala vacía, porque la acción de GitHub no la usa. Crea `cosign.key` (privada) y `cosign.pub` (pública).
3. En GitHub, Settings > Secrets and variables > Actions > New repository secret. Nombre: `SIGNING_SECRET`. Valor: el contenido entero de `cosign.key`. Si ya existe, edítalo.
4. Copia `cosign.pub` a la raíz del repositorio, sustituyendo el de la plantilla, y haz commit en `main` (o pídeme que lo haga en esta rama pasándome solo el contenido de `cosign.pub`, que es público).
5. Guarda `cosign.key` en un sitio seguro fuera del repositorio. Si se pierde, se genera otra pareja y se repiten los pasos 3 y 4.

## Validación de la receta sin acceso a schema.blue-build.org (19-12-2026)

Las dos recetas pasan la validación. La red de la sesión en la nube no permite `schema.blue-build.org`, de donde `bluebuild validate` descarga los esquemas. Se validó con los mismos esquemas compilados en local desde el repositorio `blue-build/schema` y una copia de `bluebuild` que los lee de ahí. GitHub Actions hace la comprobación definitiva al compilar.

## Publicar los paquetes como públicos

Después de la primera compilación en `main`, cambiar la visibilidad de los paquetes `medleyos` y `medleyos-nvidia` a pública en GitHub (Packages > Package settings). Sin eso, `bluebuild generate-iso` y `bootc` necesitan credenciales para descargar la imagen.
