// Persist one complete snapshot per browser profile. Never store OAuth tokens.
async function driveSnapshot(rows) {
  const db = await new Promise((resolve,reject)=>{
    const req=indexedDB.open('folio-drive',1)
    req.onupgradeneeded=()=>req.result.createObjectStore('snapshots')
    req.onsuccess=()=>resolve(req.result)
    req.onerror=()=>reject(req.error)
  })
  try {
    return await new Promise((resolve,reject)=>{
      const tx=db.transaction('snapshots',rows===undefined?'readonly':'readwrite')
      const bucket=tx.objectStore('snapshots')
      const req=rows===undefined?bucket.get('current'):bucket.put(rows,'current')
      tx.oncomplete=()=>resolve(rows===undefined?(req.result||[]):rows)
      tx.onabort=()=>reject(tx.error||Error('Browser storage unavailable'))
    })
  } finally {db.close()}
}

function browserDocuments(rows){
  const docs=new Map()
  for(const {doc_id,file_name} of rows){
    if(!docs.has(doc_id))docs.set(doc_id,{doc_id,file_name,chunks:0})
    docs.get(doc_id).chunks++
  }
  return [...docs.values()]
}

function browserSearch(rows,query,filter,previous){
  const empty={answer:"No matching passage found. Try terms from the document.",sources:[],citations:[]}
  if(!rows.length)return {...empty,answer:'Choose Drive files or import a text file in this browser first.'}
  const skip=new Set('a an the our is what how to of in i do we are for can on when must my his her he she they it have get who which where many much'.split(' '))
  const words=s=>new Set((s.toLowerCase().match(/[\p{L}\p{N}]+/gu)||[]).filter(w=>!skip.has(w)).map(w=>w.replace(/s$/,'')))
  const wanted=[...words(query)]
  if(!wanted.length)return empty
  const scope=filter||(/\b(he|she|his|her|they|their|it)\b/i.test(query)?previous:null)
  let best=null,score=0
  for(const row of rows){
    if(scope&&row.doc_id!==scope)continue
    const tokens=words(row.chunk_text)
    const match=wanted.filter(t=>tokens.has(t)).length
    if(match>score && match/wanted.length>=0.5){best=row;score=match}
  }
  if(!best)return empty
  const quote=best.chunk_text
  return {answer:quote,sources:[best.file_name],citations:[{...best,quote}]}
}
