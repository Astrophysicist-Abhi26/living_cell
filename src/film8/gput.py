# gput.py WxH dpr steps... - opens the page on this machine's graphics card in a separate headless browser with its own temporary profile
import asyncio, sys, json, time, os, re, threading
sys.path.insert(0, os.path.expanduser('~/living_cell/pw'))
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright
ROOT = os.path.expanduser(os.environ.get('ROOT', '~/living_cell/site'))
class H(SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def __init__(s, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(s, *a): pass
    def do_GET(s):
        f = s.translate_path(s.path); f = os.path.join(f, 'index.html') if os.path.isdir(f) else f
        if not os.path.isfile(f): s.send_response(404); s.send_header('Content-Length', '0'); s.end_headers(); return
        n = os.path.getsize(f); m = re.match(r'bytes=(\d+)-(\d*)', s.headers.get('Range') or ''); a, b = (int(m[1]), int(m[2]) if m[2] else n - 1) if m else (0, n - 1); b = min(b, n - 1)
        s.send_response(206 if m else 200); s.send_header('Content-Type', s.guess_type(f)); s.send_header('Accept-Ranges', 'bytes'); s.send_header('Content-Length', str(b - a + 1))
        if m: s.send_header('Content-Range', f'bytes {a}-{b}/{n}')
        s.end_headers()
        with open(f, 'rb') as h:
            h.seek(a); left = b - a + 1
            try:
                while left > 0:
                    d = h.read(min(1 << 18, left))
                    if not d: break
                    s.wfile.write(d); left -= len(d)
            except (BrokenPipeError, ConnectionResetError): pass
srv = ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); URL = f'http://127.0.0.1:{srv.server_address[1]}/'
OUT = os.path.expanduser('~/living_cell/out/pt'); os.makedirs(OUT, exist_ok=True)
async def main():
    W, Hh = (int(x) for x in sys.argv[1].split('x')); dpr = float(sys.argv[2])
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=os.environ.get('GL', '--use-angle=vulkan --enable-features=Vulkan').split() + ['--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', '--disable-gpu-sandbox'])
        ctx = await b.new_context(viewport={'width': W, 'height': Hh}, device_scale_factor=dpr); pg = await ctx.new_page(); errs = []
        await pg.add_init_script("for(const e of ['webglcontextlost','webglcontextrestored']) window.addEventListener(e, x=>console.warn(e+' at '+Math.round(performance.now())+' ms '+(x.statusMessage||'')+' '+x.target.width), true)")
        pg.set_default_timeout(120000); pg.on('console', lambda m: errs.append(m.text[:1500]) if m.type in ('error', 'warning') else None); pg.on('pageerror', lambda e: errs.append('PE ' + str(e)[:900])); t = time.time(); await pg.goto(URL + os.environ.get('Q', ''))
        try: await pg.wait_for_function('window.__cell', timeout=100000)
        except Exception: print('not ready', await pg.inner_text('#status') if await pg.query_selector('#status') else '')
        print('loaded', round(time.time() - t, 1), 's', await pg.evaluate("(()=>{const g=document.createElement('canvas').getContext('webgl2');if(!g)return 'no webgl';const e=g.getExtension('WEBGL_debug_renderer_info');return e?g.getParameter(e.UNMASKED_RENDERER_WEBGL):g.getParameter(g.RENDERER)})()"))
        for a in sys.argv[3:]:
            k, v = a.split(':', 1); t = time.time()
            try:
                if k == 'js': r = await pg.evaluate(v); print('js', json.dumps(r)[:900], round(time.time() - t, 1))
                elif k == 'wait': await asyncio.sleep(float(v))
                elif k == 'fps':
                    r = await pg.evaluate("s=>new Promise(d=>{let n=0,t0=performance.now(),l=t0,m=0;const f=()=>{const t=performance.now();n++;m=Math.max(m,t-l);l=t;t-t0<s*1000?requestAnimationFrame(f):d([+(n*1000/(t-t0)).toFixed(1),+m.toFixed(0)])};requestAnimationFrame(f)})", float(v)); print('fps, worst gap ms', r)
                elif k == 'shot': await pg.screenshot(path=f'{OUT}/{v}.png'); print('shot', v, round(time.time() - t, 1))
                elif k == 'until': await pg.wait_for_function(v); print('until', v[:60], round(time.time() - t, 1))
                elif k == 'drag': x0, y0, x1, y1, bt = v.split(','); await pg.mouse.move(float(x0), float(y0)); await pg.mouse.down(button=bt); await pg.mouse.move((float(x0) + float(x1)) / 2, (float(y0) + float(y1)) / 2, steps=8); await pg.mouse.move(float(x1), float(y1), steps=8); await pg.mouse.up(button=bt)
                elif k == 'rec':
                    nm, sec = v.split(','); r = await pg.evaluate("s=>new Promise(d=>{const c=document.querySelector('#stage canvas'),st=c.captureStream(30),m=new MediaRecorder(st,{mimeType:'video/webm;codecs=vp9',videoBitsPerSecond:60e6}),q=[];m.ondataavailable=e=>q.push(e.data);m.onstop=async()=>{const b=new Uint8Array(await new Blob(q).arrayBuffer());let t='';for(let i=0;i<b.length;i+=32768)t+=String.fromCharCode.apply(null,b.subarray(i,i+32768));d(btoa(t))};m.start();setTimeout(()=>m.stop(),s*1000)})", float(sec))
                    import base64; open(f'{OUT}/{nm}.webm', 'wb').write(base64.b64decode(r)); print('rec', nm, len(r) * 3 // 4)
                elif k == 'snap':
                    async with pg.expect_download(timeout=60000) as d: await pg.evaluate("document.querySelector('#snap').click()")
                    f = await d.value; await f.save_as(f'{OUT}/{v}_' + f.suggested_filename); print('snap', f.suggested_filename, os.path.getsize(f'{OUT}/{v}_' + f.suggested_filename), round(time.time() - t, 1))
                elif k == 'click': x, y = v.split(','); await pg.mouse.click(float(x), float(y))
                elif k == 'wheel': x, y, d = v.split(','); await pg.mouse.move(float(x), float(y)); await pg.mouse.wheel(0, float(d))
                elif k == 'key': await pg.keyboard.press(v)
            except Exception as e: print(k, v[:50], 'ERR', str(e)[:500])
        print('ERRS', '\n'.join(dict.fromkeys(x for x in errs if 'GPU stall' not in x and 'accounts.google' not in x))[:4000]); await b.close()
asyncio.run(main()); srv.shutdown()
