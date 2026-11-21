"""Local read-only progress page for the Stockfish gauntlet (docs/EVALUATION.md section 6).

    python scripts/sf_monitor.py                 # then open http://localhost:8766
    python scripts/sf_monitor.py --log logs/sf-gauntlet-w1.txt --port 8766

Reads the fastchess output (UTF-16 is handled) and never writes anything.
Per player: games, W/D/L, score. For each Wyrdmate level: score against every
Stockfish level and a rough UCI_Elo equivalent (the Stockfish level where the
score crosses 50%, linear interpolation; rough, see EVALUATION.md section 6).
"""

import argparse
import json
import os
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIN = re.compile(r"^Finished game (\d+) \((\S+) vs (\S+)\): (1-0|0-1|1/2-1/2)")
START = re.compile(r"^Started game (\d+) of (\d+)")
SF = re.compile(r"^sf(\d+)$")


def read_text(path):
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return None
    return raw.replace(b"\x00", b"").decode("utf-8", "ignore")  # fastchess logs may be UTF-16


def collect(path):
    text = read_text(path)
    if text is None:
        return None
    total = 0
    done = {}
    pair = {}  # (a, b) -> [a wins, draws, a losses]
    for line in text.replace("\r", "").split("\n"):
        m = START.match(line)
        if m:
            total = int(m.group(2))
        m = FIN.match(line)
        if not m:
            continue
        g, w, b, r = int(m.group(1)), m.group(2), m.group(3), m.group(4)
        if g in done:
            continue
        done[g] = 1
        res = {"1-0": 0, "1/2-1/2": 1, "0-1": 2}[r]  # index from white's view
        for a, o, idx in ((w, b, res), (b, w, 2 - res)):
            t = pair.setdefault((a, o), [0, 0, 0])
            t[idx] += 1
    players = {}
    for (a, o), t in pair.items():
        p = players.setdefault(a, [0, 0, 0])
        for i in range(3):
            p[i] += t[i]
    return {"total": total, "done": len(done), "pair": pair, "players": players, "text": text}


def score(t):
    n = sum(t)
    return (t[0] + 0.5 * t[1]) / n if n else None


def equiv(name, pair):
    pts = []
    for (a, o), t in pair.items():
        m = SF.match(o)
        if a == name and m and sum(t):
            pts.append((int(m.group(1)), score(t)))
    pts.sort()
    for (e1, s1), (e2, s2) in zip(pts, pts[1:]):
        if s1 >= 0.5 >= s2 and s1 != s2:
            return round(e1 + (e2 - e1) * (s1 - 0.5) / (s1 - s2))
    if pts and pts[0][1] < 0.5:
        return "<%d" % pts[0][0]
    if pts and pts[-1][1] > 0.5:
        return ">%d" % pts[-1][0]
    return None


def snapshot(path, started):
    d = collect(path)
    if d is None:
        return {"error": "log not found: " + path}
    sfs = sorted((n for n in d["players"] if SF.match(n)), key=lambda n: int(n[2:]))
    ws = sorted((n for n in d["players"] if n.startswith("w")), key=lambda n: int(n[1:]) if n[1:].isdigit() else 0)
    rows = []
    for n in sfs + ws:
        t = d["players"][n]
        rows.append({"name": n, "games": sum(t), "w": t[0], "d": t[1], "l": t[2], "score": score(t),
                     "equiv": equiv(n, d["pair"]) if n in ws else None})
    grid = {w: {s: (score(d["pair"][(w, s)]), sum(d["pair"][(w, s)])) if (w, s) in d["pair"] else None
                for s in sfs} for w in ws}
    try:
        mt = os.path.getmtime(path)
        ctime = os.path.getctime(path)
    except OSError:
        mt = ctime = time.time()
    elapsed = max(1.0, mt - ctime)
    eta = None
    if d["done"] and d["total"] and d["done"] < d["total"]:
        eta = elapsed / d["done"] * (d["total"] - d["done"])
    finished = "Finished match" in d["text"]
    return {"total": d["total"], "done": d["done"], "finished": finished, "eta_s": eta,
            "stale_s": time.time() - mt, "rows": rows, "sfs": sfs, "ws": ws,
            "grid": {w: {s: g for s, g in r.items()} for w, r in grid.items()},
            "now": time.strftime("%H:%M:%S")}


PAGE = """<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Wyrdmate SF monitor</title><style>
body{font:14px system-ui,sans-serif;max-width:900px;margin:24px auto;padding:0 16px;color:#1f1f1e;background:#fff}
@media(prefers-color-scheme:dark){body{background:#1b1b1a;color:#eee}td,th{border-color:#444!important}}
h1{margin:0}.sub{color:#777;margin-bottom:16px}.bar{height:14px;background:#ddd;border-radius:7px;overflow:hidden}
.bar>i{display:block;height:100%;background:#20b27c}table{border-collapse:collapse;width:100%;margin:8px 0 20px}
td,th{border-bottom:1px solid #ddd;padding:4px 8px;text-align:right}td:first-child,th:first-child{text-align:left}
td.up{background:#d4f2e3;color:#0b6b43;font-weight:600}
@media(prefers-color-scheme:dark){td.up{background:#1d4a38;color:#8fe3bb}}
.big{font-size:28px;font-weight:700}.w{font-weight:700}.warn{color:#c0392b}h2{margin:20px 0 4px;font-size:16px}
</style></head><body><h1>Wyrdmate SF monitor</h1><div class=sub id=sub></div><div id=out>loading...</div>
<script>
const pct=x=>x==null?'-':(x*100).toFixed(1)+'%';
function fmt(s){if(s==null)return'-';s=Math.round(s);const h=Math.floor(s/3600),m=Math.floor(s%3600/60);return h?h+' h '+m+' min':m+' min'}
async function tick(){
 let d;try{d=await (await fetch('/api')).json()}catch(e){return}
 document.getElementById('sub').textContent='updated '+(d.now||'')+' · refreshes every 3 s · read-only';
 if(d.error){out.innerHTML='<div class=warn>'+d.error+'</div>';return}
 const p=d.total?d.done/d.total:0;
 let h='<div class=big>'+d.done+' / '+d.total+' games ('+pct(p)+')</div><div class=bar><i style="width:'+(p*100)+'%"></i></div>';
 h+='<p>'+(d.finished?'finished':'running')+' · ETA '+(d.finished?'-':fmt(d.eta_s))+(d.stale_s>120&&!d.finished?' <span class=warn>· log not updated for '+fmt(d.stale_s)+'</span>':'')+'</p>';
 h+='<h2>Players</h2><table><tr><th>player<th>games<th>W<th>D<th>L<th>score<th>UCI_Elo equiv.</tr>';
 for(const r of d.rows)h+='<tr><td'+(r.name[0]=='w'?' class=w':'')+'>'+r.name+'<td>'+r.games+'<td>'+r.w+'<td>'+r.d+'<td>'+r.l+'<td>'+pct(r.score)+'<td>'+(r.equiv??'')+'</tr>';
 h+='</table><h2>Wyrdmate score vs each Stockfish level</h2><table><tr><th>level'+d.sfs.map(s=>'<th>'+s).join('')+'</tr>';
 for(const w of d.ws){h+='<tr><td class=w>'+w;for(const s of d.sfs){const g=d.grid[w][s];h+='<td'+(g&&g[0]>0.5?' class=up':'')+'>'+(g?pct(g[0])+' <small>('+g[1]+')</small>':'-')}h+='</tr>'}
 h+='</table><p class=sub>Equivalent = Stockfish UCI_Elo where the score crosses 50% (linear interpolation, rough; fewer than ~40 games per pair is noisy).</p>';
 out.innerHTML=h}
tick();setInterval(tick,3000);
</script></body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", default=os.path.join(ROOT, "logs", "sf-gauntlet-w1.txt"))
    ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--host", default="127.0.0.1", help="bind address; 0.0.0.0 makes the page reachable from the LAN")
    a = ap.parse_args()
    started = time.time()

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.startswith("/api"):
                body, ctype = json.dumps(snapshot(a.log, started)).encode(), "application/json"
            else:
                body, ctype = PAGE.encode(), "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    print("SF monitor on http://localhost:%d (log %s)" % (a.port, a.log))
    ThreadingHTTPServer((a.host, a.port), H).serve_forever()


if __name__ == "__main__":
    main()
