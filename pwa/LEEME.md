# Las Catalinas: app propia (Firebase)

App web instalable en el celular ("Agregar a pantalla de inicio"), sin cuenta de Claude.
Sale de la misma app del artifact (`../app/index.html`): `build.py` la adapta y arma `public/`.

## Qué hay
- `src/app.js`: conexión a Firebase, ingreso con usuario + PIN de 6 números, alta de usuarios (Panel > Ajustes, solo Dirección), trabajo sin señal.
- `src/setup.js` → `public/setup.html`: crea el primer usuario de Dirección (solo `gdl` o `matias`) y carga `datos-iniciales.json`.
- `firestore.rules`: reglas por perfil. Sin usuario no se lee nada. Reparto solo registra visitas a su nombre, marca pedidos entregados y confirma su carga; no toca precios, configuración ni caja. Ventas y depósito cargan ventas del local. Caja y usuarios: solo Dirección.
- `datos-iniciales.json`: copia de los datos del artifact (rehacerla el día que se pase, para no perder lo cargado).

## Puesta en marcha (una sola vez)
1. Proyecto de Firebase (plan Spark, gratis, sin tarjeta). Activar **Authentication > Correo/contraseña** y **Firestore** (región southamerica-east1).
2. Registrar una app web y pegar su configuración en `public/firebase-config.js`.
3. `npm i -g firebase-tools` (o `npx firebase-tools@14` con Java 21), `firebase login`, `firebase use <proyecto>`.
4. `firebase deploy --only firestore:rules,hosting`.
5. Abrir `https://<proyecto>.web.app/setup.html`: crear `gdl` con su PIN y cargar `datos-iniciales.json`. (Hecho el 22/12. Después se cerró en las reglas: ya nadie puede darse de alta solo como Dirección; a Matías lo crea GDL desde Ajustes.)
6. Entrar a `https://<proyecto>.web.app`, Panel > Ajustes > Usuarios: crear a Mili, Nico (tío), Nico y Miqueas.
7. En cada celular: abrir el link en Chrome (Android) o Safari (iPhone) y "Agregar a pantalla de inicio".

## PIN
Cada persona cambia el suyo con el botón **Cambiar PIN** (al lado de Salir): pide el PIN actual y el nuevo dos veces. Si alguien se olvida el PIN, Dirección desactiva ese usuario en Ajustes y le crea otro.

## Para cambiar algo
Se edita `../app/index.html` (la app del artifact) y se corre `python3 build.py` y se publica: en Cloud Shell `cd ~/lca/pwa && git pull && python3 publicar.py` (o `firebase deploy --only hosting` donde haya firebase login).
Para armar: `npm i firebase esbuild` en esta carpeta (o `LC_NODE_DIR=<carpeta con node_modules>`), y Python con Pillow.

## Probado (22/12, emulador de Firebase)
Alta de dirección y carga de 99 documentos; un usuario no fundador no puede darse de alta; PIN incorrecto rechazado;
alta de Nico, Mili y Nico (tío) desde Ajustes; Nico ve solo Inicio y Reparto con sus 41 clientes y registra una entrega;
Nico no puede cambiar precios, configuración, caja ni cargar movimientos a nombre de otro; Mili carga una venta del local y no cambia precios.

## Cargar con foto (`#foto`, perfil ventas)
La app manda la foto a `lector/Code.gs`, un programa de Google Apps Script en la cuenta de GDL. El programa controla el usuario contra Firestore,
guarda la foto en Drive (carpeta "Las Catalinas - Fotos de listas y tickets"), la lee con Gemini y devuelve los datos. Recién cuando la persona
toca "Cargar" se escriben los pedidos o los ingresos de stock, con su propio usuario.
1. Crear un proyecto en script.google.com con `Code.gs` y `appsscript.json`, y correr `preparar` una vez para dar los permisos.
2. Propiedades del script: `GEMINI_KEY` (no va nunca al repositorio). Opcionales: `MODELO` y `TOPE_DIA` (150 fotos).
3. Implementar como aplicación web (ejecuta como el dueño, acceso de cualquier persona) y guardar la dirección `/exec` en `config/general.fotoUrl`.
4. Publicar hosting y después las reglas: ventas necesita permiso para cargar ingresos con origen `foto`.
