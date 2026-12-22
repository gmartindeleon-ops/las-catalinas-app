// Conexión a Firebase compartida por la app y la pantalla de configuración.
import {initializeApp} from 'firebase/app';
import {getAuth,connectAuthEmulator} from 'firebase/auth';
import {initializeFirestore,persistentLocalCache,persistentMultipleTabManager,memoryLocalCache,connectFirestoreEmulator} from 'firebase/firestore';
export const CFG=window.LC_FIREBASE||{};
export const app=initializeApp(CFG.config);
export const auth=getAuth(app);
export const fs=initializeFirestore(app,{ignoreUndefinedProperties:true,localCache:CFG.emulator?memoryLocalCache():persistentLocalCache({tabManager:persistentMultipleTabManager()})});
if(CFG.emulator){connectAuthEmulator(auth,'http://'+CFG.emulator.auth,{disableWarnings:true});const [h,p]=CFG.emulator.firestore.split(':');connectFirestoreEmulator(fs,h,+p)}
export const DOMINIO=CFG.dominioUsuarios||'lascatalinas.app';
export const emailDe=u=>String(u||'').trim().toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9._-]/g,'')+'@'+DOMINIO;
export const pinOk=p=>/^\d{6}$/.test(String(p||''));
export function secundaria(){return getAuth(initializeApp(CFG.config,'alta-'+Date.now()))}
export function conEmulador(a){if(CFG.emulator)connectAuthEmulator(a,'http://'+CFG.emulator.auth,{disableWarnings:true});return a}
