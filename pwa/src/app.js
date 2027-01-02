// Adaptador: da a la app la misma interfaz de datos que usaba como artifact, pero sobre Firebase.
import {auth,fs,emailDe,pinOk,secundaria,conEmulador} from './fb.js';
import {signInWithEmailAndPassword,signOut,onAuthStateChanged,createUserWithEmailAndPassword,EmailAuthProvider,reauthenticateWithCredential,updatePassword} from 'firebase/auth';
import {collection,doc,onSnapshot,setDoc,updateDoc,deleteDoc,getDoc,getDocs,query,where} from 'firebase/firestore';

const ESPERA=2500; // sin señal, la escritura queda en cola y la app sigue
const escribir=p=>Promise.race([p,new Promise(r=>setTimeout(r,ESPERA))]);
const snapDoc=s=>({id:s.id,exists:s.exists(),data:()=>s.data(),metadata:s.metadata});
const docApi=path=>({id:path.split('/').pop(),path,
 set:d=>escribir(setDoc(doc(fs,path),d)),update:d=>escribir(updateDoc(doc(fs,path),d)),delete:()=>escribir(deleteDoc(doc(fs,path))),
 get:async()=>snapDoc(await getDoc(doc(fs,path))),
 onSnapshot:(cb,err)=>onSnapshot(doc(fs,path),s=>cb(snapDoc(s)),err)});
const colApi=path=>({path,
 doc:id=>docApi(id?path+'/'+id:doc(collection(fs,path)).path),
 add:async d=>{const r=doc(collection(fs,path));await escribir(setDoc(r,d));return docApi(r.path)},
 onSnapshot:(cb,err)=>verCol(collection(fs,path),cb,err),
 // filtro por igualdad (lo usan los repartidores: solo su camioneta)
 where:(campo,valor)=>({onSnapshot:(cb,err)=>verCol(query(collection(fs,path),where(campo,'==',valor)),cb,err)})});
function verCol(q,cb,err){return onSnapshot(q,{includeMetadataChanges:true},s=>cb({docs:s.docs.map(snapDoc),size:s.size,empty:s.empty,metadata:s.metadata,docChanges:()=>[]}),err)}
const dbApi={collection:colApi,doc:docApi};
async function aDataUrl(blob){return await new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(r.result);r.onerror=no;r.readAsDataURL(blob)})}
const assetsApi={upload:async b=>{const u=await aDataUrl(b);if(u.length>700000)throw new Error('La foto es muy grande');return {id:u,url:u}}};
const api={use:async n=>n==='db'?dbApi:n==='assets'?assetsApi:null};

/* ---------- ingreso con usuario y PIN ---------- */
const $=s=>document.querySelector(s);
function pantallaIngreso(msg){let el=$('#lcLogin');
 if(!el){el=document.createElement('div');el.id='lcLogin';el.innerHTML=`<form><img src="${$('.egg')?.src||''}" alt="Logo de Las Catalinas"><h2>Ingresar</h2>
  <label>Usuario<input name="u" autocomplete="username" autocapitalize="none" required></label>
  <label>PIN (6 números)<input name="p" type="password" inputmode="numeric" autocomplete="current-password" maxlength="6" required></label>
  <p class="err" role="alert"></p><button class="pri" type="submit">Entrar</button></form>`;
  document.body.appendChild(el);
  el.querySelector('form').addEventListener('submit',async e=>{e.preventDefault();const f=e.target,b=f.querySelector('button'),er=f.querySelector('.err');
   if(!pinOk(f.p.value)){er.textContent='El PIN tiene 6 números.';return}
   b.disabled=true;er.textContent='';try{await signInWithEmailAndPassword(auth,emailDe(f.u.value),f.p.value)}catch(x){er.textContent=x.code==='auth/network-request-failed'?'Sin conexión. Para entrar la primera vez hace falta señal.':'Usuario o PIN incorrecto.'}b.disabled=false})}
 el.querySelector('.err').textContent=msg||'';el.hidden=false;document.body.classList.add('sinSesion')}
function ocultarIngreso(){const el=$('#lcLogin');if(el)el.hidden=true;document.body.classList.remove('sinSesion')}


/* ---------- cambiar mi PIN (cada persona el suyo) ---------- */
function cambiarPin(){let el=$('#lcPin');
 if(!el){el=document.createElement('div');el.id='lcPin';el.className='lcModal';el.innerHTML=`<form><h2>Cambiar mi PIN</h2>
  <label>PIN actual<input name="a" type="password" inputmode="numeric" autocomplete="current-password" maxlength="6" required></label>
  <label>PIN nuevo (6 números)<input name="n" type="password" inputmode="numeric" autocomplete="new-password" maxlength="6" required></label>
  <label>Repetí el PIN nuevo<input name="r" type="password" inputmode="numeric" autocomplete="new-password" maxlength="6" required></label>
  <p class="err" role="alert"></p><button class="pri" type="submit">Guardar</button> <button type="button" data-x>Cancelar</button></form>`;
  document.body.appendChild(el);
  el.querySelector('[data-x]').addEventListener('click',()=>{el.hidden=true});
  el.querySelector('form').addEventListener('submit',async e=>{e.preventDefault();const f=e.target,er=f.querySelector('.err'),b=f.querySelector('.pri');
   if(!pinOk(f.n.value)){er.textContent='El PIN nuevo tiene que tener 6 números.';return}
   if(f.n.value!==f.r.value){er.textContent='Los dos PIN nuevos no coinciden.';return}
   if(f.n.value===f.a.value){er.textContent='El PIN nuevo es igual al actual.';return}
   b.disabled=true;er.textContent='';
   try{const u=auth.currentUser;await reauthenticateWithCredential(u,EmailAuthProvider.credential(u.email,f.a.value));await updatePassword(u,f.n.value);
    f.reset();er.textContent='';el.hidden=true;alert('Listo, tu PIN cambió. La próxima vez entrá con el nuevo.')}
   catch(x){er.textContent=x.code==='auth/network-request-failed'?'Hace falta señal para cambiar el PIN.':(x.code==='auth/invalid-credential'||x.code==='auth/wrong-password')?'El PIN actual no es correcto.':'No se pudo cambiar: '+(x.code||x.message)}
   b.disabled=false})}
 el.querySelector('.err').textContent='';el.hidden=false;el.querySelector('input').focus()}
function botonPin(){const s=$('#repSalir');if(!s||$('#lcPinBtn'))return;const b=document.createElement('button');b.type='button';b.id='lcPinBtn';b.textContent='Cambiar PIN';b.addEventListener('click',cambiarPin);s.before(b)}

let listo=false,uidActual=null;
onAuthStateChanged(auth,async u=>{
 if(!u){if(listo){location.reload();return}pantallaIngreso();return}
 if(listo&&u.uid!==uidActual){location.reload();return}
 let p;try{p=await getDoc(doc(fs,'usuarios',u.uid))}catch(x){pantallaIngreso('No se pudo leer tu perfil. Revisá la conexión.');return}
 if(!p.exists()||p.data().activo===false){await signOut(auth);pantallaIngreso('Tu usuario no tiene un perfil activo. Pedíselo a Matías.');return}
 const d=p.data();uidActual=u.uid;botonPin();window.LC_PERFIL={uid:u.uid,...d};ocultarIngreso();
 window.setUser?.({nombre:d.nombre,perfil:d.perfil,perfiles:Array.isArray(d.perfiles)&&d.perfiles.length?d.perfiles:[d.perfil],camioneta:d.camioneta||''});
 if(!listo){listo=true;window.__lcReadyR?.(api)}
});
window.LC_AUTH={salir:async()=>{try{localStorage.removeItem('lc_user')}catch(e){}await signOut(auth)},token:async()=>auth.currentUser?await auth.currentUser.getIdToken():''};

/* ---------- usuarios (solo dirección, dentro de Ajustes) ---------- */
const PERFILES=[['direccion','Dirección'],['ventas','Toma de pedidos y local'],['carga','Armado de carga'],['deposito','Depósito y despacho'],['reparto','Reparto'],['robot','Robot de Excel (solo escribe las deudas del Excel)']];
const escH=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function renderUsuarios(){const box=$('#pwaUsers');if(!box||window.LC_PERFIL?.perfil!=='direccion'){if(box)box.innerHTML='';return}
 let l=[];try{l=(await getDocs(collection(fs,'usuarios'))).docs.map(d=>({uid:d.id,...d.data()}))}catch(x){box.textContent='No se pudieron leer los usuarios.';return}
 l.sort((a,b)=>(a.nombre||'').localeCompare(b.nombre||''));
 const pfs=u=>Array.isArray(u.perfiles)&&u.perfiles.length?u.perfiles:[u.perfil];
 const chk=(sel,attr)=>PERFILES.map(([k,t])=>`<label style="display:flex;gap:6px;align-items:center;font-weight:400"><input type="checkbox" ${attr} value="${k}" ${sel.includes(k)?'checked':''}>${t}</label>`).join('');
 box.innerHTML=`<h3 style="margin:0">Usuarios</h3><p class="mut" style="margin:0">Cada persona entra con su usuario y un PIN de 6 números. Tildá todos los perfiles que necesite: ve la suma de las pantallas. Los cambios se guardan solos. Si alguien se olvida el PIN, desactivalo y creale otro usuario.</p>
 <table class="stack"><thead><tr><th>Nombre</th><th>Usuario</th><th>Perfiles</th><th>Camioneta</th><th>Activo</th></tr></thead><tbody>${l.map(u=>`<tr data-uid="${escH(u.uid)}"><td>${escH(u.nombre)}</td><td>${escH(u.usuario)}</td><td><div style="display:grid;gap:2px">${chk(pfs(u),'data-pf')}</div></td><td><input data-k="camioneta" value="${escH(u.camioneta||'')}"></td><td><input type="checkbox" data-k="activo" ${u.activo!==false?'checked':''}></td></tr>`).join('')}</tbody></table>
 <h4 style="margin:8px 0 0">Nuevo usuario</h4><div style="display:grid;gap:8px;grid-template-columns:repeat(auto-fit,minmax(140px,1fr))"><input id="nuNom" placeholder="Nombre"><input id="nuUsr" placeholder="Usuario (ej.: mili)" autocapitalize="none"><input id="nuPin" placeholder="PIN de 6 números" inputmode="numeric" maxlength="6"><input id="nuCam" placeholder="Camioneta (solo reparto)"></div>
 <div id="nuPfs" style="display:flex;flex-wrap:wrap;gap:4px 14px"><b>Perfiles:</b>${chk([],'data-npf')}</div><button type="button" class="pri" id="nuOk">Crear usuario</button><p class="red" id="nuErr"></p>`}
// el perfil principal (el que define la pantalla de inicio) es el de mayor rango entre los tildados
const principal=l=>PERFILES.map(p=>p[0]).find(k=>l.includes(k))||'reparto';
const tildados=sel=>[...document.querySelectorAll(sel)].filter(x=>x.checked).map(x=>x.value);
document.addEventListener('change',async e=>{const t=e.target,tr=t.closest('#pwaUsers tr[data-uid]');if(!tr)return;
 if(t.dataset.pf!==undefined){const l=[...tr.querySelectorAll('[data-pf]')].filter(x=>x.checked).map(x=>x.value);if(!l.length){t.checked=true;alertaU('Tiene que tener al menos un perfil.');return}
  try{await updateDoc(doc(fs,'usuarios',tr.dataset.uid),{perfiles:l,perfil:principal(l)});alertaU('')}catch(x){alertaU('No se pudo guardar: '+x.code)}return}
 if(!t.dataset.k)return;
 const v=t.type==='checkbox'?t.checked:t.value.trim();try{await updateDoc(doc(fs,'usuarios',tr.dataset.uid),{[t.dataset.k]:v})}catch(x){alertaU('No se pudo guardar: '+x.code)}});
const alertaU=m=>{const e=$('#nuErr');if(e)e.textContent=m};
document.addEventListener('click',async e=>{if(e.target.id!=='nuOk')return;const nom=$('#nuNom').value.trim(),usr=$('#nuUsr').value.trim().toLowerCase(),pin=$('#nuPin').value.trim(),pl=tildados('#nuPfs [data-npf]'),per=principal(pl),cam=$('#nuCam').value.trim();
 if(!nom||!usr){alertaU('Poné nombre y usuario.');return}if(!pinOk(pin)){alertaU('El PIN tiene que tener 6 números.');return}if(!pl.length){alertaU('Tildá al menos un perfil.');return}
 e.target.disabled=true;alertaU('');try{const a=conEmulador(secundaria());const c=await createUserWithEmailAndPassword(a,emailDe(usr),pin);
  await setDoc(doc(fs,'usuarios',c.user.uid),{nombre:nom,usuario:usr,perfil:per,perfiles:pl,camioneta:pl.includes('reparto')?cam:'',activo:true,creado:Date.now()});await signOut(a);await renderUsuarios()}
 catch(x){alertaU(x.code==='auth/email-already-in-use'?'Ese usuario ya existe.':'No se pudo crear: '+(x.code||x.message))}e.target.disabled=false});
document.addEventListener('toggle',e=>{if(e.target.id==='ajustes'&&e.target.open)renderUsuarios()},true);

/* ---------- instalable y sin señal ---------- */
if('serviceWorker' in navigator&&!window.LC_FIREBASE?.emulator)addEventListener('load',()=>navigator.serviceWorker.register('sw.js').catch(()=>{}));
