# SDK de datos en tiempo real

Este repositorio distribuye paquetes compilados e instrucciones para usarlos sin credenciales de GitHub. Para acceder a los datos necesitás la dirección de un gateway compatible y el token de tu aplicación.

## TypeScript y JavaScript

```sh
npm install --save-exact https://romancanoniero.github.io/db-sdk-packages/npm/ian-db-web-sdk-0.2.6.tgz
```

Importá el paquete con el nombre `@ian/db-web-sdk`. El ejemplo comprueba la instalación sin llamar a un servidor.

```ts
import { createWebDatabase, ref } from '@ian/db-web-sdk';

const db = createWebDatabase({ endpoint: 'wss://example.invalid/db' });
console.log(ref(db, 'publicaciones/demo').key); // demo
db.close();
```

[Instalación, lecturas, escritura, filtros y suscripciones](web/README.md) · [Descargar el paquete](https://romancanoniero.github.io/db-sdk-packages/npm/ian-db-web-sdk-0.2.6.tgz) · [SHA-256](npm/ian-db-web-sdk-0.2.6.tgz.sha256)

Si ya usás el paquete con una ruta `file:vendor`, reemplazala por la URL anterior y guardá la nueva versión del archivo de bloqueo de npm. El paquete contiene JavaScript y tipos. No se requiere clonar el proyecto original.
