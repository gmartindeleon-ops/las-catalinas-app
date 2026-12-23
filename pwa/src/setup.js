// Puesta en marcha: crea el primer usuario de dirección y carga los datos iniciales.
import {auth,fs,emailDe,pinOk} from './fb.js';
import {createUserWithEmailAndPassword,signInWithEmailAndPassword,onAuthStateChanged} from 'firebase/auth';
import {doc,setDoc,getDoc,writeBatch} from 'firebase/firestore';
const $=s=>document.querySelector(s),log=m=>{$('#log').textContent+=m+'\n'};
$('#fA').addEventListener('submit',async e=>{e.preventDefault();const u=$('#aU').value.trim().toLowerCase(),p=$('#aP').value,n=$('#aN').value.trim();
 if(!pinOk(p)){log('El PIN tiene que tener 6 números.');return}
 try{let c;try{c=await createUserWithEmailAndPassword(auth,emailDe(u),p)}catch(x){if(x.code!=='auth/email-already-in-use')throw x;c=await signInWithEmailAndPassword(auth,emailDe(u),p)}
  const r=doc(fs,'usuarios',c.user.uid);if(!(await getDoc(r)).exists())await setDoc(r,{nombre:n||u,usuario:u,perfil:'direccion',camioneta:'',activo:true,creado:Date.now()});
  log('Listo: '+u+' entra como Dirección.')}catch(x){log('Error: '+(x.code||x.message)+(x.code==='permission-denied'?' (ese usuario no figura como administrador en las reglas)':''))}});
$('#fI').addEventListener('submit',async e=>{e.preventDefault();const f=$('#iF').files[0];if(!f){log('Elegí el archivo de datos.');return}
 if(!auth.currentUser){log('Primero entrá con el usuario de dirección (paso 1).');return}
 const data=JSON.parse(await f.text());let n=0,b=writeBatch(fs),k=0;
 try{for(const [col,docs] of Object.entries(data))for(const [id,d] of Object.entries(docs)){b.set(doc(fs,col,id),d,{merge:true});n++;if(++k===400){await b.commit();b=writeBatch(fs);k=0}}
  if(k)await b.commit();log('Cargados '+n+' documentos.')}catch(x){log('Error al cargar: '+(x.code||x.message))}});
onAuthStateChanged(auth,u=>{$('#estado').textContent=u?'Sesión: '+u.email.split('@')[0]:'Sin sesión'});
