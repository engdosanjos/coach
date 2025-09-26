import React, { useEffect, useState } from 'react'

async function jfetch(url:string, opts:any={}): Promise<any>{
  const r = await fetch(url, opts); return r.json()
}

export function SetupCall({ onStarted }:{ onStarted:(id:string)=>void }){
  const [companies, setCompanies] = useState<any[]>([])
  const [companyId, setCompanyId] = useState<number|undefined>(undefined)
  const [newCompany, setNewCompany] = useState({name:'', phone:'', industry:''})
  const [contacts, setContacts] = useState<any[]>([])
  const [contactId, setContactId] = useState<number|undefined>(undefined)
  const [newContact, setNewContact] = useState({name:'', role:'recepcao', phone:'', email:''})
  const [callId, setCallId] = useState('call-' + Math.random().toString(36).slice(2,8))

  async function refreshCompanies(){
    const list = await jfetch('http://localhost:8000/companies')
    setCompanies(list)
  }
  useEffect(()=>{ refreshCompanies() }, [])

  useEffect(()=>{
    if(companyId) jfetch('http://localhost:8000/contacts/'+companyId).then(setContacts)
    else setContacts([])
  }, [companyId])

  async function addCompany(){
    if(!newCompany.name.trim()) return
    const c = await jfetch('http://localhost:8000/companies', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify(newCompany)
    })
    setCompanyId(c.id)
    refreshCompanies()
  }

  async function addContact(){
    if(!companyId || !newContact.name.trim()) return
    const d = await jfetch('http://localhost:8000/contacts', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({ company_id: companyId, ...newContact })
    })
    setContactId(d.id)
    jfetch('http://localhost:8000/contacts/'+companyId).then(setContacts)
  }

  async function startCall(){
    if(!companyId){ alert('Selecione ou cadastre uma empresa'); return }
    await jfetch('http://localhost:8000/calls/start', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({ call_id: callId, company_id: companyId, contact_id: contactId, meta:{} })
    })
    await jfetch(`http://localhost:8000/coach/opening?call_id=${callId}&company_id=${companyId}&contact_role=${contacts.find(c=>c.id===contactId)?.role||'desconhecido'}`,
      { method: 'POST' })
    onStarted(callId)
  }

  return <div style={{border:'1px solid #ddd', borderRadius:8, padding:12}}>
    <h3>Sistema base</h3>
    <div style={{fontWeight:600}}>Selecionar ou cadastrar cliente</div>

    <div style={{marginTop:8}}>
      <select value={companyId||''} onChange={e=>setCompanyId(Number(e.target.value)||undefined)} style={{width:'100%'}}>
        <option value="">-- selecione empresa --</option>
        {companies.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}
      </select>
      <div style={{display:'grid', gridTemplateColumns:'1fr 1fr', gap:8, marginTop:8}}>
        <input placeholder="Nome da empresa" value={newCompany.name} onChange={e=>setNewCompany({...newCompany, name:e.target.value})}/>
        <input placeholder="Telefone" value={newCompany.phone} onChange={e=>setNewCompany({...newCompany, phone:e.target.value})}/>
        <input placeholder="Ramo de atuação" value={newCompany.industry} onChange={e=>setNewCompany({...newCompany, industry:e.target.value})}/>
        <button onClick={addCompany}>Cadastrar empresa</button>
      </div>
    </div>

    <div style={{marginTop:12, fontWeight:600}}>Selecionar contato</div>
    <div>
      <select value={contactId||''} onChange={e=>setContactId(Number(e.target.value)||undefined)} style={{width:'100%'}}>
        <option value="">-- selecione contato --</option>
        {contacts.map(c=><option key={c.id} value={c.id}>{c.name} ({c.role})</option>)}
      </select>
      <div style={{display:'grid', gridTemplateColumns:'1fr 1fr', gap:8, marginTop:8}}>
        <input placeholder="Nome do contato" value={newContact.name} onChange={e=>setNewContact({...newContact, name:e.target.value})}/>
        <select value={newContact.role} onChange={e=>setNewContact({...newContact, role:e.target.value})}>
          <option value="recepcao">Recepção</option>
          <option value="influenciador">Influenciador</option>
          <option value="decisor">Decisor</option>
          <option value="desconhecido">Desconhecido</option>
        </select>
        <input placeholder="Telefone" value={newContact.phone} onChange={e=>setNewContact({...newContact, phone:e.target.value})}/>
        <input placeholder="E-mail" value={newContact.email} onChange={e=>setNewContact({...newContact, email:e.target.value})}/>
        <button onClick={addContact}>Cadastrar contato</button>
      </div>
    </div>

    <div style={{marginTop:12, fontWeight:600}}>Iniciar ligação</div>
    <div style={{display:'grid', gridTemplateColumns:'1fr 1fr', gap:8}}>
      <input readOnly value={callId}/>
      <button onClick={startCall}>Iniciar e sugerir abertura</button>
    </div>
    <p style={{marginTop:8}}>Ao iniciar a ligação: gera abertura, começa o processo de escuta e assessoramento.</p>
  </div>
}
