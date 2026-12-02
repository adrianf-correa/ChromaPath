// Local visual-presentation QA only. No fit, renderer, score or frozen writes.
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('C:/Users/drizi/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');

async function main() {
  const out=path.resolve('outputs/backend-investigation/frozen-oracle-product-review');
  const manifest=JSON.parse(fs.readFileSync(path.join(out,'review-manifest.json'),'utf8'));
  const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true,args:['--disable-background-networking','--no-first-run','--no-default-browser-check']});
  const errors=[],checks=[];
  try {
    const context=await browser.newContext({viewport:{width:1440,height:1100},deviceScaleFactor:1});
    const page=await context.newPage();
    page.on('pageerror',error=>errors.push(String(error)));
    await page.route(/^https?:/,route=>route.abort());
    await page.goto(pathToFileURL(path.join(out,'index.html')).href);
    async function loaded(){await page.waitForFunction(()=>Array.from(document.querySelectorAll('img')).every(im=>im.complete&&im.naturalWidth>0));}
    await loaded();
    const defaults=await page.locator('#product-decisions select').evaluateAll(items=>items.map(i=>i.value));
    if(defaults.length!==5||defaults.some(Boolean))throw Error('Product choices not initially blank');
    for(let i=0;i<manifest.cases.length;i++){
      const c=manifest.cases[i];
      await page.locator('#case-select').selectOption(String(i));await loaded();
      if(await page.locator('#case-title').textContent()!==c.id)throw Error('Wrong title');
      for(const mode of ['reference','gate']){
        await page.locator('#reference-mode').selectOption(mode);await loaded();
        if(!(await page.locator('#diff-start').getAttribute('src')).includes(mode))throw Error('Map/reference mismatch');
      }
      await page.locator('#reference-mode').selectOption('reference');
      for(const stage of ['reference','normal','start']){
        await page.locator('[data-native="'+stage+'"]').click();await loaded();
        const size=await page.locator('#native-image').evaluate(im=>[im.clientWidth,im.clientHeight]);
        if(size[0]!==c.size[0]||size[1]!==c.size[1])throw Error('Native view silently resized');
      }
      if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Desktop page overflow');
      await page.locator('.grid').nth(1).screenshot({path:path.join(out,c.slug+'-zoom-browser.png')});
      checks.push({id:c.id,all_images_loaded:true,references_and_maps_switch:true,native_size_preserved:true,zoom_screenshot:true});
    }
    await page.locator('#case-select').selectOption('0');await loaded();
    await page.locator('.grid').first().screenshot({path:path.join(out,'desktop-overview-browser.png')});
    const choices=page.locator('#product-decisions select');await choices.nth(0).selectOption('B');
    if(!(await page.locator('#decision-text').inputValue()).includes(manifest.cases[0].id+': B'))throw Error('Human choice not reflected');
    await choices.nth(0).selectOption('');await context.close();
    const mobile=await browser.newContext({viewport:{width:360,height:800},deviceScaleFactor:1});
    const mp=await mobile.newPage();mp.on('pageerror',error=>errors.push(String(error)));await mp.goto(pathToFileURL(path.join(out,'index.html')).href);
    await mp.waitForFunction(()=>Array.from(document.querySelectorAll('img')).every(im=>im.complete&&im.naturalWidth>0));
    if(await mp.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Mobile page overflow');
    await mp.locator('.toolbar').first().screenshot({path:path.join(out,'mobile-controls-browser.png')});
    await mobile.close();if(errors.length)throw Error(errors.join('\n'));
    fs.writeFileSync(path.join(out,'browser-qa.json'),JSON.stringify({checks,default_product_decisions_unset:true,human_choice_ui_test_passed:true,mobile360_no_global_overflow:true,page_errors:errors,no_network_used:true},null,2));
    process.stdout.write('VISUAL QA: five cases, native size, reference/map switching, choices, mobile; no errors\n');
  }finally{await browser.close();}
}
main().catch(error=>{console.error(error);process.exitCode=1});
