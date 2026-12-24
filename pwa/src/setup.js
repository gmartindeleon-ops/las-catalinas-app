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
 // "soloVacios": completa solo los campos que faltan o están vacíos; no crea documentos ni pisa datos.
 const vacio=v=>v==null||(typeof v==='string'&&!v.trim());
 const {soloVacios,...resto}=data;
 try{for(const [col,docs] of Object.entries(resto))for(const [id,d] of Object.entries(docs)){b.set(doc(fs,col,id),d,{merge:true});n++;if(++k===400){await b.commit();b=writeBatch(fs);k=0}}
  if(k)await b.commit();if(n)log('Cargados '+n+' documentos.');
  if(soloVacios){let comp=0,campos=0,noEx=0,llenos=0;b=writeBatch(fs);k=0;
   for(const [col,docs] of Object.entries(soloVacios))for(const [id,d] of Object.entries(docs)){const s=await getDoc(doc(fs,col,id));if(!s.exists()){noEx++;continue}
    const cur=s.data(),nv={};for(const [c,v] of Object.entries(d))if(vacio(cur[c])&&!vacio(v))nv[c]=v;
    if(!Object.keys(nv).length){llenos++;continue}
    b.set(doc(fs,col,id),nv,{merge:true});comp++;campos+=Object.keys(nv).length;if(++k===400){await b.commit();b=writeBatch(fs);k=0}}
   if(k)await b.commit();log(`Completados ${comp} documentos (${campos} campos). Salteados: ${llenos} ya tenían el dato y ${noEx} no existen.`)}}
 catch(x){log('Error al cargar: '+(x.code||x.message))}});
onAuthStateChanged(auth,u=>{$('#estado').textContent=u?'Sesión: '+u.email.split('@')[0]:'Sin sesión'});
