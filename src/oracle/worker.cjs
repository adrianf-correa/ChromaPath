// Exact execution infrastructure. Same sharp input, density, flattening and pixels.
const { performance } = require('node:perf_hooks');
const fs = require('node:fs');
const readline = require('node:readline');
const crypto = require('node:crypto');
const sharp = require('sharp');

function line(value) { return new Promise((resolve,reject) => {
  process.stdout.write(JSON.stringify(value)+'\n', error => error ? reject(error) : resolve());
}); }
function write(data) { return new Promise((resolve,reject) => {
  process.stdout.write(data, error => error ? reject(error) : resolve());
}); }
const hash = data => crypto.createHash('sha256').update(data).digest('hex');

async function runBatch(request) {
  if(request.rendererCache!==undefined)sharp.cache(request.rendererCache);
  let peakRSS = process.memoryUsage().rss;
  const timer = setInterval(() => { peakRSS=Math.max(peakRSS,process.memoryUsage().rss); },25);
  const plan = request.jobs.map(job => {
    const source = job.svg !== undefined ? job.svg : (job.head + request.bodies[job.body]);
    return { job, source, key: hash(Buffer.from(source)) + ':' + job.scale + ':' + request.mode };
  });
  const counts=new Map(), cache=new Map();
  for(const item of plan) counts.set(item.key,(counts.get(item.key)||0)+1);
  let hits=0;
  try {
    for (const {job,source,key} of plan) {
      const begin=performance.now();
      const input={density:72*job.scale,limitInputPixels:false};
      const actualInput=job.input || Buffer.from(source,'utf8');
      let width,height,bytes,renderMs=0,ioMs=0,calls=0,pixelHash;
      let data=null;
      let cached=cache.get(key);
      if(cached) {
        hits++;({width,height,bytes,pixelHash}=cached);data=cached.data;
      } else {
        const metadata=await sharp(actualInput,input).metadata();
        width=metadata.width;height=metadata.height;bytes=width*height*3;
        const pipeline=sharp(actualInput,input).flatten({background:'#ffffff'}).removeAlpha();
        if(request.mode==='band-file'||request.mode==='band-pipe') {
          const pipe=request.mode==='band-pipe';
          const fd=pipe?null:fs.openSync(job.output,'wx'), rawHash=crypto.createHash('sha256');
          let count=0;
          if(pipe)await line({type:'frame',id:job.id,width,height,bytes,cached:false});
          try {
            for(let top=0;top<height;top+=job.stripRows) {
              const t=performance.now();
              const out=await pipeline.clone().extract({left:0,top,width,height:Math.min(job.stripRows,height-top)})
                .raw().toBuffer({resolveWithObject:true});
              renderMs+=performance.now()-t;calls++;
              if(out.info.channels!==3)throw Error('Non RGB');
              if(!pipe||request.hashPixels)rawHash.update(out.data);
              const a=performance.now();
              if(pipe)await write(out.data);else fs.writeSync(fd,out.data);
              ioMs+=performance.now()-a;count+=out.data.length;
            }
          }finally{if(fd!==null)fs.closeSync(fd);}
          if(count!==bytes)throw Error('Incomplete RGB');
          pixelHash=(!pipe||request.hashPixels)?rawHash.digest('hex'):null;
        } else {
          const t=performance.now();
          const out=await pipeline.raw().toBuffer({resolveWithObject:true});
          renderMs=performance.now()-t;calls=1;
          data=out.data;
          if(out.info.width!==width||out.info.height!==height||out.info.channels!==3||data.length!==bytes)throw Error('RGB grid mismatch');
          pixelHash=request.hashPixels ? hash(data) : null;
          if(request.cache && counts.get(key)>1)cache.set(key,{width,height,bytes,pixelHash,data});
        }
      }
      peakRSS=Math.max(peakRSS,process.memoryUsage().rss);
      const header={type:'frame',id:job.id,width,height,bytes,raw_sha256:pixelHash,cached:!!cached};
      const writeStart=performance.now();
      if(request.mode==='full-pipe') {
        await line(header);await write(data);
      } else if(request.mode==='full-file') {
        fs.writeFileSync(job.output,data,{flag:'wx'});
      }
      ioMs+=performance.now()-writeStart;
      counts.set(key,counts.get(key)-1);
      if(counts.get(key)===0)cache.delete(key);
      data=null;cached=null;
      peakRSS=Math.max(peakRSS,process.memoryUsage().rss);
      await line({...header,type:'done',renderMs,ioMs,renderCalls:calls,totalMs:performance.now()-begin,
        peakRSSObservedBytes:peakRSS,cacheHits:hits,cacheEntries:cache.size,
        cacheBytes:[...cache.values()].reduce((a,v)=>a+v.bytes,0)});
    }
  } finally {clearInterval(timer);}
  await line({type:'batch-done',jobs:plan.length,cacheHits:hits,peakRSSObservedBytes:peakRSS});
}

async function main() {
  await line({type:'ready',versions:sharp.versions,readyMs:performance.now(),rss:process.memoryUsage().rss});
  for await (const text of readline.createInterface({input:process.stdin,crlfDelay:Infinity})) {
    if(!text)continue;
    try { await runBatch(JSON.parse(text)); }
    catch(error) {await line({type:'error',message:String(error),stack:error.stack});process.stdin.destroy();process.exit(1);}
  }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
