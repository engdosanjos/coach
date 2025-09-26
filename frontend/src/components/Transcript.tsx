export function Transcript({ data }:{ data:any[] }){
  return <div style={{border:'1px solid #ddd', borderRadius:8, padding:12, marginTop:16}}>
    <h3>Transcrição</h3>
    <div style={{maxHeight:'40vh', overflow:'auto'}}>
      {data.map((t,i)=>(<div key={i} style={{marginBottom:8}}><b>{t.speaker}:</b> {t.text}</div>))}
    </div>
  </div>
}
