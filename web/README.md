# @ian/db-web-sdk 0.2.6

Cliente WebSocket para aplicaciones web con TypeScript o JavaScript. Leé, actualizá y observá nodos en tiempo real usando un gateway compatible. El paquete contiene módulos ES y declaraciones de tipos. La instalación es pública y no requiere cuenta de GitHub.

## Instalar

Desde la carpeta de tu aplicación, ejecutá el comando con la URL completa.

```sh
npm install --save-exact https://romancanoniero.github.io/db-sdk-packages/npm/ian-db-web-sdk-0.2.6.tgz
```

El nombre de importación sigue siendo `@ian/db-web-sdk`. Si tenías una dependencia `file:vendor/ian-db-web-sdk-0.2.5.tgz`, comprobá que la URL nueva figure en `package.json` y guardá también el cambio de `package-lock.json`. Con el archivo de bloqueo actualizado, los demás equipos pueden ejecutar `npm ci`.

Para confirmar que Node puede cargar el paquete sin abrir una conexión de red, usá Node 22 y ejecutá esta prueba. El resultado esperado es `demo`.

```sh
node --input-type=module -e 'import {createWebDatabase,ref} from "@ian/db-web-sdk"; const db=createWebDatabase({endpoint:"wss://example.invalid/db"}); console.log(ref(db,"publicaciones/demo").key); db.close()'
```

## Primera lectura y escritura

Copiá este ejemplo en un módulo TypeScript de tu aplicación. Llamá a `abrir` una vez al iniciar sesión. Usá la URL WebSocket de tu gateway, por ejemplo `wss://api.example.org/db`, y un proveedor que devuelva el token del usuario. El argumento `renovar` indica si el cliente necesita un token actualizado.

```ts
import { createWebDatabase, get, onValue, ref, update } from '@ian/db-web-sdk';

export function abrir(
  endpoint: string,
  obtenerToken: (renovar: boolean) => Promise<string | null>
) {
  const db = createWebDatabase({
    endpoint,
    tokenProvider: (renovar = false) => obtenerToken(renovar),
  });
  const nodo = ref(db, 'publicaciones/demo');

  return {
    async leer() {
      const datos = await get(nodo);
      return datos.exists() ? datos.child('titulo').val() : null;
    },
    async guardar(titulo: string) {
      await update(nodo, { titulo });
    },
    observar(mostrar: (titulo: unknown) => void, informar: (e: Error) => void) {
      return onValue(nodo, datos => mostrar(datos.child('titulo').val()), informar);
    },
    cerrar() {
      db.close();
    },
  };
}
```

Probalo en una ruta de desarrollo donde tu cuenta tenga acceso. La operación `guardar` cambia el título y conserva los otros campos. Si el nodo contiene `{"titulo":"Hola"}`, `leer()` devuelve `"Hola"`.

```ts
// En el mismo módulo, después de la función abrir.
export async function probar(
  endpoint: string,
  obtenerToken: (renovar: boolean) => Promise<string | null>
) {
  const sesion = abrir(endpoint, obtenerToken);
  const cancelar = sesion.observar(console.log, console.error);
  try {
    await sesion.guardar('Hola');
    console.log(await sesion.leer());
  } finally {
    cancelar();
    sesion.cerrar();
  }
}
```

En una pantalla real, guardá `cancelar` para ejecutarla al desmontar el componente. Conservá la conexión compartida mientras dure la sesión. Si una promesa se rechaza, manejá el error antes de volver a escribir.

## Consultas y filtros

```ts
import {
  equalTo, get, limitToFirst, orderByChild, query, ref, type WebDatabase,
} from '@ian/db-web-sdk';

export async function titulosVisibles(db: WebDatabase) {
  const consulta = query(
    ref(db, 'publicaciones'),
    orderByChild('estado'),
    equalTo('visible'),
    limitToFirst(10),
  );
  const datos = await get(consulta);
  const titulos: string[] = [];
  datos.forEach(hijo => {
    const titulo = hijo.child('titulo').val();
    if (typeof titulo === 'string') titulos.push(titulo);
  });
  return titulos;
}
```

## Convivencia con Firebase

El cliente directo funciona sin importar Firebase. Para combinar dos orígenes, instalá `firebase` 10 o superior, inicializá la aplicación de Firebase y pasá su API modular y su base de datos a `createRealtimeDataClient`. La función siguiente recibe esas dependencias y el cliente WebSocket ya creado.

```ts
import { createRealtimeDataClient, type RealtimeDataClientOptions } from '@ian/db-web-sdk';

export async function leerConRouter(opciones: RealtimeDataClientOptions) {
  const cliente = createRealtimeDataClient(opciones);
  try {
    await cliente.whenRoutingReady();
    const nodo = cliente.ref(cliente.database, 'publicaciones/demo');
    return (await cliente.get(nodo)).val();
  } finally {
    cliente.stopFlagListener();
  }
}
```

Configurá `firebaseApi`, `firebaseDatabase`, `webDatabase` y, para migraciones por usuario, `currentUid`. La configuración remota se lee de `feature_flags/db_backend_routing`. Si desactivás `autoStartFlag`, proporcioná `initialConfig` o iniciá el listener antes de esperar la configuración. Al cambiar de origen, cancelá y volvé a registrar las suscripciones activas.

| Modo | Origen que recibe la aplicación |
| --- | --- |
| `FIREBASE_ONLY` | Firebase. Es el valor inicial predeterminado. |
| `SHADOW` | Firebase, con comparación de lecturas en las rutas seleccionadas. |
| `POSTGRES_FOR_MIGRATED` | Gateway para los prefijos y usuarios elegidos. El resto continúa con Firebase. |
| `POSTGRES_ONLY` | Gateway para todas las rutas de datos. |

## Problemas frecuentes

| Síntoma | Qué hacer |
| --- | --- |
| npm busca el nombre en otro registro | Instalá la URL completa del archivo `.tgz`. |
| Falta `WebSocket` durante el renderizado del servidor | Inicializá el cliente en el navegador o inyectá `webSocketFactory` en el entorno de ejecución. |
| La conexión se corta al vencer la sesión | Revisá que el proveedor pueda renovar el token. Evitá incluir credenciales fijas en el código. |
| La pantalla conserva datos al volver a primer plano | Revisá la conectividad. `db.forceReconnect()` vuelve a establecer el socket y las suscripciones. |
| La escritura se rechaza | Comprobá la autenticación y las reglas de la ruta en el gateway. El acceso público al paquete no concede acceso a los datos. |
