// Phase 1 only: original banded renderer operations, with timing observations.
const { performance } = require('node:perf_hooks');
const entered = performance.now();
const fs = require('node:fs');
const sharp = require('sharp');
const setup = performance.now();
async function main() {
  const manifest = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const records = [];
  let peakRSS = process.memoryUsage().rss;
  const timer = setInterval(() => { peakRSS = Math.max(peakRSS, process.memoryUsage().rss); }, 25);
  try {
    for (const job of manifest.jobs) {
      const began = performance.now();
      const input = { density: 72 * job.scale, limitInputPixels: false };
      const t = performance.now();
      const metadata = await sharp(job.input, input).metadata();
      const metadataMs = performance.now()-t;
      const pipeline = sharp(job.input, input).flatten({ background: '#ffffff' }).removeAlpha();
      const width = metadata.width, height = metadata.height;
      const fd = fs.openSync(job.output, 'wx');
      let bytes = 0, renderMs = 0, ioMs = 0, bandCalls = 0;
      try {
        for (let top = 0; top < height; top += job.stripRows) {
          const bandHeight = Math.min(job.stripRows, height - top);
          const a = performance.now();
          const { data, info } = await pipeline.clone()
            .extract({ left: 0, top, width, height: bandHeight })
            .raw().toBuffer({ resolveWithObject: true });
          renderMs += performance.now()-a; bandCalls++;
          if (info.channels !== 3 || data.length !== width*bandHeight*3) throw Error('Non-RGB band');
          const b = performance.now(); fs.writeSync(fd, data); ioMs += performance.now()-b;
          bytes += data.length;
        }
      } finally { fs.closeSync(fd); }
      if (bytes !== width*height*3) throw Error('Incomplete raw canvas');
      records.push({ output: job.output, width, height, channels: 3, bytes, stripRows: job.stripRows,
        profile: { metadataMs, renderMs, ioMs, bandCalls, totalMs: performance.now()-began } });
    }
  } finally { clearInterval(timer); }
  peakRSS = Math.max(peakRSS, process.memoryUsage().rss);
  process.stdout.write(JSON.stringify({ versions: sharp.versions, records, peakRSSObservedBytes: peakRSS,
    profile: { enteredMs: entered, readyMs: setup, scriptMs: performance.now()-entered } }));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
