export function CoachPanel({ coach }:{ coach:any }){
  const c = coach?.coach||{}
  const s = coach?.suggestions||{}
  return <div style={{border:'1px solid #ddd', borderRadius:8, padding:12}}>
    <h3>Coach (sugestões)</h3>
    <div><b>Insight:</b> {c.insight||''}</div>
    <div><b>Tática:</b> {c.tactic||''}</div>
    <hr/>
    <b>Aberturas</b>
    <ul>{(s.openers||[]).map((x:string,i:number)=><li key={i}>{x}</li>)}</ul>
    <b>Value drops</b>
    <ul>{(s.value_drops||[]).map((x:string,i:number)=><li key={i}>{x}</li>)}</ul>
    <b>Objeções</b>
    <ul>{(s.objection_handling||[]).map((x:string,i:number)=><li key={i}>{x}</li>)}</ul>
    <b>Próxima pergunta</b>
    <div>{s.next_question||''}</div>
  </div>
}
