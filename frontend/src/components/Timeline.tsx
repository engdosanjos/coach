export function Timeline({ data }:{ data:any }){
  return <div style={{border:'1px solid #ddd', borderRadius:8, padding:12, marginTop:16}}>
    <h3>Roteiro Dinâmico</h3>
    <div><b>Turns:</b> {data.turns?.length||0}</div>
    <div style={{maxHeight:'40vh', overflow:'auto'}}>
      {(data.coach||[]).map((c:any,i:number)=>(
        <pre key={i} style={{background:'#f9f9f9', padding:8, borderRadius:6}}>{JSON.stringify(c.payload,null,2)}</pre>
      ))}
    </div>
  </div>
}
