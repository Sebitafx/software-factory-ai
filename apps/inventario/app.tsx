import {useState,useEffect, type FormEvent} from "react";
import {createRoot} from "react-dom/client";
import {totals,low,type Row} from "./stats";
import "./style.css";

function App(){
 const [rows,setRows]=useState<Row[]>([]), [error,setError]=useState(""), [q,search]=useState("");
 const [busy,setBusy]=useState(false);
 async function refresh(){
   const r=await fetch("/api/products");
   if(!r.ok) throw Error("No se pudo cargar el inventario.");
   setRows(await r.json());
 }
 useEffect(()=>{refresh().catch(e=>setError(e.message))},[]);
 async function save(body:object,path="",form?:HTMLFormElement){
   setBusy(true);setError("");
   try{
    const r=await fetch("/api/products"+path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    if(!r.ok){const info=(await r.json()).detail; throw Error(typeof info==="string"?info:"Revisa los campos.");}
    form?.reset(); await refresh();
   }catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 function add(event:FormEvent<HTMLFormElement>){
   event.preventDefault();const form=event.currentTarget;
   const v=Object.fromEntries(new FormData(form));
   save({...v,stock:Number(v.stock),minimum:Number(v.minimum)},"",form);
 }
 const visible=rows.filter(i=>(i.name+" "+i.category).toLowerCase().includes(q.toLowerCase()));
 return <main className="mx-auto max-w-6xl px-5 sm:px-10 pb-16">
  <header className="flex items-center gap-3 py-6 border-b border-slate-200"><svg viewBox="0 0 32 32" width="34" fill="none" stroke="#08765f" strokeWidth="2.5"><path d="m3 9 13-7 13 7v14l-13 7-13-7zM3 9l13 7 13-7M16 16v14M10 5l13 7v6"/></svg><strong className="text-xl">Almacén</strong><small className="ml-auto text-slate-500">Entorno de demostración</small></header>
  <h1 className="text-4xl font-semibold tracking-tight my-8">Inventario</h1>
  <section className="grid grid-cols-3 gap-3 mb-6">{totals(rows).map((n,i)=><div key={i} className={"rounded-2xl p-4 sm:p-6 "+["bg-emerald-900 text-white","bg-emerald-100 text-emerald-950","bg-orange-100 text-orange-950"][i]}><div className="text-sm">{["Productos","Unidades","Stock bajo"][i]}</div><strong className="text-3xl block mt-3">{n}</strong></div>)}</section>
  {error&&<p role="alert" className="text-red-800 mb-4">{error}</p>}
  <div className="grid gap-5 lg:grid-cols-[1fr_310px] items-start">
  <section className="card"><h2>Existencias</h2><input type="search" aria-label="Buscar" placeholder="Buscar producto o categoría" value={q} onChange={e=>search(e.target.value)}/>
  {visible.map(i=><article key={i.id} className="flex items-center gap-3 flex-wrap border-t border-slate-100 py-5">
   <div className="flex-1 min-w-28 break-words"><strong>{i.name}</strong><small className="block text-slate-500">{i.category} · Mínimo {i.minimum}</small></div>
   {low(i)&&<span className="bg-orange-100 text-orange-900 px-2 rounded text-xs py-1">Reponer</span>}
   <div className="flex items-center gap-2"><button aria-label={"Salida de "+i.name} disabled={busy||!i.stock} onClick={()=>save({delta:-1},"/"+i.id+"/movements")}>−</button>
   <output className="font-bold min-w-8 text-center">{i.stock}</output>
   <button aria-label={"Entrada de "+i.name} disabled={busy} onClick={()=>save({delta:1},"/"+i.id+"/movements")}>+</button></div>
  </article>)}
  {!visible.length&&<p className="py-10 text-center text-slate-500">{rows.length?"Sin coincidencias":"Registra el primer producto para empezar."}</p>}</section>
  <form className="card" onSubmit={add}><h2>Nuevo producto</h2>
  <label>Producto<input required maxLength={70} name="name" placeholder="Ej. Cuaderno A4"/></label>
  <label>Categoría<input required maxLength={40} name="group" placeholder="Ej. Papelería"/></label>
  <div className="flex gap-3"><label>Stock inicial<input required name="stock" type="number" min={0} max={999999} defaultValue={0}/></label>
  <label>Mínimo<input required name="minimum" type="number" min={0} max={999999} defaultValue={5}/></label></div>
  <button className="w-full" disabled={busy}>Guardar producto</button></form></div>
 </main>;
}
createRoot(document.getElementById("root")!).render(<App/>);
