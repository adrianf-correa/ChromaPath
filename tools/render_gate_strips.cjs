// Gate infrastructure only. Same full SVG canvas, density, flattening and engine.
// extract is downstream of SVG loading: never rewrite/crop the SVG viewport.
const fs = require('node:fs');
const sharp = require('sharp');

async function main() {
  const manifest = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const records = [];
  let peakRSS = process.memoryUsage().rss;
  const timer = setInterval(() => { peakRSS = Math.max(peakRSS, process.memoryUsage().rss); }, 25);
  try {
    for (const job of manifest.jobs) {
      // This removes only OpenInput's header-size guard for registered inputs.
      // It does not set unlimited, resize, density, antialias, or image filters.
      const input = { density: 72 * job.scale, limitInputPixels: false };
      const metadata = await sharp(job.input, input).metadata();
      const pipeline = sharp(job.input, input).flatten({ background: '#ffffff' }).removeAlpha();
      if (job.format === 'png') {
        const info = await pipeline.png().toFile(job.output);
        records.push({ output: job.output, info });
      } else {
        const width = metadata.width, height = metadata.height;
        const fd = fs.openSync(job.output, 'wx');
        let bytes = 0;
        try {
          for (let top = 0; top < height; top += job.stripRows) {
            const bandHeight = Math.min(job.stripRows, height - top);
            const { data, info } = await pipeline.clone()
              .extract({ left: 0, top, width, height: bandHeight })
              .raw().toBuffer({ resolveWithObject: true });
            if (info.channels !== 3 || data.length !== width * bandHeight * 3) throw Error('Non-RGB band');
            fs.writeSync(fd, data); bytes += data.length;
          }
        } finally { fs.closeSync(fd); }
        if (bytes !== width * height * 3) throw Error('Incomplete raw canvas');
        records.push({ output: job.output, width, height, channels: 3, bytes, stripRows: job.stripRows });
      }
    }
  } finally { clearInterval(timer); }
  peakRSS = Math.max(peakRSS, process.memoryUsage().rss);
  process.stdout.write(JSON.stringify({ versions: sharp.versions, records, peakRSSObservedBytes: peakRSS }));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
