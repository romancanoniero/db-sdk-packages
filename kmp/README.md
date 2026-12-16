# db-kmp-sdk

Cliente Kotlin Multiplatform para leer, escribir y observar datos en tiempo real a través de un gateway WebSocket. La versión **0.1.2** se instala desde [Maven en GitHub Pages](https://romancanoniero.github.io/db-sdk-packages/) en Android, iOS, JVM y Kotlin/JS. Podés compilar la aplicación sin clonar este repositorio ni configurar credenciales de GitHub.

[Verificar la instalación](#verificar-la-instalación) · [Portal de paquetes](https://romancanoniero.github.io/db-sdk-packages/) · [SHA-256 de la versión 0.1.2](https://romancanoniero.github.io/db-sdk-packages/maven/releases/0.1.2.sha256)

## Instalación rápida

En `settings.gradle.kts`, integrá este repositorio en el bloque de resolución de dependencias existente. El filtro mantiene las demás bibliotecas en sus repositorios habituales.

```kotlin
dependencyResolutionManagement {
    repositories {
        google()
        mavenCentral()
        maven {
            url = uri("https://romancanoniero.github.io/db-sdk-packages/maven/")
            content {
                includeModuleByRegex("io[.]github[.]romancanoniero", "db-(core|database|shadow)(-.*)?")
            }
        }
    }
}
```

En el `build.gradle.kts` del módulo compartido, agregá la dependencia a `commonMain`.

```kotlin
kotlin {
    sourceSets.commonMain.dependencies {
        implementation("io.github.romancanoniero:db-database:0.1.2")
    }
}
```

`db-database` incluye la API de `db-core`. Si seguís usando 0.1.0, revisá la [nota sobre el reloj](#compatibilidad-del-reloj).

## Primera lectura

La aplicación necesita la URL de un gateway compatible con el protocolo del SDK y una función que obtenga el token vigente del usuario. Usá la URL WebSocket del gateway, por ejemplo `wss://api.example.org/db`. La URL Maven solo sirve para descargar la biblioteca. En Android, declará el permiso de Internet en la aplicación.

```xml
<uses-permission android:name="android.permission.INTERNET" />
```

En `commonMain`, inicializá el cliente una vez al comenzar la sesión. Invocá `leerTitulo` desde una corrutina. Cambiá `publicaciones/demo` por una ruta de prueba que el usuario pueda leer.

```kotlin
import com.iyr.db.core.DbApp
import com.iyr.db.core.DbOptions
import com.iyr.db.database.DbDatabase

fun abrirSesion(endpoint: String, obtenerToken: suspend () -> String?): DbDatabase {
    val app = DbApp.initialize(DbOptions(endpoint = endpoint, tokenProvider = obtenerToken))
    return DbDatabase.getInstance(app)
}

suspend fun leerTitulo(db: DbDatabase): String? {
    val datos = db.getReference("publicaciones/demo").get()
    return datos.child("titulo").getValue() as? String
}
```

Para un nodo con `{"titulo":"Mi primera publicación"}`, la función devuelve `"Mi primera publicación"`. Un resultado nulo puede indicar que falta el campo, que su tipo es distinto o que la lectura no devolvió datos. Verificá también la sesión y los permisos.

## Escribir y observar cambios

Este ejemplo modifica únicamente el campo `titulo`. El resultado de escritura permite mostrar un error si el servidor rechaza el cambio. Usá una ruta de pruebas con permiso de escritura.

```kotlin
import com.iyr.db.database.DatabaseResult
import com.iyr.db.database.DbDatabase

suspend fun guardarTitulo(db: DbDatabase, titulo: String) {
    val resultado = db.getReference("publicaciones/demo")
        .updateChildren(mapOf("titulo" to titulo))
    when (resultado) {
        is DatabaseResult.Success -> Unit
        is DatabaseResult.Error -> error(resultado.message)
    }
}
```

El siguiente observador devuelve una función de cancelación. Guardala al abrir la pantalla y ejecutala cuando deje de mostrarse. Cerrá la conexión compartida con `db.close()` al terminar la sesión.

```kotlin
import com.iyr.db.database.DataSnapshot
import com.iyr.db.database.DatabaseError
import com.iyr.db.database.DbDatabase
import com.iyr.db.database.ValueEventListener

fun observarTitulo(
    db: DbDatabase,
    mostrar: (String?) -> Unit,
    informarError: (String) -> Unit
): () -> Unit {
    val ref = db.getReference("publicaciones/demo/titulo")
    val listener = object : ValueEventListener {
        override fun onDataChange(snapshot: DataSnapshot) {
            mostrar(snapshot.getValue() as? String)
        }

        override fun onCancelled(error: DatabaseError) {
            informarError(error.getMessage())
        }
    }
    ref.addValueEventListener(listener)
    return { ref.removeEventListener(listener) }
}
```

## Módulos

| Dependencia | Para qué se usa |
| --- | --- |
| `db-core` | Define `DbApp`, el endpoint y el proveedor de tokens. |
| `db-database` | Ofrece referencias, consultas, lecturas, escrituras y suscripciones. Incluye `db-core`. |
| `db-shadow` | Permite comparar dos fuentes durante una migración. Incluye `db-database`. |

**Cambios en 0.1.2**. Las lecturas con `get()` lanzan `DatabaseException` si el gateway devuelve un error o no responde en 10 segundos. Una lectura exitosa puede devolver un nodo vacío. En `db-shadow`, revisá `report.secondaryError` antes de contar coincidencias. Si tiene un valor, el resultado es indeterminado y `describe()` indica `SHADOW_UNAVAILABLE`. También se sincronizó el acceso a las suscripciones concurrentes, incluidas las de iOS.

El plazo de 10 segundos también se aplica a la confirmación de escrituras. Si vence, comprobá el estado remoto antes de reintentar. Una operación sin confirmar todavía podría ejecutarse.

## Renovación del token y caché opcional

Si tu proveedor permite renovar credenciales, pasale el valor de `forceRefresh`. El SDK puede pedir un token nuevo al restablecer la sesión. El constructor que toma una función sin argumentos sigue disponible.

```kotlin
import com.iyr.db.core.DbOptions

fun opcionesDeSesion(
    endpoint: String,
    directorioPrivado: String?,
    obtenerToken: suspend (Boolean) -> String?
): DbOptions = DbOptions.Builder()
    .setEndpoint(endpoint)
    .setTokenProvider { forceRefresh -> obtenerToken(forceRefresh) }
    .setPersistenceDir(directorioPrivado)
    .build()
```

Pasá `null` para mantener los datos en memoria. En Android, iOS y JVM, si activás la caché en disco, usá una carpeta privada distinta para cada cuenta y servidor. El archivo contiene datos de consultas en JSON sin cifrado adicional. Evitá incluirlo en copias de seguridad o en Git. Al cambiar de usuario, cerrá el cliente anterior y creá otra sesión con un directorio propio. En Kotlin/JS no se escribe en disco.

`keepSynced(true)` mantiene la suscripción incluso sin observadores. Desactivalo con `keepSynced(false)` cuando ya no lo necesites. Para pausar y reanudar la conexión usá `goOffline()` y `goOnline()`. La caché puede contener datos anteriores. No hay una cola durable de escrituras ni garantía de lectura sin conexión.

### Compatibilidad del reloj

Desde **0.1.1** el SDK usa `kotlin.time.Clock` para crear identificadores. Si venís de `0.1.0`, actualizá tanto la URL del repositorio como la versión de los módulos. Para proyectos que deban conservar la API anterior también se incluye 0.1.0, reconstruida desde el código de la primera distribución, con metadatos de consumo sin fuentes. Si tu proyecto fija sumas de verificación, comprobá los nuevos paquetes antes de aceptarlos.

El generador de identificadores de `push()` en **0.1.0** usa `kotlinx.datetime.Clock`. Si tu proyecto ya usa la serie 0.7.x y aparece un error de enlace con esa clase, una opción es fijar la edición de compatibilidad en `commonMain.dependencies` y comprobar las demás dependencias del proyecto.

```kotlin
implementation("org.jetbrains.kotlinx:kotlinx-datetime") {
    version { strictly("0.7.1-0.6.x-compat") }
}
```

Si Gradle ya resuelve una versión compatible, omití ese ajuste. La adaptación solo corresponde al generador de la versión anterior.

## Consultar con filtros

Reemplazá el endpoint de ejemplo y pasá una función que devuelva el token vigente. Inicializá una única instancia por sesión. Para observar datos a lo largo de varias pantallas, conservá esa instancia y cerrala al salir de la sesión.

```kotlin
import com.iyr.db.core.DbApp
import com.iyr.db.core.DbOptions
import com.iyr.db.database.DbDatabase

suspend fun consultarUnaVez(
    endpoint: String,
    obtenerToken: suspend () -> String?
): List<String> {
    val app = DbApp.initialize(DbOptions(endpoint, obtenerToken), name = "consulta-demo")
    val db = DbDatabase.getInstance(app)
    return try {
        val resultado = db.getReference("publicaciones")
            .orderByChild("estado")
            .equalTo("visible")
            .limitToFirst(10L)
            .addListenerForSingleValueEvent()
        resultado.getChildren().mapNotNull { it.child("titulo").getValue() as? String }
    } finally {
        db.close()
    }
}
```

Una consulta sobre un nodo que contenga `{"a":{"titulo":"Hola","estado":"visible"}}` devuelve `listOf("Hola")`. Usá esta función para una consulta aislada, sin llamadas simultáneas con el mismo nombre de aplicación. En Android declará `android.permission.INTERNET` en el manifiesto. Consultá los [ejemplos de escritura y suscripción](#escribir-y-observar-cambios).

## Verificar la instalación

1. En la aplicación verificá que la versión resuelta sea `0.1.2`. Revisá las sustituciones de `includeBuild`, rutas al SDK y configuraciones de tipo `project(...)`. Una sustitución puede ocultar que falta la dependencia remota.
2. Compilá los destinos que usa tu aplicación sin la sustitución local. Para un módulo Android llamado `composeApp` podés ejecutar `./gradlew :composeApp:assembleDebug`. En iOS ARM64 con simulador, usá `./gradlew :composeApp:compileKotlinIosSimulatorArm64`. Adaptá el nombre del módulo.
3. Probá una lectura y una escritura en un entorno de prueba antes de retirar la copia local. Guardá aparte las ramas o archivos que no estén en GitHub.

Las sumas de verificación de los binarios y los metadatos están disponibles para [0.1.2](https://romancanoniero.github.io/db-sdk-packages/maven/releases/0.1.2.sha256), [0.1.1](https://romancanoniero.github.io/db-sdk-packages/maven/releases/0.1.1.sha256) y [0.1.0](https://romancanoniero.github.io/db-sdk-packages/maven/releases/0.1.0.sha256).

## Diagnóstico

| Síntoma | Qué revisar |
| --- | --- |
| Gradle busca `0.1.0-SNAPSHOT` | Actualizá el catálogo o la dependencia a `0.1.2`. |
| La compilación pide una carpeta del SDK | Comprobá las propiedades de Gradle, las variables de entorno y `includeBuild`. |
| No aparece la variante iOS o Android | Verificá que el filtro admita sufijos como `-iosarm64` y `-android`. |
| La biblioteca se descarga pero la consulta falla | Revisá la URL `wss://`, el token, los permisos sobre la ruta y la conectividad del dispositivo. |
