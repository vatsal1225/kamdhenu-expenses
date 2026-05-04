from flask import Flask, request, jsonify
import os, json, urllib.request, urllib.error

app = Flask(__name__)

SUPABASE_URL = "https://browidkiyjgafqtqizdv.supabase.co"
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImJyb3dpZGtpeWpnYWZxdHFpemR2Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3Nzc2MTE5MzQsImV4cCI6MjA5MzE4NzkzNH0._0P74iGGfmJX5wM7sNPSbePIf0k2EenJEgygV54dMN8")

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": "Bearer " + SUPABASE_KEY,
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}

def sb_get(table, params=""):
    url = f"{SUPABASE_URL}/rest/v1/{table}?{params}"
    req = urllib.request.Request(url, headers=HEADERS, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read().decode())
    except Exception as e:
        print(f"sb_get error {table}: {e}")
        return []

def sb_post(table, data):
    url = f"{SUPABASE_URL}/rest/v1/{table}"
    body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, headers=HEADERS, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read().decode())
    except Exception as e:
        print(f"sb_post error {table}: {e}")
        return None

def sb_patch(table, params, data):
    url = f"{SUPABASE_URL}/rest/v1/{table}?{params}"
    body = json.dumps(data).encode()
    h = dict(HEADERS)
    h["Prefer"] = "return=minimal"
    req = urllib.request.Request(url, data=body, headers=h, method="PATCH")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return True
    except Exception as e:
        print(f"sb_patch error {table}: {e}")
        return False

def sb_delete(table, params):
    url = f"{SUPABASE_URL}/rest/v1/{table}?{params}"
    h = dict(HEADERS)
    h["Prefer"] = "return=minimal"
    req = urllib.request.Request(url, headers=h, method="DELETE")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return True
    except Exception as e:
        print(f"sb_delete error {table}: {e}")
        return False

# ── PING ──
@app.route("/api/ping")
def ping():
    return jsonify({"ok": True})

# ── LOGIN ──
@app.route("/api/login", methods=["POST"])
def login():
    d = request.json
    uid = d.get("id","").strip()
    pw  = d.get("password","").strip()
    role= d.get("role","").strip()
    rows = sb_get("users", f"id=eq.{urllib.parse.quote(uid)}&password=eq.{urllib.parse.quote(pw)}&role=eq.{role}&select=*")
    if not rows:
        return jsonify({"ok": False, "msg": "Wrong ID or password"}), 401
    return jsonify({"ok": True, "user": rows[0]})

# ── GET USERS ──
@app.route("/api/users", methods=["GET"])
def get_users():
    rows = sb_get("users", "role=eq.employee&order=id.asc&select=*")
    return jsonify(rows)

# ── ADD USER ──
@app.route("/api/users", methods=["POST"])
def add_user():
    d = request.json
    # Get last employee ID
    rows = sb_get("users", "id=like.E*&order=id.desc&limit=1&select=id")
    if rows:
        try:
            last_num = int(rows[0]["id"][1:])
        except:
            last_num = 8
        new_id = "E{:03d}".format(last_num + 1)
    else:
        new_id = "E009"
    result = sb_post("users", {"id": new_id, "name": d["name"], "password": d["password"], "role": "employee"})
    if result is None:
        return jsonify({"ok": False, "msg": "Failed to add user"}), 400
    return jsonify({"ok": True, "empId": new_id})

# ── EDIT USER ──
@app.route("/api/users/<emp_id>", methods=["PUT"])
def update_user(emp_id):
    d = request.json
    data = {"name": d["name"]}
    if d.get("password"):
        data["password"] = d["password"]
    ok = sb_patch("users", f"id=eq.{emp_id}", data)
    return jsonify({"ok": ok})

# ── DELETE USER ──
@app.route("/api/users/<emp_id>", methods=["DELETE"])
def delete_user(emp_id):
    ok = sb_delete("users", f"id=eq.{emp_id}&role=eq.employee")
    return jsonify({"ok": ok})

# ── GET EXPENSES ──
@app.route("/api/expenses", methods=["GET"])
def get_expenses():
    emp_id = request.args.get("empId")
    if emp_id:
        rows = sb_get("expenses", f"emp_id=eq.{emp_id}&order=date.desc,id.desc&select=*")
    else:
        rows = sb_get("expenses", "order=date.desc,id.desc&select=*")
    return jsonify(rows)

# ── ADD EXPENSE ──
@app.route("/api/expenses", methods=["POST"])
def add_expense():
    d = request.json
    data = {
        "emp_id":   d.get("empId"),
        "emp_name": d.get("empName"),
        "date":     d.get("date"),
        "place":    d.get("place"),
        "hq":       d.get("hq",""),
        "from_date":d.get("from",""),
        "to_date":  d.get("to",""),
        "fare":     d.get("fare",0),
        "open_m":   d.get("open",0),
        "close_m":  d.get("close",0),
        "kms":      d.get("kms",0),
        "fuel":     d.get("fuel",0),
        "da":       d.get("da",0),
        "ca":       d.get("ca",0),
        "hotel":    d.get("hotel",0),
        "misc":     d.get("misc",0),
        "total":    d.get("total",0),
        "remarks":  d.get("remarks",""),
        "fuel_mode":d.get("fuelMode","auto")
    }
    result = sb_post("expenses", data)
    if result is None:
        return jsonify({"ok": False, "msg": "Failed to save"}), 400
    return jsonify({"ok": True})

# ── EDIT EXPENSE ──
@app.route("/api/expenses/<int:exp_id>", methods=["PUT"])
def update_expense(exp_id):
    d = request.json
    data = {
        "date":    d.get("date"),
        "place":   d.get("place"),
        "hq":      d.get("hq",""),
        "fare":    d.get("fare",0),
        "open_m":  d.get("open_m",0),
        "close_m": d.get("close_m",0),
        "kms":     d.get("kms",0),
        "fuel":    d.get("fuel",0),
        "da":      d.get("da",0),
        "ca":      d.get("ca",0),
        "hotel":   d.get("hotel",0),
        "misc":    d.get("misc",0),
        "total":   d.get("total",0),
        "remarks": d.get("remarks","")
    }
    ok = sb_patch("expenses", f"id=eq.{exp_id}", data)
    return jsonify({"ok": ok})

# ── DELETE EXPENSE ──
@app.route("/api/expenses/<int:exp_id>", methods=["DELETE"])
def delete_expense(exp_id):
    ok = sb_delete("expenses", f"id=eq.{exp_id}")
    return jsonify({"ok": ok})

# ── FRONTEND ──
@app.route("/")
def index():
    return HTML_PAGE

import urllib.parse

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="theme-color" content="#1855c4">
<title>Kamdhenu Expenses</title>
<style>
*{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:transparent;font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif}
:root{--b:#1855c4;--bd:#1245a0;--g:#15803d;--gl:#dcfce7;--gt:#15803d;--r:#dc2626;--bg:#f1f5f9;--wh:#fff;--bdr:#e2e8f0;--tx:#0f172a;--ts:#64748b;--bl:#eff6ff}
html,body{height:100%;overflow:hidden;background:var(--bg);color:var(--tx)}
#SPLASH{position:fixed;inset:0;background:var(--b);display:flex;flex-direction:column;align-items:center;justify-content:center;z-index:999;gap:12px}
.sic{width:72px;height:72px;background:rgba(255,255,255,.2);border-radius:50%;display:flex;align-items:center;justify-content:center}
.sic svg{width:36px;height:36px;stroke:#fff;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
#SPLASH h1{color:#fff;font-size:22px;font-weight:800}
#SPLASH .sub{color:rgba(255,255,255,.8);font-size:13px}
.pbar{width:200px;height:4px;background:rgba(255,255,255,.3);border-radius:4px;overflow:hidden}
.pfill{height:100%;background:#fff;border-radius:4px;width:0;transition:width .4s}
#splash_msg{color:rgba(255,255,255,.75);font-size:12px;text-align:center;padding:0 24px}
#btn_retry{display:none;padding:10px 28px;background:rgba(255,255,255,.2);border:2px solid rgba(255,255,255,.5);border-radius:10px;color:#fff;font-size:14px;font-weight:600;cursor:pointer}
#LOGIN{position:fixed;inset:0;background:var(--wh);display:none;flex-direction:column;align-items:center;justify-content:center;padding:24px;overflow-y:auto;z-index:100}
#LOGIN.on{display:flex}
.logo{width:68px;height:68px;background:var(--b);border-radius:50%;display:flex;align-items:center;justify-content:center;margin:0 auto 12px}
.logo svg{width:32px;height:32px;stroke:#fff;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.btitle{font-size:20px;font-weight:800;text-align:center}
.bsub{font-size:13px;color:var(--ts);text-align:center;margin-top:4px;margin-bottom:24px}
.lcard{width:100%;max-width:360px}
.rowtabs{display:flex;background:var(--bg);border-radius:12px;padding:4px;margin-bottom:18px}
.rowtab{flex:1;text-align:center;padding:10px;border-radius:9px;font-size:14px;font-weight:600;color:var(--ts);cursor:pointer}
.rowtab.on{background:var(--wh);color:var(--b);box-shadow:0 1px 4px rgba(0,0,0,.12)}
.lf{margin-bottom:13px}
.lf label{display:block;font-size:13px;font-weight:600;color:var(--ts);margin-bottom:5px}
.lf input{width:100%;height:52px;border:2px solid var(--bdr);border-radius:12px;padding:0 15px;font-size:17px;color:var(--tx);outline:none;background:var(--wh);transition:border .2s}
.lf input:focus{border-color:var(--b)}
.BLG{width:100%;height:52px;background:var(--b);color:#fff;border:none;border-radius:12px;font-size:17px;font-weight:700;cursor:pointer;display:flex;align-items:center;justify-content:center;gap:8px}
.BLG:active{background:var(--bd)}
.lerr{color:var(--r);font-size:13px;margin-top:10px;text-align:center;min-height:20px}
#APP{position:fixed;inset:0;display:none;flex-direction:column}
#APP.on{display:flex}
.hdr{height:56px;background:var(--b);display:flex;align-items:center;justify-content:space-between;padding:0 16px;flex-shrink:0}
.hl h2{font-size:15px;font-weight:700;color:#fff}
.hl p{font-size:11px;color:rgba(255,255,255,.75)}
.BOUT{background:rgba(255,255,255,.2);border:none;color:#fff;padding:7px 13px;border-radius:9px;font-size:13px;font-weight:600;cursor:pointer}
.abody{flex:1;overflow-y:auto;-webkit-overflow-scrolling:touch;padding-bottom:72px}
.nav{height:60px;background:var(--wh);border-top:2px solid var(--bdr);display:flex;flex-shrink:0;padding-bottom:env(safe-area-inset-bottom,0)}
.ni{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;border:none;background:none;color:var(--ts);cursor:pointer;font-size:10px;font-weight:600;padding:5px 2px}
.ni.on{color:var(--b)}
.ni svg{width:23px;height:23px;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.pnl{display:none;padding:14px}.pnl.on{display:block}
.card{background:var(--wh);border-radius:16px;box-shadow:0 1px 6px rgba(0,0,0,.07);margin-bottom:12px}
.ch{padding:14px 16px 2px;font-size:11px;font-weight:700;color:var(--ts);text-transform:uppercase;letter-spacing:.07em}
.cb{padding:12px 16px 16px}
.r2{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.ff{margin-bottom:12px}.ff:last-child{margin-bottom:0}
.ff label{display:block;font-size:12px;font-weight:600;color:var(--ts);margin-bottom:5px}
.ff input,.ff select{width:100%;height:50px;border:2px solid var(--bdr);border-radius:10px;padding:0 13px;font-size:16px;color:var(--tx);background:var(--wh);outline:none;-webkit-appearance:none;transition:border .2s}
.ff input:focus{border-color:var(--b)}
.ff input.auto{background:var(--gl);border-color:#6ee7b7;color:var(--gt);font-weight:700;font-size:18px}
.seg{display:flex;background:var(--bg);border-radius:10px;padding:3px;margin-bottom:10px}
.sb{flex:1;padding:9px;text-align:center;font-size:13px;font-weight:600;border-radius:8px;cursor:pointer;color:var(--ts);border:none;background:none}
.sb.on{background:var(--wh);color:var(--b);box-shadow:0 1px 4px rgba(0,0,0,.1)}
.fuelbox{background:var(--gl);border-radius:10px;padding:12px 14px;margin-top:8px}
.fuelbox .famt{font-size:24px;font-weight:800;color:var(--gt)}
.fuelbox .ffrm{font-size:11px;color:var(--gt);margin-top:3px;opacity:.85}
.BSUB{width:100%;height:54px;background:var(--b);color:#fff;border:none;border-radius:12px;font-size:17px;font-weight:700;cursor:pointer;display:flex;align-items:center;justify-content:center;gap:8px}
.BSUB:disabled{background:#94a3b8}
.tprev{text-align:center;font-size:14px;color:var(--ts);margin-top:10px;font-weight:500;min-height:20px}
.toast{position:fixed;bottom:76px;left:50%;transform:translateX(-50%);color:#fff;padding:12px 22px;border-radius:14px;font-size:14px;font-weight:600;box-shadow:0 6px 20px rgba(0,0,0,.2);z-index:9999;opacity:0;transition:opacity .3s;pointer-events:none;max-width:92%;text-align:center}
.toast.on{opacity:1}
.sg{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:12px}
.sc{background:var(--wh);border-radius:14px;padding:14px 16px;box-shadow:0 1px 6px rgba(0,0,0,.07)}
.sc .lb{font-size:12px;color:var(--ts);margin-bottom:4px;font-weight:500}
.sc .vl{font-size:22px;font-weight:800}.sc .vl.b{color:var(--b)}
.ec{background:var(--wh);border-radius:14px;box-shadow:0 1px 6px rgba(0,0,0,.07);padding:14px 16px;margin-bottom:10px}
.ec .etop{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:8px}
.ec .epl{font-size:16px;font-weight:700}
.ec .emt{font-size:12px;color:var(--ts);margin-top:2px}
.ec .eam{font-size:20px;font-weight:800;color:var(--b);white-space:nowrap;margin-left:8px}
.tags{display:flex;flex-wrap:wrap;gap:6px}
.tag{background:var(--bg);border-radius:20px;padding:4px 11px;font-size:11px;font-weight:500}
.tag.g{background:var(--gl);color:var(--gt)}
.fb{background:var(--wh);border-radius:16px;padding:14px 16px;margin-bottom:12px;box-shadow:0 1px 6px rgba(0,0,0,.07)}
.fb h4{font-size:11px;font-weight:700;color:var(--ts);text-transform:uppercase;letter-spacing:.07em;margin-bottom:10px}
.fr{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:8px}
.fr.full{grid-template-columns:1fr}
.ffl label{font-size:11px;font-weight:600;color:var(--ts);display:block;margin-bottom:4px}
.ffl input,.ffl select{width:100%;height:42px;border:2px solid var(--bdr);border-radius:9px;padding:0 10px;font-size:14px;background:var(--wh);-webkit-appearance:none;outline:none}
.far{display:flex;gap:8px;margin-top:6px}
.BCL{flex:1;height:42px;border:2px solid var(--bdr);background:var(--wh);border-radius:9px;font-size:14px;font-weight:600;cursor:pointer}
.BXL{flex:1;height:42px;background:var(--g);color:#fff;border:none;border-radius:9px;font-size:14px;font-weight:700;cursor:pointer}
.BPD{flex:1;height:42px;background:var(--r);color:#fff;border:none;border-radius:9px;font-size:14px;font-weight:700;cursor:pointer}
.bi{margin-bottom:14px}
.bt{display:flex;justify-content:space-between;font-size:13px;margin-bottom:6px;font-weight:500}
.btr{height:7px;background:var(--bg);border-radius:4px;overflow:hidden}
.bf{height:100%;background:var(--b);border-radius:4px;transition:width .6s}
.erow{background:var(--wh);border-radius:14px;box-shadow:0 1px 6px rgba(0,0,0,.07);padding:14px 16px;margin-bottom:10px}
.erow-top{display:flex;align-items:center;gap:12px}
.av{width:44px;height:44px;border-radius:50%;background:var(--bl);color:var(--b);display:flex;align-items:center;justify-content:center;font-size:15px;font-weight:800;flex-shrink:0}
.einfo{flex:1}.einfo .enm{font-size:15px;font-weight:700}.einfo .eid{font-size:12px;color:var(--ts);margin-top:2px}
.eright{text-align:right;margin-left:auto}.eright .eamt{font-size:15px;font-weight:800;color:var(--b)}.eright .etr{font-size:11px;color:var(--ts)}
.eact{display:flex;gap:8px;margin-top:10px;padding-top:10px;border-top:1px solid var(--bdr)}
.BEDIT{flex:1;height:36px;background:var(--bl);color:var(--b);border:2px solid #bfdbfe;border-radius:8px;font-size:13px;font-weight:700;cursor:pointer}
.BREM{flex:1;height:36px;background:#fee2e2;color:var(--r);border:2px solid #fecaca;border-radius:8px;font-size:13px;font-weight:700;cursor:pointer}
.exp-act{display:flex;gap:8px;margin-top:10px;padding-top:10px;border-top:1px solid var(--bdr)}
.BEEDIT{flex:1;height:34px;background:var(--bl);color:var(--b);border:2px solid #bfdbfe;border-radius:8px;font-size:12px;font-weight:700;cursor:pointer}
.BEDEL{flex:1;height:34px;background:#fee2e2;color:var(--r);border:2px solid #fecaca;border-radius:8px;font-size:12px;font-weight:700;cursor:pointer}
.aecard{background:var(--wh);border-radius:16px;box-shadow:0 1px 6px rgba(0,0,0,.07);padding:16px;margin-bottom:12px}
.aecard h4{font-size:12px;font-weight:700;color:var(--ts);text-transform:uppercase;letter-spacing:.07em;margin-bottom:12px}
.BAE{width:100%;height:50px;background:var(--b);color:#fff;border:none;border-radius:12px;font-size:15px;font-weight:700;cursor:pointer;display:flex;align-items:center;justify-content:center;gap:8px;margin-top:4px}
.ferr{color:var(--r);font-size:13px;margin-top:8px;font-weight:500}
.fsuc{background:var(--gl);color:var(--gt);padding:10px 13px;border-radius:10px;font-size:13px;margin-top:8px;font-weight:500}
.empty{text-align:center;padding:50px 24px;color:var(--ts)}.empty p{font-size:15px;margin-top:8px}
.spin{width:24px;height:24px;border:3px solid rgba(255,255,255,.3);border-top-color:#fff;border-radius:50%;animation:spin .7s linear infinite;display:inline-block}
.ldspin{width:30px;height:30px;border:3px solid var(--bdr);border-top-color:var(--b);border-radius:50%;animation:spin .7s linear infinite;margin:40px auto;display:block}
@keyframes spin{to{transform:rotate(360deg)}}
.overlay{position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:500;display:flex;align-items:center;justify-content:center;padding:20px}
.mbox{background:var(--wh);border-radius:20px;padding:24px;width:100%;max-width:360px;box-shadow:0 8px 40px rgba(0,0,0,.25);max-height:88vh;overflow-y:auto}
.mbox h3{font-size:17px;font-weight:700;margin-bottom:18px}
.mf{margin-bottom:13px}
.mf label{display:block;font-size:13px;font-weight:600;color:var(--ts);margin-bottom:5px}
.mf input{width:100%;height:50px;border:2px solid var(--bdr);border-radius:10px;padding:0 13px;font-size:16px;outline:none;color:var(--tx);background:var(--wh)}
.mf input:focus{border-color:var(--b)}
.mf input[readonly]{background:var(--bg);color:var(--ts)}
.mbtns{display:flex;gap:10px;margin-top:18px}
.MSAVE{flex:1;height:48px;background:var(--b);color:#fff;border:none;border-radius:10px;font-size:15px;font-weight:700;cursor:pointer}
.MCANCEL{flex:1;height:48px;background:var(--bg);color:var(--tx);border:none;border-radius:10px;font-size:15px;font-weight:600;cursor:pointer}
.dbox{background:var(--wh);border-radius:20px;padding:28px 24px;width:100%;max-width:320px;text-align:center;box-shadow:0 8px 40px rgba(0,0,0,.25)}
.dbox .dico{font-size:44px;margin-bottom:12px}
.dbox h3{font-size:17px;font-weight:700;margin-bottom:8px}
.dbox p{font-size:13px;color:var(--ts);margin-bottom:22px;line-height:1.6}
.dbtns{display:flex;gap:10px}
.DDEL{flex:1;height:46px;background:var(--r);color:#fff;border:none;border-radius:10px;font-size:15px;font-weight:700;cursor:pointer}
.DKEEP{flex:1;height:46px;background:var(--bg);color:var(--tx);border:none;border-radius:10px;font-size:15px;font-weight:600;cursor:pointer}
</style>
</head>
<body>
<div id="SPLASH">
  <div class="sic"><svg viewBox="0 0 24 24"><path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/></svg></div>
  <h1>Kamdhenu Organics</h1>
  <p class="sub">Sarkhej, Ahmedabad</p>
  <div class="pbar"><div class="pfill" id="pf"></div></div>
  <p id="splash_msg">Connecting...</p>
  <button id="btn_retry" onclick="location.reload()">Tap to Retry</button>
</div>
<div id="LOGIN">
  <div class="logo"><svg viewBox="0 0 24 24"><path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/></svg></div>
  <div class="btitle">Kamdhenu Organics</div>
  <div class="bsub">Sarkhej, Ahmedabad &mdash; Expense Tracker</div>
  <div class="lcard">
    <div class="rowtabs">
      <div class="rowtab on" id="rte" onclick="setRole('employee')">Employee</div>
      <div class="rowtab" id="rta" onclick="setRole('admin')">Admin</div>
    </div>
    <div class="lf"><label>Employee ID / Username</label><input id="l_id" type="text" placeholder="E001" autocomplete="username"></div>
    <div class="lf"><label>Password</label><input id="l_pw" type="password" placeholder="Enter password"></div>
    <button class="BLG" id="blg" onclick="doLogin()"><span>Sign In</span></button>
    <div class="lerr" id="lerr"></div>
  </div>
</div>
<div id="APP">
  <div class="hdr">
    <div class="hl"><h2 id="ht">Kamdhenu</h2><p id="hs">Welcome</p></div>
    <button class="BOUT" onclick="doLogout()">Sign out</button>
  </div>
  <div class="abody" id="abody">
    <div class="pnl on" id="P-add">
      <div class="card"><div class="ch">Trip Details</div><div class="cb">
        <div class="r2">
          <div class="ff"><label>Date *</label><input type="date" id="f_dt"></div>
          <div class="ff"><label>Visited Place *</label><input type="text" id="f_pl" placeholder="e.g. Surat"></div>
        </div>
        <div class="ff"><label>H.Q.</label><input type="text" id="f_hq" placeholder="e.g. Ahmedabad"></div>
        <div class="r2">
          <div class="ff"><label>From Date</label><input type="date" id="f_fr"></div>
          <div class="ff"><label>To Date</label><input type="date" id="f_to"></div>
        </div>
      </div></div>
      <div class="card"><div class="ch">Vehicle / Travel</div><div class="cb">
        <div class="ff"><label>Fare Rate (&#8377;/km)</label><input type="number" id="f_fa" placeholder="e.g. 8" inputmode="decimal" oninput="rc()"></div>
        <div class="r2">
          <div class="ff"><label>Open Mitter (km)</label><input type="number" id="f_op" placeholder="Opening" inputmode="numeric" oninput="rc()"></div>
          <div class="ff"><label>Closing Mitter (km)</label><input type="number" id="f_cl" placeholder="Closing" inputmode="numeric" oninput="rc()"></div>
        </div>
        <div class="ff"><label>Covered KMs <span style="color:var(--gt);font-size:11px;font-weight:700">&#9679; AUTO</span></label>
          <input type="number" id="f_km" class="auto" placeholder="Auto-calculated" readonly></div>
        <div class="ff">
          <label>Fuel (&#8377;)</label>
          <div class="seg">
            <button class="sb on" id="sba" onclick="setFM('auto')">Auto (KMs &times; Rate)</button>
            <button class="sb" id="sbm" onclick="setFM('manual')">Manual</button>
          </div>
          <div id="faw">
            <div class="ff" style="margin-bottom:0"><label>Override rate (&#8377;/km) optional</label>
              <input type="number" id="f_fr2" placeholder="Leave blank = fare rate" inputmode="decimal" oninput="rc()"></div>
            <div class="fuelbox"><div class="famt" id="fav">&#8377; 0</div><div class="ffrm" id="ffv">Enter readings + fare to calculate</div></div>
          </div>
          <div id="fmw" style="display:none">
            <input type="number" id="f_fm" placeholder="Enter fuel amount &#8377;" inputmode="numeric" oninput="up()"
              style="width:100%;height:50px;border:2px solid var(--bdr);border-radius:10px;padding:0 13px;font-size:16px;outline:none;margin-top:4px">
          </div>
        </div>
      </div></div>
      <div class="card"><div class="ch">Allowances &amp; Other</div><div class="cb">
        <div class="r2">
          <div class="ff"><label>D.A. (&#8377;)</label><input type="number" id="f_da" placeholder="0" inputmode="numeric" oninput="up()"></div>
          <div class="ff"><label>C.A. (&#8377;)</label><input type="number" id="f_ca" placeholder="0" inputmode="numeric" oninput="up()"></div>
        </div>
        <div class="r2">
          <div class="ff"><label>Hotel (&#8377;)</label><input type="number" id="f_ht" placeholder="0" inputmode="numeric" oninput="up()"></div>
          <div class="ff"><label>Misc (&#8377;)</label><input type="number" id="f_mc" placeholder="0" inputmode="numeric" oninput="up()"></div>
        </div>
        <div class="ff"><label>Remarks</label><input type="text" id="f_rm" placeholder="Any notes..."></div>
      </div></div>
      <button class="BSUB" id="bsub" onclick="sub()">&#10003; Submit Expense</button>
      <div class="tprev" id="tprev"></div>
      <div style="height:14px"></div>
    </div>
    <div class="pnl" id="P-his">
      <div class="fb"><h4>Filter &amp; Export</h4>
        <div class="fr">
          <div class="ffl"><label>From Date</label><input type="date" id="hf1" onchange="rH()"></div>
          <div class="ffl"><label>To Date</label><input type="date" id="hf2" onchange="rH()"></div>
        </div>
        <div class="far"><button class="BCL" onclick="clrH()">Clear</button><button class="BXL" onclick="xE(false)">&#8595; Excel</button><button class="BPD" onclick="xP(false)">&#8595; PDF</button></div>
      </div>
      <div id="HL"></div>
    </div>
    <div class="pnl" id="P-ov">
      <div class="fb"><h4>Filter &amp; Export</h4>
        <div class="fr">
          <div class="ffl"><label>From Date</label><input type="date" id="of1" onchange="rO()"></div>
          <div class="ffl"><label>To Date</label><input type="date" id="of2" onchange="rO()"></div>
        </div>
        <div class="fr full"><div class="ffl"><label>Employee</label>
          <select id="of3" onchange="rO()"><option value="">All Employees</option></select>
        </div></div>
        <div class="far"><button class="BCL" onclick="clrO()">Clear</button><button class="BXL" onclick="xE(true)">&#8595; Excel</button><button class="BPD" onclick="xP(true)">&#8595; PDF</button></div>
      </div>
      <div id="OC"></div>
    </div>
    <div class="pnl" id="P-all">
      <div class="fb"><h4>Filter &amp; Export</h4>
        <div class="fr">
          <div class="ffl"><label>From Date</label><input type="date" id="af1" onchange="rA()"></div>
          <div class="ffl"><label>To Date</label><input type="date" id="af2" onchange="rA()"></div>
        </div>
        <div class="fr full"><div class="ffl"><label>Employee</label>
          <select id="af3" onchange="rA()"><option value="">All Employees</option></select>
        </div></div>
        <div class="far"><button class="BCL" onclick="clrA()">Clear</button><button class="BXL" onclick="xE(true)">&#8595; Excel</button><button class="BPD" onclick="xP(true)">&#8595; PDF</button></div>
      </div>
      <div id="AC"></div>
    </div>
    <div class="pnl" id="P-emp">
      <div class="aecard"><h4>Add New Employee</h4>
        <div class="ff"><label>Full Name</label><input type="text" id="ne_nm" placeholder="Full name"></div>
        <div class="ff" style="margin-bottom:0"><label>Login Password</label><input type="password" id="ne_pw" placeholder="Set password"></div>
        <button class="BAE" id="bae" onclick="addEmp()"><span>Add Employee</span></button>
        <div id="ae_err" class="ferr"></div>
        <div id="ae_suc" class="fsuc" style="display:none"></div>
      </div>
      <div id="EL"></div>
    </div>
  </div>
  <nav class="nav" id="nav"></nav>
</div>
<div id="editEmpModal" class="overlay" style="display:none">
  <div class="mbox">
    <h3>&#9998; Edit Employee</h3>
    <div class="mf"><label>Login ID</label><input type="text" id="eem_id" readonly></div>
    <div class="mf"><label>Full Name</label><input type="text" id="eem_nm" placeholder="Full name"></div>
    <div class="mf"><label>New Password <span style="font-size:11px;font-weight:400;color:var(--ts)">(blank=keep)</span></label>
      <input type="password" id="eem_pw" placeholder="Leave blank to keep current"></div>
    <div id="eem_err" style="color:var(--r);font-size:13px;min-height:16px"></div>
    <div class="mbtns"><button class="MCANCEL" onclick="closeEEM()">Cancel</button><button class="MSAVE" id="btn_eem_save" onclick="saveEEM()">Save</button></div>
  </div>
</div>
<div id="delEmpModal" class="overlay" style="display:none">
  <div class="dbox">
    <div class="dico">&#128465;</div><h3>Remove Employee?</h3>
    <p id="dem_msg"></p>
    <div class="dbtns"><button class="DKEEP" onclick="closeDEM()">Cancel</button><button class="DDEL" id="btn_dem_del" onclick="confirmDEM()">Yes, Remove</button></div>
  </div>
</div>
<div id="editExpModal" class="overlay" style="display:none">
  <div class="mbox">
    <h3>&#9998; Edit Expense</h3>
    <div class="mf"><label>Date</label><input type="date" id="ee_dt"></div>
    <div class="mf"><label>Visited Place</label><input type="text" id="ee_pl" placeholder="Place"></div>
    <div class="mf"><label>H.Q.</label><input type="text" id="ee_hq" placeholder="HQ"></div>
    <div class="mf"><label>Fare/km (&#8377;)</label><input type="number" id="ee_fa" inputmode="decimal"></div>
    <div class="mf"><label>Open Mitter</label><input type="number" id="ee_op" inputmode="numeric"></div>
    <div class="mf"><label>Closing Mitter</label><input type="number" id="ee_cl" inputmode="numeric"></div>
    <div class="mf"><label>Covered KMs</label><input type="number" id="ee_km" inputmode="numeric"></div>
    <div class="mf"><label>Fuel (&#8377;)</label><input type="number" id="ee_fu" inputmode="numeric"></div>
    <div class="mf"><label>D.A. (&#8377;)</label><input type="number" id="ee_da" inputmode="numeric"></div>
    <div class="mf"><label>C.A. (&#8377;)</label><input type="number" id="ee_ca" inputmode="numeric"></div>
    <div class="mf"><label>Hotel (&#8377;)</label><input type="number" id="ee_ht" inputmode="numeric"></div>
    <div class="mf"><label>Misc (&#8377;)</label><input type="number" id="ee_mc" inputmode="numeric"></div>
    <div class="mf"><label>Remarks</label><input type="text" id="ee_rm" placeholder="Notes..."></div>
    <div id="ee_err" style="color:var(--r);font-size:13px;min-height:16px"></div>
    <div class="mbtns"><button class="MCANCEL" onclick="closeEE()">Cancel</button><button class="MSAVE" id="btn_ee_save" onclick="saveEE()">Save</button></div>
  </div>
</div>
<div id="delExpModal" class="overlay" style="display:none">
  <div class="dbox">
    <div class="dico">&#128465;</div><h3>Delete Expense?</h3>
    <p id="dex_msg"></p>
    <div class="dbtns"><button class="DKEEP" onclick="closeDEX()">Cancel</button><button class="DDEL" id="btn_dex_del" onclick="confirmDEX()">Yes, Delete</button></div>
  </div>
</div>
<div class="toast" id="toast"></div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf-autotable/3.5.31/jspdf.plugin.autotable.min.js"></script>
<script>
var CUR=null,ROLE='employee',FM='auto',ACT='add',EXP=[],USERS=[];
var pct=5,pit=setInterval(function(){pct=Math.min(pct+8,88);document.getElementById('pf').style.width=pct+'%';},300);
var secs=0,sit=setInterval(function(){secs++;if(secs===5)document.getElementById('splash_msg').textContent='Waking up server...';if(secs===15)document.getElementById('splash_msg').textContent='Almost ready...';if(secs===30){document.getElementById('splash_msg').textContent='Taking longer. Please retry.';document.getElementById('btn_retry').style.display='block';}},1000);
function doneSplash(){clearInterval(pit);clearInterval(sit);document.getElementById('pf').style.width='100%';setTimeout(function(){var sp=document.getElementById('SPLASH');sp.style.transition='opacity .4s';sp.style.opacity='0';setTimeout(function(){sp.style.display='none';document.getElementById('LOGIN').classList.add('on');},400);},300);}
function tryPing(){fetch('/api/ping').then(function(r){if(r.ok)doneSplash();else setTimeout(tryPing,2000);}).catch(function(){setTimeout(tryPing,3000);});}
tryPing();
function setRole(r){ROLE=r;document.getElementById('rte').classList.toggle('on',r==='employee');document.getElementById('rta').classList.toggle('on',r==='admin');document.getElementById('l_id').placeholder=r==='admin'?'admin':'E001 - E008';}
function doLogin(){
  var id=(document.getElementById('l_id').value||'').trim(),pw=(document.getElementById('l_pw').value||'').trim();
  if(!id||!pw){document.getElementById('lerr').textContent='Enter ID and password.';return;}
  var btn=document.getElementById('blg');btn.disabled=true;btn.innerHTML='<div class="spin"></div>';
  fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:id,password:pw,role:ROLE})})
  .then(function(r){return r.json();}).then(function(d){
    if(!d.ok){document.getElementById('lerr').textContent=d.msg||'Wrong ID or password.';return;}
    CUR=d.user;document.getElementById('LOGIN').classList.remove('on');document.getElementById('APP').classList.add('on');
    document.getElementById('ht').textContent=CUR.role==='admin'?'Kamdhenu Admin':'Kamdhenu Organics';
    document.getElementById('hs').textContent=CUR.role==='admin'?'Sarkhej, Ahmedabad':'Welcome, '+CUR.name;
    document.getElementById('lerr').textContent='';ACT='add';FM='auto';buildNav();initForm();
    if(CUR.role==='admin')loadUsers();show('add');
  }).catch(function(){document.getElementById('lerr').textContent='Connection error.';})
  .finally(function(){btn.disabled=false;btn.innerHTML='<span>Sign In</span>';});
}
document.getElementById('l_pw').addEventListener('keydown',function(e){if(e.key==='Enter')doLogin();});
function doLogout(){CUR=null;EXP=[];USERS=[];document.getElementById('APP').classList.remove('on');document.getElementById('LOGIN').classList.add('on');document.getElementById('l_id').value='';document.getElementById('l_pw').value='';FM='auto';}
var EN=[{id:'add',lb:'Add',ic:'<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="16"/><line x1="8" y1="12" x2="16" y2="12"/>'},{id:'his',lb:'History',ic:'<path d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/>'}];
var AN=[{id:'ov',lb:'Overview',ic:'<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/>'},{id:'all',lb:'All Exp.',ic:'<path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2"/>'},{id:'emp',lb:'Staff',ic:'<path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2"/><circle cx="9" cy="7" r="4"/>'},{id:'add',lb:'Add',ic:'<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="16"/><line x1="8" y1="12" x2="16" y2="12"/>'}];
function buildNav(){var it=CUR.role==='admin'?AN:EN;document.getElementById('nav').innerHTML=it.map(function(x){return'<button class="ni'+(ACT===x.id?' on':'')+'" onclick="show(\''+x.id+'\')"><svg viewBox="0 0 24 24">'+x.ic+'</svg>'+x.lb+'</button>';}).join('');}
function show(id){ACT=id;document.querySelectorAll('.pnl').forEach(function(p){p.classList.remove('on');});document.getElementById('P-'+id).classList.add('on');buildNav();document.getElementById('abody').scrollTop=0;if(id==='his')rH();if(id==='ov')rO();if(id==='all')rA();if(id==='emp')rEmp();}
function initForm(){document.getElementById('f_dt').value=new Date().toISOString().split('T')[0];['f_pl','f_hq','f_fr','f_to','f_fa','f_op','f_cl','f_fr2','f_da','f_ca','f_ht','f_mc','f_rm'].forEach(function(i){var e=document.getElementById(i);if(e)e.value='';});document.getElementById('f_km').value='';var fm=document.getElementById('f_fm');if(fm)fm.value='';setFM('auto');up();}
function setFM(m){FM=m;document.getElementById('sba').classList.toggle('on',m==='auto');document.getElementById('sbm').classList.toggle('on',m==='manual');document.getElementById('faw').style.display=m==='auto'?'block':'none';document.getElementById('fmw').style.display=m==='manual'?'block':'none';rc();}
function rc(){var op=pf('f_op'),cl=pf('f_cl'),fa=pf('f_fa'),km=cl>op?Math.round(cl-op):0;document.getElementById('f_km').value=km>0?km:'';if(FM==='auto'){var r2=pf('f_fr2')||fa,fu=km>0&&r2>0?Math.round(km*r2):0;document.getElementById('fav').innerHTML='Rs. '+fu.toLocaleString('en-IN');document.getElementById('ffv').textContent=km>0&&r2>0?km+' km x Rs.'+r2+' = Rs.'+fu.toLocaleString('en-IN'):km===0&&(op||cl)?'Closing must be greater than opening':'Enter readings + fare to calculate';}up();}
function up(){var t=pf('f_fa')+gF()+pf('f_da')+pf('f_ca')+pf('f_ht')+pf('f_mc');document.getElementById('tprev').textContent=t>0?'Total: Rs.'+t.toLocaleString('en-IN'):'';}
function gF(){if(FM==='manual')return pf('f_fm');var km=pf('f_km'),fa=pf('f_fa'),r2=pf('f_fr2')||fa;return km>0&&r2>0?Math.round(km*r2):0;}
function pf(id){return parseFloat(document.getElementById(id).value)||0;}
function gs(id){return(document.getElementById(id).value||'').trim();}
function gv(id){var e=document.getElementById(id);return e?e.value||'':'';}
function sub(){
  var dt=gs('f_dt'),pl=gs('f_pl');if(!dt||!pl){toast('Date and Visited Place required','r');return;}
  var btn=document.getElementById('bsub');btn.disabled=true;btn.innerHTML='<div class="spin"></div>';
  var op=pf('f_op'),cl=pf('f_cl'),km=cl>op?Math.round(cl-op):pf('f_km'),fa=pf('f_fa'),fu=gF(),da=pf('f_da'),ca=pf('f_ca'),ht=pf('f_ht'),mc=pf('f_mc'),tot=fa+fu+da+ca+ht+mc;
  fetch('/api/expenses',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({empId:CUR.id,empName:CUR.name,date:dt,place:pl,hq:gs('f_hq'),from:gs('f_fr'),to:gs('f_to'),fare:fa,open:op,close:cl,kms:km,fuel:fu,da:da,ca:ca,hotel:ht,misc:mc,total:tot,remarks:gs('f_rm'),fuelMode:FM})})
  .then(function(r){return r.json();}).then(function(){toast('Rs.'+tot.toLocaleString('en-IN')+' saved for '+pl,'g');initForm();show('his');})
  .catch(function(){toast('Save failed.','r');}).finally(function(){btn.disabled=false;btn.innerHTML='Submit Expense';});
}
function fetchExp(empId,cb){fetch('/api/expenses'+(empId?'?empId='+empId:'')).then(function(r){return r.json();}).then(cb).catch(function(){cb([]);});}
function loadUsers(){fetch('/api/users').then(function(r){return r.json();}).then(function(u){USERS=u;fillSel();}).catch(function(){});}
function fi(rows,f1,f2,emp){return rows.filter(function(e){if(f1&&e.date<f1)return false;if(f2&&e.date>f2)return false;if(emp&&e.emp_id!==emp)return false;return true;});}
function rH(){document.getElementById('HL').innerHTML='<div class="ldspin"></div>';fetchExp(CUR.id,function(rows){EXP=rows;rows=fi(rows,gv('hf1'),gv('hf2'),'');var el=document.getElementById('HL');if(!rows.length){el.innerHTML='<div class="empty"><p>No expenses yet.</p></div>';return;}var tot=rows.reduce(function(a,e){return a+(+e.total||0);},0);el.innerHTML='<div class="sg"><div class="sc"><div class="lb">My Total</div><div class="vl b">Rs.'+tot.toLocaleString('en-IN')+'</div></div><div class="sc"><div class="lb">Trips</div><div class="vl">'+rows.length+'</div></div></div>'+rows.map(function(e){return eCard(e,false);}).join('');});}
function clrH(){document.getElementById('hf1').value='';document.getElementById('hf2').value='';rH();}
function rO(){document.getElementById('OC').innerHTML='<div class="ldspin"></div>';fetchExp('',function(all){EXP=all;var f1=gv('of1'),f2=gv('of2'),em=gv('of3'),rows=fi(all,f1,f2,em),tot=rows.reduce(function(a,e){return a+(+e.total||0);},0);document.getElementById('OC').innerHTML='<div class="sg"><div class="sc"><div class="lb">Total</div><div class="vl b">Rs.'+tot.toLocaleString('en-IN')+'</div></div><div class="sc"><div class="lb">Records</div><div class="vl">'+rows.length+'</div></div><div class="sc"><div class="lb">Employees</div><div class="vl">'+USERS.length+'</div></div><div class="sc"><div class="lb">Avg/Trip</div><div class="vl">Rs.'+(rows.length?Math.round(tot/rows.length).toLocaleString('en-IN'):'0')+'</div></div></div><div class="card"><div class="cb">'+USERS.map(function(em){var a=fi(all,f1,f2,'').filter(function(e){return e.emp_id===em.id;}).reduce(function(s,e){return s+(+e.total||0);},0),c=fi(all,f1,f2,'').filter(function(e){return e.emp_id===em.id;}).length,p=tot?Math.round(a/tot*100):0;return'<div class="bi"><div class="bt"><span><b>'+em.name+'</b> <span style="color:var(--ts);font-size:11px">'+em.id+'</span></span><span style="color:var(--b);font-weight:700">Rs.'+a.toLocaleString('en-IN')+' <span style="color:var(--ts);font-weight:500;font-size:11px">'+c+' trips</span></span></div><div class="btr"><div class="bf" style="width:'+p+'%"></div></div></div>';}).join('')+'</div></div>';});}
function clrO(){['of1','of2','of3'].forEach(function(i){document.getElementById(i).value='';});rO();}
function rA(){document.getElementById('AC').innerHTML='<div class="ldspin"></div>';fetchExp('',function(all){EXP=all;var rows=fi(all,gv('af1'),gv('af2'),gv('af3')),tot=rows.reduce(function(a,e){return a+(+e.total||0);},0),el=document.getElementById('AC');if(!rows.length){el.innerHTML='<div class="empty"><p>No records found</p></div>';return;}el.innerHTML='<div class="sg"><div class="sc"><div class="lb">Grand Total</div><div class="vl b">Rs.'+tot.toLocaleString('en-IN')+'</div></div><div class="sc"><div class="lb">Records</div><div class="vl">'+rows.length+'</div></div></div>'+rows.map(function(e){return eCard(e,true);}).join('');});}
function clrA(){['af1','af2','af3'].forEach(function(i){document.getElementById(i).value='';});rA();}
function eCard(e,adm){var canEdit=!adm&&CUR&&e.emp_id===CUR.id;return'<div class="ec"><div class="etop"><div><div class="epl">'+e.place+'</div><div class="emt">'+(adm?e.emp_name+' &middot; '+e.emp_id+' &middot; ':'')+e.date+(e.hq?' &middot; '+e.hq:'')+'</div></div><div class="eam">Rs.'+(+e.total||0).toLocaleString('en-IN')+'</div></div><div class="tags">'+(e.kms?'<span class="tag g">'+e.kms+' km</span>':'')+(e.fuel?' <span class="tag">Fuel Rs.'+e.fuel+'</span>':'')+(e.da?' <span class="tag">DA Rs.'+e.da+'</span>':'')+(e.ca?' <span class="tag">CA Rs.'+e.ca+'</span>':'')+(e.hotel?' <span class="tag">Hotel Rs.'+e.hotel+'</span>':'')+(e.misc?' <span class="tag">Misc Rs.'+e.misc+'</span>':'')+(e.remarks?' <span class="tag" style="color:var(--ts)">'+e.remarks+'</span>':'')+'</div>'+(canEdit?'<div class="exp-act"><button class="BEEDIT" onclick="openEE('+e.id+')">&#9998; Edit</button><button class="BEDEL" onclick="openDEX('+e.id+',\''+e.place.replace(/'/g,"\\'")+'\')"  >&#128465; Delete</button></div>':'')+'</div>';}
function rEmp(){var el=document.getElementById('EL');el.innerHTML='<div class="ldspin"></div>';fetchExp('',function(all){el.innerHTML=USERS.map(function(em){var rows=all.filter(function(e){return e.emp_id===em.id;}),tot=rows.reduce(function(a,e){return a+(+e.total||0);},0),ini=em.name.split(' ').map(function(w){return w[0];}).join('').slice(0,2).toUpperCase(),sn=em.name.replace(/'/g,"\\'");return'<div class="erow"><div class="erow-top"><div class="av">'+ini+'</div><div class="einfo"><div class="enm">'+em.name+'</div><div class="eid">Login ID: '+em.id+'</div></div><div class="eright"><div class="eamt">Rs.'+tot.toLocaleString('en-IN')+'</div><div class="etr">'+rows.length+' records</div></div></div><div class="eact"><button class="BEDIT" onclick="openEEM(\''+em.id+'\',\''+sn+'\')">&#9998; Edit</button><button class="BREM" onclick="openDEM(\''+em.id+'\',\''+sn+'\')">&#128465; Remove</button></div></div>';}).join('');});}
function addEmp(){var nm=(document.getElementById('ne_nm').value||'').trim(),pw=(document.getElementById('ne_pw').value||'').trim(),eEl=document.getElementById('ae_err'),sEl=document.getElementById('ae_suc');eEl.textContent='';sEl.style.display='none';if(!nm||!pw){eEl.textContent='Name and password required.';return;}var btn=document.getElementById('bae');btn.disabled=true;btn.innerHTML='<div class="spin"></div>';fetch('/api/users',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:nm,password:pw})}).then(function(r){return r.json();}).then(function(d){if(!d.ok){eEl.textContent=d.msg||'Error.';return;}document.getElementById('ne_nm').value='';document.getElementById('ne_pw').value='';sEl.textContent='Added! Login ID: '+d.empId+' | Password: '+pw;sEl.style.display='block';loadUsers();rEmp();}).catch(function(){eEl.textContent='Error.';}).finally(function(){btn.disabled=false;btn.innerHTML='<span>Add Employee</span>';});}
function fillSel(){['of3','af3'].forEach(function(sid){var s=document.getElementById(sid);if(!s)return;var cur=s.value;s.innerHTML='<option value="">All Employees</option>'+USERS.map(function(e){return'<option value="'+e.id+'"'+(cur===e.id?' selected':'')+'>'+e.name+' ('+e.id+')</option>';}).join('');});}
var EEM_ID='';
function openEEM(id,name){EEM_ID=id;document.getElementById('eem_id').value=id;document.getElementById('eem_nm').value=name;document.getElementById('eem_pw').value='';document.getElementById('eem_err').textContent='';document.getElementById('editEmpModal').style.display='flex';}
function closeEEM(){document.getElementById('editEmpModal').style.display='none';}
function saveEEM(){var nm=(document.getElementById('eem_nm').value||'').trim(),pw=(document.getElementById('eem_pw').value||'').trim();if(!nm){document.getElementById('eem_err').textContent='Name required.';return;}var btn=document.getElementById('btn_eem_save');btn.disabled=true;btn.textContent='Saving...';fetch('/api/users/'+EEM_ID,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:nm,password:pw||null})}).then(function(r){return r.json();}).then(function(d){if(!d.ok){document.getElementById('eem_err').textContent=d.msg||'Error';return;}closeEEM();toast(nm+' updated!','g');loadUsers();rEmp();}).catch(function(){document.getElementById('eem_err').textContent='Error.';}).finally(function(){btn.disabled=false;btn.textContent='Save';});}
var DEM_ID='';
function openDEM(id,name){DEM_ID=id;document.getElementById('dem_msg').textContent='Remove "'+name+'" ('+id+')? Their expense records stay.';document.getElementById('delEmpModal').style.display='flex';}
function closeDEM(){document.getElementById('delEmpModal').style.display='none';}
function confirmDEM(){var btn=document.getElementById('btn_dem_del');btn.disabled=true;btn.textContent='Removing...';fetch('/api/users/'+DEM_ID,{method:'DELETE'}).then(function(r){return r.json();}).then(function(){closeDEM();toast('Employee removed','g');loadUsers();rEmp();}).catch(function(){toast('Error','r');}).finally(function(){btn.disabled=false;btn.textContent='Yes, Remove';});}
var EE_ID=null;
function openEE(expId){var e=EXP.find(function(x){return x.id===expId;});if(!e){toast('Not found','r');return;}EE_ID=expId;document.getElementById('ee_dt').value=e.date||'';document.getElementById('ee_pl').value=e.place||'';document.getElementById('ee_hq').value=e.hq||'';document.getElementById('ee_fa').value=e.fare||'';document.getElementById('ee_op').value=e.open_m||'';document.getElementById('ee_cl').value=e.close_m||'';document.getElementById('ee_km').value=e.kms||'';document.getElementById('ee_fu').value=e.fuel||'';document.getElementById('ee_da').value=e.da||'';document.getElementById('ee_ca').value=e.ca||'';document.getElementById('ee_ht').value=e.hotel||'';document.getElementById('ee_mc').value=e.misc||'';document.getElementById('ee_rm').value=e.remarks||'';document.getElementById('ee_err').textContent='';document.getElementById('editExpModal').style.display='flex';}
function closeEE(){document.getElementById('editExpModal').style.display='none';}
function saveEE(){var dt=gs('ee_dt'),pl=gs('ee_pl');if(!dt||!pl){document.getElementById('ee_err').textContent='Date and Place required.';return;}var fa=pf('ee_fa'),fu=pf('ee_fu'),da=pf('ee_da'),ca=pf('ee_ca'),ht=pf('ee_ht'),mc=pf('ee_mc'),tot=fa+fu+da+ca+ht+mc;var btn=document.getElementById('btn_ee_save');btn.disabled=true;btn.textContent='Saving...';fetch('/api/expenses/'+EE_ID,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({date:dt,place:pl,hq:gs('ee_hq'),fare:fa,open_m:pf('ee_op'),close_m:pf('ee_cl'),kms:pf('ee_km'),fuel:fu,da:da,ca:ca,hotel:ht,misc:mc,total:tot,remarks:gs('ee_rm')})}).then(function(r){return r.json();}).then(function(d){if(!d.ok){document.getElementById('ee_err').textContent=d.msg||'Error';return;}closeEE();toast('Updated!','g');rH();}).catch(function(){document.getElementById('ee_err').textContent='Error.';}).finally(function(){btn.disabled=false;btn.textContent='Save';});}
var DEX_ID=null;
function openDEX(expId,place){DEX_ID=expId;document.getElementById('dex_msg').textContent='Delete "'+place+'"? Cannot be undone.';document.getElementById('delExpModal').style.display='flex';}
function closeDEX(){document.getElementById('delExpModal').style.display='none';}
function confirmDEX(){var btn=document.getElementById('btn_dex_del');btn.disabled=true;btn.textContent='Deleting...';fetch('/api/expenses/'+DEX_ID,{method:'DELETE'}).then(function(r){return r.json();}).then(function(){closeDEX();toast('Deleted','g');rH();}).catch(function(){toast('Error','r');}).finally(function(){btn.disabled=false;btn.textContent='Yes, Delete';});}
function getRows(adm){if(!adm)return fi(EXP,gv('hf1'),gv('hf2'),'');var p=ACT==='all';return fi(EXP,gv(p?'af1':'of1'),gv(p?'af2':'of2'),gv(p?'af3':'of3'));}
function xE(adm){if(!window.XLSX){toast('Try again','r');return;}var rows=getRows(adm);if(!rows.length){toast('No records','r');return;}var h=adm?['Emp ID','Name','Date','Place','HQ','Fare/km','Open','Close','KMs','Fuel','DA','CA','Hotel','Misc','Total','Remarks']:['Date','Place','HQ','Fare/km','Open','Close','KMs','Fuel','DA','CA','Hotel','Misc','Total','Remarks'];var b=rows.map(function(e){return adm?[e.emp_id,e.emp_name,e.date,e.place,e.hq||'',e.fare||0,e.open_m||'',e.close_m||'',e.kms||'',e.fuel||0,e.da||0,e.ca||0,e.hotel||0,e.misc||0,e.total||0,e.remarks||'']:[e.date,e.place,e.hq||'',e.fare||0,e.open_m||'',e.close_m||'',e.kms||'',e.fuel||0,e.da||0,e.ca||0,e.hotel||0,e.misc||0,e.total||0,e.remarks||''];});var t=rows.reduce(function(a,e){return a+(+e.total||0);},0),f=new Array(h.length).fill('');f[h.length-2]=t;f[h.length-3]='Grand Total';var ws=XLSX.utils.aoa_to_sheet([h].concat(b,[f])),wb=XLSX.utils.book_new();XLSX.utils.book_append_sheet(wb,ws,'Expenses');XLSX.writeFile(wb,'Kamdhenu_Expenses.xlsx');}
function xP(adm){if(!window.jspdf){toast('Try again','r');return;}var rows=getRows(adm);if(!rows.length){toast('No records','r');return;}var jsPDF=window.jspdf.jsPDF,doc=new jsPDF({orientation:'landscape',unit:'mm',format:'a4'});doc.setFontSize(13);doc.setFont(undefined,'bold');doc.text('Kamdhenu Organics-Sarkhej, Ahmedabad',14,14);doc.setFontSize(9);doc.setFont(undefined,'normal');doc.text('Travelling Expense Statement',14,20);var hd=adm?[['ID','Name','Date','Place','HQ','Fare','Open','Close','KMs','Fuel','DA','CA','Hotel','Misc','Total','Remarks']]:[['Date','Place','HQ','Fare','Open','Close','KMs','Fuel','DA','CA','Hotel','Misc','Total','Remarks']];var bd=rows.map(function(e){return adm?[e.emp_id,e.emp_name,e.date,e.place,e.hq||'',e.fare?'Rs.'+e.fare:'-',e.open_m||'-',e.close_m||'-',e.kms||'-','Rs.'+(e.fuel||0),'Rs.'+(e.da||0),'Rs.'+(e.ca||0),'Rs.'+(e.hotel||0),'Rs.'+(e.misc||0),'Rs.'+(e.total||0),e.remarks||'-']:[e.date,e.place,e.hq||'-',e.fare?'Rs.'+e.fare:'-',e.open_m||'-',e.close_m||'-',e.kms||'-','Rs.'+(e.fuel||0),'Rs.'+(e.da||0),'Rs.'+(e.ca||0),'Rs.'+(e.hotel||0),'Rs.'+(e.misc||0),'Rs.'+(e.total||0),e.remarks||'-'];});var gt=rows.reduce(function(a,e){return a+(+e.total||0);},0),fc=new Array(hd[0].length).fill('');fc[fc.length-2]='Rs.'+gt.toLocaleString('en-IN');fc[fc.length-3]='Grand Total';doc.autoTable({head:hd,body:bd,foot:[fc],startY:26,styles:{fontSize:7,cellPadding:2},headStyles:{fillColor:[24,85,196],textColor:255,fontStyle:'bold'},footStyles:{fillColor:[239,246,255],textColor:[24,85,196],fontStyle:'bold'},alternateRowStyles:{fillColor:[248,250,252]}});doc.save('Kamdhenu_Expenses.pdf');}
function toast(msg,t){var el=document.getElementById('toast');el.textContent=msg;el.style.background=t==='r'?'#dc2626':t==='g'?'#15803d':'#374151';el.classList.add('on');setTimeout(function(){el.classList.remove('on');},3000);}
</script>
</body>
</html>"""
