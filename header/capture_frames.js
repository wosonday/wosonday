// Screenshot lighthouse-wide.html frame by frame with headless Edge (Node 22+, no packages).
// Usage: node header/capture_frames.js header/lighthouse-wide.html <frame dir> 16 12
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const { pathToFileURL } = require('url');

const [html, outDir, seconds, fps] = process.argv.slice(2);
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const profile = fs.mkdtempSync(path.join(require('os').tmpdir(), 'edge-cdp-'));
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function main() {
  fs.mkdirSync(outDir, { recursive: true });
  const portFile = path.join(profile, 'DevToolsActivePort');
  fs.rmSync(portFile, { force: true });
  const edge = spawn(EDGE, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`,
    '--window-size=1080,1920', pathToFileURL(html).href + '?still'], { stdio: 'ignore' });
  try {
    let page;
    for (let i = 0; i < 100 && !page; i++) {
      await sleep(200);
      if (!fs.existsSync(portFile)) continue;
      const port = fs.readFileSync(portFile, 'utf8').split('\n')[0];
      const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
      page = list.find(t => t.type === 'page' && t.url.includes('lighthouse'));
    }
    if (!page) throw new Error('page not found');
    const ws = new WebSocket(page.webSocketDebuggerUrl);
    await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
    let id = 0;
    const waiting = new Map();
    ws.onmessage = e => { const m = JSON.parse(e.data); waiting.get(m.id)?.(m); waiting.delete(m.id); };
    const evaluate = expression => new Promise((res, rej) => {
      waiting.set(++id, m => m.result?.exceptionDetails || m.error
        ? rej(new Error(JSON.stringify(m))) : res(m.result.result.value));
      ws.send(JSON.stringify({ id, method: 'Runtime.evaluate', params: { expression, returnByValue: true } }));
    });
    for (let i = 0; i < 100 && !(await evaluate('!!window.__ready')); i++) await sleep(100);
    const total = Math.round(seconds * fps);
    for (let i = 0; i < total; i++) {
      const url = await evaluate(`__frame(${i / fps}); document.getElementById('gl').toDataURL('image/png')`);
      fs.writeFileSync(path.join(outDir, `${String(i).padStart(4, '0')}.png`), Buffer.from(url.split(',')[1], 'base64'));
    }
    console.log('frames', total);
    ws.close();
  } finally {
    edge.kill();
  }
}
main().catch(e => { console.error(e); process.exit(1); });
