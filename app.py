import os, json, time, urllib.parse
from datetime import datetime, timezone, timedelta
from http.server import HTTPServer, BaseHTTPRequestHandler

ADMIN_PASS = "123456"
DATA_FILE = "oasis_2d_v3.json"
TIMES = ("5:00 PM", "6:00 PM", "7:00 PM", "8:00 PM", "9:00 PM", "10:00 PM")
MM_TZ = timezone(timedelta(hours=6, minutes=30))

def today_str(): return datetime.now(MM_TZ).strftime("%Y/%m/%d")
def is_wednesday(): return datetime.now(MM_TZ).weekday() == 2

def load_data():
    td = today_str()
    if not os.path.exists(DATA_FILE):
        d = {"date": td, "vals": ["", "", "", "", "", ""], "set_v": "12,380.30", "val_v": "272,370.67", "history": []}
        save_data(d); return d
    with open(DATA_FILE, "r") as f: d = json.load(f)
    d.setdefault("history", []); d.setdefault("set_v", "12,380.30"); d.setdefault("val_v", "272,370.67")
    if len(d.get("vals", [])) != 6: d["vals"] = (d.get("vals", []) + [""]*6)[:6]
    if d.get("date") != td and datetime.now(MM_TZ).hour >= 14:
        if any(d.get("vals", [])): d["history"] = ([{"date": d["date"], "vals": d["vals"]}] + d["history"])[:60]
        d["date"], d["vals"] = td, ["", "", "", "", "", ""]; save_data(d)
    return d

def save_data(d):
    with open(DATA_FILE, "w") as f: json.dump(d, f)

def get_public_state(data):
    if is_wednesday():
        return {"date": data["date"], "vals": ["Close Day"]*6, "rolling_idx": -1, "set_v": "Close Day", "val_v": "Close Day", "closed": True}
    now = datetime.now(MM_TZ)
    sec = now.hour * 3600 + now.minute * 60 + now.second
    if sec >= 84600 or sec < 50400:
        return {"date": data["date"], "vals": ["00"]*6, "rolling_idx": -1, "set_v": "0,000.00", "val_v": "000,000.00", "closed": False}
    lock_secs = (61190, 64790, 68390, 71990, 75590, 79190)
    pub_vals, rolling_idx = [], -1
    for i in range(6):
        if sec >= lock_secs[i] and data["vals"][i]: pub_vals.append(data["vals"][i])
        else:
            pub_vals.append("")
            if rolling_idx == -1 and (i == 0 or sec >= (lock_secs[i-1] + 1810)): rolling_idx = i
    return {"date": data["date"], "vals": pub_vals, "rolling_idx": rolling_idx, "set_v": data["set_v"], "val_v": data["val_v"], "closed": False}

DESERT_BG = """<svg style="position:fixed;inset:0;width:100%;height:100%;z-index:0;pointer-events:none" viewBox="0 0 400 800" preserveAspectRatio="none"><defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#fef3c7"/><stop offset="45%" stop-color="#fbbf24"/><stop offset="100%" stop-color="#d97706"/></linearGradient></defs><rect width="400" height="800" fill="url(#sky)"/><circle cx="310" cy="145" r="52" fill="#fffbeb" opacity="0.65"/><path d="M0 430 Q120 350 250 420 T400 390 L400 800 L0 800 Z" fill="#f59e0b" opacity="0.55"/><path d="M0 520 Q160 440 280 530 T400 500 L400 800 L0 800 Z" fill="#d97706" opacity="0.72"/><path d="M0 630 Q140 570 290 640 T400 610 L400 800 L0 800 Z" fill="#92400e" opacity="0.88"/></svg>"""

CSS = """<meta name='viewport' content='width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no'><style>*{box-sizing:border-box;-webkit-user-select:none;user-select:none}input{-webkit-user-select:text;user-select:text}html,body{position:fixed;inset:0;overflow-y:auto;overscroll-behavior:none;font-family:sans-serif;background:#f59e0b;color:#1e1b4b;margin:0;padding:30px 14px 18px;min-height:100vh}.wrap{position:relative;z-index:1;width:100%;max-width:460px;margin:auto}.top{display:flex;align-items:center;justify-content:space-between;padding:2px 0 4px}.brand h1{font-size:25px;font-weight:900;letter-spacing:1px;color:#064e3b;-webkit-text-stroke:1.2px #ffffff;paint-order:stroke fill;text-shadow:0 2px 6px rgba(6,78,59,.25);margin:0}.btn-h{background:rgba(255,255,255,.94);border:1.5px solid #d97706;color:#78350f;padding:7px 14px;border-radius:12px;text-decoration:none;font-size:12px;font-weight:900;cursor:pointer;box-shadow:0 4px 10px rgba(120,53,15,.18)}.big{text-align:center;font-family:'Trebuchet MS',Verdana,sans-serif;font-size:96px;font-weight:900;letter-spacing:3px;background:linear-gradient(180deg,#ffffff 20%,#fef08a 60%,#f59e0b 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;-webkit-text-stroke:2.2px #78350f;paint-order:stroke fill;filter:drop-shadow(0 5px 14px rgba(120,53,15,.45));line-height:1.05;margin:2px 0 8px}.big-cls{font-family:sans-serif;font-size:44px;padding:16px 0}.upd{background:rgba(255,255,255,.94);border:1.5px solid #d97706;border-radius:30px;padding:6px 14px;text-align:center;font-size:13px;color:#78350f;font-weight:bold;margin:0 auto 10px;max-width:350px;display:flex;align-items:center;justify-content:center;gap:7px;box-shadow:0 4px 12px rgba(120,53,15,.15)}.dot-r{width:9px;height:9px;background:#ef4444;border-radius:50%;display:inline-block}.chk-g{display:inline-flex;align-items:center;justify-content:center;width:18px;height:18px;background:#10b981;color:#fff;border-radius:50%;font-size:12px;font-weight:900}.sv-box{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin-bottom:10px}.sv-card{background:rgba(255,255,255,.94);border:1.5px solid #d97706;border-radius:14px;padding:8px;text-align:center;box-shadow:0 4px 12px rgba(120,53,15,.16)}.sv-lbl{font-size:12px;color:#92400e;margin-bottom:2px;font-weight:bold}.sv-num{font-family:'Trebuchet MS',Verdana,sans-serif;font-size:18px;font-weight:900;color:#065f46}.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}.slot{background:rgba(255,255,255,.94);border:1.5px solid #d97706;border-radius:18px;padding:12px 10px;text-align:center;box-shadow:0 8px 18px rgba(120,53,15,.22)}.sv{font-family:'Trebuchet MS',Verdana,sans-serif;font-size:44px;font-weight:900;letter-spacing:2px;background:linear-gradient(180deg,#059669 15%,#064e3b 95%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;line-height:1.1;min-height:46px;display:flex;align-items:center;justify-content:center}.sv-cls{font-family:sans-serif;font-size:22px}.sl{height:1px;background:linear-gradient(to right,transparent,rgba(217,119,6,.4),transparent);margin:6px 16px}.st{font-size:14px;color:#92400e;font-weight:900}.bot-row{display:flex;align-items:center;gap:8px;margin-top:12px}.note{flex:1;text-align:center;border:1.5px solid #d97706;border-radius:14px;padding:9px 6px;font-size:12px;color:#78350f;font-weight:900;background:rgba(255,255,255,.94);box-shadow:0 4px 12px rgba(120,53,15,.15)}.share-btn{flex-shrink:0;background:rgba(255,255,255,.94);border:1.5px solid #d97706;color:#78350f;padding:9px 12px;border-radius:14px;font-size:12px;font-weight:900;cursor:pointer;box-shadow:0 4px 12px rgba(120,53,15,.15)}.card{background:rgba(255,255,255,.96);border:1.5px solid #d97706;border-radius:18px;padding:16px;margin-top:10px;color:#78350f}.h-card{background:rgba(255,255,255,.95);border:1.5px solid #d97706;border-radius:16px;padding:12px;margin-bottom:12px}.h-dt{color:#78350f;font-weight:900;font-size:14px;margin-bottom:8px;display:flex;justify-content:space-between}.h-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}.h-cell{background:#fef3c7;border:1px solid #f59e0b;border-radius:10px;padding:6px 4px;text-align:center}.h-t{font-size:10px;color:#92400e;font-weight:bold}.h-v{font-family:'Trebuchet MS',Verdana,sans-serif;font-size:19px;font-weight:900;color:#065f46;margin-top:2px}.toast{background:#d1fae5;border:1.5px solid #10b981;color:#065f46;padding:10px;border-radius:12px;text-align:center;font-weight:bold;margin-bottom:12px;font-size:14px}input,button.adm-btn{width:100%;padding:12px;margin:6px 0;border-radius:12px;border:1.5px solid #d97706;font-size:16px;background:#fffbeb;color:#451a03}button.adm-btn{background:linear-gradient(135deg,#f59e0b,#d97706);color:#fff;font-weight:900;border:none;cursor:pointer}</style><script>document.addEventListener('touchmove',function(e){if(e.target.tagName!=='INPUT'&&!e.target.closest('.scroll-ok'))e.preventDefault();},{passive:false});</script>"""

class WebHandler(BaseHTTPRequestHandler):
    def do_HEAD(self): self.send_response(200); self.end_headers()
    def html(self, h): self.send_response(200); self.send_header("Content-type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(h.encode())
    def redir(self, u): self.send_response(302); self.send_header("Location", u); self.end_headers()

    def do_GET(self):
        u, data = urllib.parse.urlparse(self.path), load_data()
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/api":
            self.send_response(200); self.send_header("Content-type", "application/json"); self.end_headers(); self.wfile.write(json.dumps(get_public_state(data)).encode()); return
        if u.path == "/save" and q.get("pw", [""])[0] == ADMIN_PASS:
            data["set_v"] = q.get("set_v", [""])[0].strip() or data["set_v"]
            data["val_v"] = q.get("val_v", [""])[0].strip() or data["val_v"]
            data["vals"] = [q.get(f"v{i}", [""])[0].strip() for i in range(6)]
            save_data(data); self.redir(f"/admin?pw={ADMIN_PASS}&ok=1"); return
        if u.path == "/history":
            pub = get_public_state(data)
            rows = ([] if pub.get("closed") else [{"date": pub["date"], "vals": pub["vals"]}]) + data["history"]
            cards = "".join([f"<div class='h-card'><div class='h-dt'><span>🗓 {r['date']}</span><span style='font-size:11px;color:#fde047'>OASIS 2D</span></div><div class='h-grid'>" + "".join([f"<div class='h-cell'><div class='h-t'>{TIMES[i]}</div><div class='h-v'>{r['vals'][i] or '--'}</div></div>" for i in range(6)]) + "</div></div>" for r in rows])
            self.html(f"<html><head><title>History - OASIS 2D</title>{CSS}</head><body class='scroll-ok' oncontextmenu='return false'>{DESERT_BG}<div class='wrap'><div class='top'><div class='brand'><h1>🌊 OASIS 2D</h1></div><a href='/' class='btn-h'> Back</a></div><div style='margin-top:8px'>{cards}</div></div></body></html>"); return
        if u.path == "/admin":
            pw = q.get("pw", [""])[0]
            if pw != ADMIN_PASS:
                self.html(f"<html><head>{CSS}</head><body>{DESERT_BG}<div class='wrap'><div class='card'><h2 style='text-align:center;color:#fde047'>🔒 ADMIN LOGIN</h2><form action='/admin'><input type='password' name='pw' placeholder='Password'><button class='adm-btn'>ဝင်မည်</button></form></div></div></body></html>"); return

            msg = "<div id='tst' class='toast'> SAVED!</div><script>setTimeout(()=>{{let t=document.getElementById('tst');if(t)t.style.display='none';history.replaceState(null,'','/admin?pw="+pw+"');}},1000);</script>" if q.get("ok") else ""

            cls_note = "<div style='background:#7f1d1d;border:1px solid #ef4444;color:#fecaca;padding:8px;border-radius:8px;text-align:center;margin-bottom:10px;font-size:13px'>🚫 ယနေ့ ဗုဒ္ဓဟူးနေ့ ပိတ်ရက်ဖြစ်ပါသည်</div>" if is_wednesday() else ""
            inp = "".join([f"<div style='width:48%;display:inline-block;margin:1%'><label style='font-size:13px;color:#fde047;font-weight:bold'>{TIMES[i]}</label><input name='v{i}' value='{data['vals'][i]}' placeholder='--'></div>" for i in range(6)])
            self.html(f"<html><head>{CSS}</head><body>{DESERT_BG}<div class='wrap'><div class='card'><div class='brand' style='justify-content:center;margin-bottom:10px'><h1 style='color:#fde047'>🌊 OASIS 2D</h1></div>{msg}{cls_note}<p style='text-align:center;color:#fde047;margin:0 0 10px;font-weight:bold'>🗓 {data['date']} (Auto History)</p><form action='/save'><input type='hidden' name='pw' value='{pw}'><div style='width:48%;display:inline-block;margin:1%'><label style='font-size:13px;color:#67e8f9;font-weight:bold'>SET</label><input name='set_v' value='{data['set_v']}'></div><div style='width:48%;display:inline-block;margin:1%'><label style='font-size:13px;color:#67e8f9;font-weight:bold'>Value</label><input name='val_v' value='{data['val_v']}'></div><div>{inp}</div><button class='adm-btn'> SAVE</button></form><p style='text-align:center;margin-top:14px'><a href='/' style='color:#fde047;text-decoration:none;font-weight:bold'>👁️ Public စာမျက်နှာကြည့်ရန်</a></p></div></div></body></html>"); return

        pub = get_public_state(data)
        slots = "".join([f"<div class='slot'><div class='sv' id='s{i}'>—</div><div class='sl'></div><div class='st'>{TIMES[i]}</div></div>" for i in range(6)])
        self.html(f"<html><head><title>{APP_NAME}</title>{CSS}</head><body oncontextmenu='return false' onselectstart='return false' ondragstart='return false'><div class='wrap'><div class='top'><div class='brand'>{FLAG}<h1>{APP_NAME}</h1></div><div class='top-btns'><a href='/history' class='btn-h'>📅 History</a><button class='btn-h' id='sbtn' onclick='shareApp()'>📤 မျှဝေရန်</button></div></div><div class='big' id='big'>00</div><div class='upd'>🕒 Updated = <span id='clk'></span> <span id='ind' class='dot-r'></span></div><div class='sv-box'><div class='sv-card'><div class='sv-lbl'>SET</div><div class='sv-num' id='setv'>1147.47</div></div><div class='sv-card'><div class='sv-lbl'>Value</div><div class='sv-num' id='valv'>13864.86</div></div></div><div class='grid'>{slots}</div><div class='note'>📅 သောကြာနေ့တိုင်းပိတ်ပါသည်</div></div><script>document.addEventListener('contextmenu',e=>e.preventDefault());document.addEventListener('copy',e=>e.preventDefault());function shareApp(){{let u=window.location.href;if(navigator.share)navigator.share({{title:'{APP_NAME}',url:u}}).catch(()=>{{}});else if(navigator.clipboard){{navigator.clipboard.writeText(u);let b=document.getElementById('sbtn');b.innerText='✅ Copied';setTimeout(()=>b.innerText='📤 မျှဝေရန်',1500);}}}}let st={json.dumps(pub)},step=0,fSet='1147.47',fVal='13864.86';function rnd(n){{let s='';for(let i=0;i<n;i++)s+=Math.floor(Math.random()*10);return s;}}function updTime(){{let n=new Date(),mm=new Date(n.getTime()+(n.getTimezoneOffset()*60000)+(3600000*6.5));let y=mm.getFullYear(),m=String(mm.getMonth()+1).padStart(2,'0'),d=String(mm.getDate()).padStart(2,'0'),hr=mm.getHours(),mn=String(mm.getMinutes()).padStart(2,'0'),sc=String(mm.getSeconds()).padStart(2,'0'),ap=hr>=12?'pm':'am',h12=hr%12||12;document.getElementById('clk').innerText=`${{y}}/${{m}}/${{d}} ${{h12}}:${{mn}}:${{sc}} ${{ap}}`;}}function tick(){{updTime();let big=document.getElementById('big'),ind=document.getElementById('ind');if(st.closed){{big.innerText='Close Day';big.className='big big-cls';ind.className='dot-r';ind.innerText='';document.getElementById('setv').innerText='Close Day';document.getElementById('valv').innerText='Close Day';for(let i=0;i<6;i++){{let el=document.getElementById('s'+i);el.innerText='Close Day';el.className='sv sv-cls';}}setTimeout(tick,2000);return;}}big.className='big';let r=String(Math.floor(Math.random()*100)).padStart(2,'0'),lf=-1;for(let i=0;i<6;i++){{if(st.vals[i])lf=i;let el=document.getElementById('s'+i);el.className='sv';el.innerText=st.vals[i]?st.vals[i]:(i===st.rolling_idx?r:'—');}}let isFixed=(st.rolling_idx===-1&&lf!==-1);let cur=st.rolling_idx!==-1?r:(lf!==-1?st.vals[lf]:'00');big.innerText=cur;if(isFixed){{ind.className='chk-g';ind.innerText='✓';document.getElementById('setv').innerText=fSet.slice(0,-1)+cur[0];document.getElementById('valv').innerText=fVal.slice(0,-1)+cur[1];}}else{{ind.className='dot-r';ind.innerText='';fSet=(10+Math.floor(Math.random()*2))+rnd(2)+'.'+Math.floor(Math.random()*10)+cur[0];fVal=(12+Math.floor(Math.random()*4))+rnd(3)+'.'+Math.floor(Math.random()*10)+cur[1];document.getElementById('setv').innerText=fSet;document.getElementById('valv').innerText=fVal;}}step^=1;setTimeout(tick,step?2000:3000);}}tick();setInterval(()=>{{fetch('/api').then(r=>r.json()).then(d=>{{st=d;}}).catch(()=>{{}});}},1500);</script></body></html>")

if __name__ == "__main__":
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), WebHandler).serve_forever()
