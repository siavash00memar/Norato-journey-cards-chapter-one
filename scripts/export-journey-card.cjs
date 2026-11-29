// Export the independent A5 layout using a running Chromium CDP endpoint.
// node scripts/export-journey-card.cjs [CDP endpoint] [chapter-NN-step-NN]
const fs = require('node:fs');
const path = require('node:path');
const endpoint = process.argv[2] || 'http://127.0.0.1:9335';
const stepId = process.argv[3] || 'chapter-01-step-01';
if (!/^chapter-\d{2}-step-\d{2}$/.test(stepId)) throw new Error('Invalid step ID');
const root = path.resolve(__dirname, '..');

(async () => {
  const targets = await (await fetch(`${endpoint}/json`)).json();
  const target = targets.find(target => target.type === 'page');
  if (!target) throw new Error('No browser page available for PDF export.');
  const socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise(resolve => socket.addEventListener('open', resolve, { once: true }));
  let id = 0;
  const pending = new Map();
  socket.addEventListener('message', event => {
    const message = JSON.parse(event.data);
    if (!message.id) return;
    const task = pending.get(message.id);
    pending.delete(message.id);
    message.error ? task.reject(message.error) : task.resolve(message.result);
  });
  const call = (method, params = {}) => new Promise((resolve, reject) => {
    pending.set(++id, { resolve, reject });
    socket.send(JSON.stringify({ id, method, params }));
  });
  try {
    await call('Page.enable');
    await call('Network.enable');
    await call('Network.setCacheDisabled', { cacheDisabled: true });
    await call('Emulation.setEmulatedMedia', { media: 'print' });
    await call('Emulation.setDeviceMetricsOverride', { width: 560, height: 794, deviceScaleFactor: 1, mobile: false });
    await call('Page.navigate', { url: `http://127.0.0.1:8777/site/print/${stepId}.html` });
    await new Promise(resolve => setTimeout(resolve, 1600));
    const result = await call('Runtime.evaluate', {
      expression: `(async()=>{await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode()));return JSON.stringify({height:document.querySelector('.card').getBoundingClientRect().height,availableHeight:190/25.4*96,fonts:[...document.fonts].map(f=>({family:f.family,status:f.status})),sections:[...document.querySelectorAll('h2,h3')].map(n=>n.textContent)})})()`,
      awaitPromise: true,
      returnByValue: true,
    });
    if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails));
    console.log(result.result.value);
    const pdf = await call('Page.printToPDF', { preferCSSPageSize: true, printBackground: true, displayHeaderFooter: false, generateTaggedPDF: true });
    const output = path.join(root, `tmp/pdfs/${stepId}/candidate.pdf`);
    fs.mkdirSync(path.dirname(output), { recursive: true });
    fs.writeFileSync(output, Buffer.from(pdf.data, 'base64'));
    console.log(output);
  } finally {
    socket.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
