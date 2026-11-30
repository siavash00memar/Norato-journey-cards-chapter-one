// Digital checks for a populated step; requires the same local server/CDP browser.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const stepId = process.argv[2];
assert.match(stepId || '', /^chapter-\d{2}-step-\d{2}$/);
const root = path.resolve(__dirname, '..');
const data = JSON.parse(fs.readFileSync(path.join(root, `content/${stepId}.json`), 'utf8'));
(async () => {
  const targets = await (await fetch('http://127.0.0.1:9335/json')).json();
  const socket = new WebSocket(targets.find(t => t.type === 'page').webSocketDebuggerUrl);
  await new Promise(resolve => socket.addEventListener('open', resolve, { once: true }));
  let id = 0;
  const pending = new Map();
  const errors = [];
  socket.onmessage = event => {
    const message = JSON.parse(event.data);
    if (message.method === 'Runtime.exceptionThrown') errors.push(message.params.exceptionDetails.text);
    if (message.id) { pending.get(message.id)(message.result); pending.delete(message.id); }
  };
  const call = (method, params = {}) => new Promise(resolve => {
    pending.set(++id, resolve); socket.send(JSON.stringify({ id, method, params }));
  });
  const evaluate = async expression => {
    const response = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    assert.ok(!response.exceptionDetails, JSON.stringify(response.exceptionDetails));
    return response.result.value;
  };
  const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
  const results = { step: stepId, viewports: [], checks: {} };
  const output = path.join(root, `tmp/checks/${stepId}`);
  fs.mkdirSync(output, { recursive: true });
  try {
    await call('Page.enable'); await call('Runtime.enable'); await call('Network.enable');
    await call('Network.setCacheDisabled', { cacheDisabled: true });
    await call('Emulation.setEmulatedMedia', { media: 'screen', features: [{ name: 'prefers-reduced-motion', value: 'no-preference' }] });
    await call('Page.navigate', { url: `http://127.0.0.1:8777/site/${stepId}.html` });
    await wait(1400);
    await evaluate('document.fonts.ready.then(()=>true)');
    await evaluate('document.querySelectorAll("img[src]").forEach(i=>i.loading="eager")');
    await wait(200);
    for (const [width, height] of [[320,568],[360,640],[375,667],[390,844],[430,932],[600,1000],[850,1000],[1440,1000]]) {
      await call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
      await evaluate('scrollTo(0,0)'); await wait(50);
      const metrics = JSON.parse(await evaluate(`JSON.stringify({width:innerWidth,height:innerHeight,navBottom:document.querySelector('.section-nav').getBoundingClientRect().bottom,overflow:document.documentElement.scrollWidth>innerWidth,imagesLoaded:[...document.querySelectorAll('img[src]')].every(i=>i.complete&&i.naturalWidth>0),activities:document.querySelectorAll('.steps>li').length})`));
      assert.equal(metrics.overflow, false); assert.equal(metrics.imagesLoaded, true);
      assert.equal(metrics.activities, data.activities.length);
      assert.ok(await evaluate("[...document.querySelectorAll('.guidance-questions')].every(el=>el.getBoundingClientRect().width>200)"));
      if (width <= 600) assert.ok(Math.abs(metrics.navBottom - height) <= 2);
      results.viewports.push(metrics);
      if ([390,1440].includes(width)) {
        const layout = await call('Page.getLayoutMetrics');
        const screenshot = await call('Page.captureScreenshot', { captureBeyondViewport: true, clip: { x:0, y:0, width, height:layout.cssContentSize.height, scale:1 } });
        fs.writeFileSync(path.join(output, `web-${width}.png`), Buffer.from(screenshot.data, 'base64'));
      }
    }
    const paragraphs = data.activities.flatMap(a => [a.body,...(a.questions||[])]).concat(data.purpose, data.output, data.achievement, data.counselor_use || []).flat();
    const text = await evaluate('document.body.innerText');
    assert.ok(paragraphs.every(paragraph => text.includes(paragraph)));
    results.checks.paragraphs = 'all supplied paragraphs present verbatim';
    assert.equal(await evaluate('new URL(document.querySelector(".pdf-download").href).pathname'), `/${data.paths.pdf}`);
    results.checks.download = 'correct step PDF';
    await call('Emulation.setDeviceMetricsOverride', { width:390, height:844, deviceScaleFactor:1, mobile:true });
    await call('Emulation.setTouchEmulationEnabled', { enabled:true });
    const imageSelectors = data.image_mode === 'placeholder' ? [] : ['.hero-preview>a', ...data.activities.flatMap((activity, index) => activity.screenshot_id ? [`.steps>li:nth-child(${index+1}) .screen-card a`] : [])];
    for (const selector of imageSelectors) {
      await evaluate(`document.querySelector('${selector}').focus();document.querySelector('${selector}').scrollIntoView({block:'center'})`);
      const before = await evaluate('scrollY');
      const rect = JSON.parse(await evaluate(`JSON.stringify(document.querySelector('${selector}').getBoundingClientRect().toJSON())`));
      await call('Input.dispatchTouchEvent', { type:'touchStart',touchPoints:[{x:rect.x+rect.width/2,y:rect.y+rect.height/2}] });
      await call('Input.dispatchTouchEvent', { type:'touchEnd',touchPoints:[] });
      await wait(80);
      assert.equal(await evaluate('document.querySelector("dialog").open'), true);
      await call('Input.dispatchKeyEvent', {type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
      await call('Input.dispatchKeyEvent', {type:'keyUp',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
      await wait(50);
      assert.equal(await evaluate('document.querySelector("dialog").open'), false);
      assert.equal(await evaluate(`document.activeElement.matches('${selector}')`), true);
      assert.ok(Math.abs(await evaluate('scrollY') - before) < 2);
    }
    results.checks.imageViewer = imageSelectors.length ? `all ${imageSelectors.length} images: touch open, Escape close, focus/scroll restored` : 'not applicable: gray placeholders requested';
    const destinations = ['#activities-title','#purpose-title','#output-title', ...(data.counselor_use ? ['#counselor-title'] : [])];
    assert.equal(await evaluate('document.querySelectorAll(".section-nav a").length'), destinations.length);
    assert.equal(await evaluate('!!document.querySelector(".counselor")'), !!data.counselor_use);
    for (const hash of destinations) {
      await evaluate(`document.querySelector('.section-nav a[href="${hash}"]').click()`);
      await wait(1100);
      assert.equal(await evaluate('document.querySelector(".section-nav [aria-current]").hash'), hash);
      assert.ok(await evaluate(`document.querySelector('${hash}').getBoundingClientRect().top>=document.querySelector('.section-nav').getBoundingClientRect().bottom-2`));
    }
    results.checks.navigation = `${destinations.length} destinations active and not hidden under sticky bar`;
    await call('Emulation.setEmulatedMedia', { features:[{name:'prefers-reduced-motion',value:'reduce'}] });
    await evaluate('document.querySelector(".section-nav a").click()');
    await wait(80);
    assert.ok(await evaluate('Math.abs(document.querySelector("#activities-title").getBoundingClientRect().top-78)<2'));
    results.checks.reducedMotion = 'instant navigation';
    assert.deepEqual(errors, []); results.checks.runtimeErrors = errors;
    fs.writeFileSync(path.join(output, 'report.json'), JSON.stringify(results, null, 2));
    console.log(`PASS: ${stepId}; ${results.viewports.length} viewports, full text, PDF target, ${imageSelectors.length} image placements, navigation and reduced motion.`);
  } finally { socket.close(); }
})().catch(error => { console.error(error); process.exitCode=1; });
