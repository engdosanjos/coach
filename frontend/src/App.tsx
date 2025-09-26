import React, { useEffect, useState } from 'react'
import { Transcript } from './components/Transcript'
import { CoachPanel } from './components/CoachPanel'
import { Timeline } from './components/Timeline'
import { SetupCall } from './components/SetupCall'

export default function App(){
  const [callId, setCallId] = useState<string>('')
  const [timeline, setTimeline] = useState<any>({turns:[], coach:[]})
  const [coach, setCoach] = useState<any>({})
  const [input, setInput] = useState<string>('')

  useEffect(()=>{
    if(!callId) return
    const t = setInterval(async ()=>{
      const r = await fetch(`http://localhost:8000/coach/${callId}/timeline`)
      const j = await r.json()
      setTimeline(j)
      setCoach(j.coach?.slice(-1)[0]?.payload || {})
    }, 1000)
    return ()=>clearInterval(t)
  },[callId])

  async function sendTurn(role:'cliente'|'vendedor'){
    if(!input.trim() || !callId) return
    await fetch('http://localhost:8000/coach/turn',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({ call_id:callId, timestamp: Date.now()/1000, speaker: role, text: input, lang:'pt-BR' })
    })
    setInput('')
  }

  return (
    <div style={{display:'grid', gridTemplateColumns:'360px 1fr 1fr', gap:16, padding:16, fontFamily:'Inter, system-ui'}}>
      <div>
        <SetupCall onStarted={setCallId} />
        <div style={{marginTop:16, border:'1px solid #ddd', borderRadius:8, padding:12}}>
          <h3>Entrada manual (simular transcrição)</h3>
          <textarea value={input} onChange={e=>setInput(e.target.value)} rows={4} style={{width:'100%'}} placeholder="Digite o que o cliente disse..."/>
          <div style={{display:'flex', gap:8, marginTop:8}}>
            <button onClick={()=>sendTurn('cliente')}>Enviar como Cliente</button>
            <button onClick={()=>sendTurn('vendedor')}>Enviar como Vendedor</button>
          </div>
        </div>
      </div>
      <CoachPanel coach={coach} />
      <div>
        <Transcript data={timeline.turns} />
        <Timeline data={timeline} />
      </div>
    </div>
  )
}
