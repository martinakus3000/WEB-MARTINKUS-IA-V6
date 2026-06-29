import os
import sys
import json
import re
import ast
import operator
import shutil
import difflib
import traceback
import unicodedata
from pathlib import Path
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string
from variants_preguntes import generar_variants_pregunta, tema_principal

try:
    from acudits import ACUDITS, respondre_peticio_acudit
except Exception:
    ACUDITS = []

    def respondre_peticio_acudit(_text):
        return None

try:
    from gpu_rankings import respondre_consulta_gpu as _respondre_consulta_gpu
except Exception:
    _respondre_consulta_gpu = None

# =========================
# MARTINAKUS IA WEB V8
# Compatible amb Render i PC local
# =========================

CARPETA_IA = Path(__file__).resolve().parent

FITXER_CONEIXEMENT = CARPETA_IA / "coneixement.json"
FITXER_BIBLIOTECA = CARPETA_IA / "biblioteca_internet.json"
FITXER_PERFILS = CARPETA_IA / "perfils.json"
FITXER_CONFIG = CARPETA_IA / "config.json"
FITXER_NOTES = CARPETA_IA / "notes.json"
FITXER_HISTORIAL = CARPETA_IA / "historial_web.txt"
FITXER_ACUDITS = CARPETA_IA / "acudits.py"
FITXER_ACUDITS_CURATS = CARPETA_IA / "acudits_curats.json"
CARPETA_BACKUPS = CARPETA_IA / "backups"
CARPETA_BACKUPS.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(CARPETA_IA))

try:
    import chatbot_ia_v7 as cervell
except Exception as error:
    cervell = None
    ERROR_CERVELL = str(error)
else:
    ERROR_CERVELL = ""

    try:
        cervell.CARPETA_IA = CARPETA_IA
        cervell.FITXER_CONEIXEMENT = FITXER_CONEIXEMENT
        cervell.FITXER_BIBLIOTECA = FITXER_BIBLIOTECA
        cervell.FITXER_PERFILS = FITXER_PERFILS
        cervell.FITXER_CONFIG = FITXER_CONFIG
        cervell.FITXER_NOTES = FITXER_NOTES
        cervell.FITXER_HISTORIAL = FITXER_HISTORIAL
        cervell.CARPETA_BACKUPS = CARPETA_BACKUPS

        if hasattr(cervell, "FITXER_PERFIL"):
            cervell.FITXER_PERFIL = CARPETA_IA / "perfil.json"
    except Exception:
        pass

app = Flask(__name__)


HTML = r"""
<!DOCTYPE html>
<html lang="ca">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MARTINAKUS IA</title>
<link rel="icon" type="image/png" href="/static/logo-web.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800&family=Bungee&family=Pacifico&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#0a0f1f;
  --panel:rgba(255,255,255,0.045);
  --panel-strong:rgba(255,255,255,0.07);
  --border:rgba(255,255,255,0.10);
  --text:#eaf0ff; --muted:#9fb0d4; --muted2:#6f80a6;
  --c1:#38bdf8; --c2:#a855f7; --c3:#22d3ee;
  --grad:linear-gradient(135deg,#38bdf8 0%,#7c8cff 50%,#a855f7 100%);
  --ia:#16213e; --ok:#34d399;
  --font-display:'Nunito',system-ui,sans-serif; --logo-size:22px; --logo-ls:.3px; --logo-tt:none;
  --bgglow:
    radial-gradient(900px 500px at -5% -10%, rgba(56,189,248,0.18), transparent 60%),
    radial-gradient(900px 600px at 105% 110%, rgba(168,85,247,0.20), transparent 60%),
    linear-gradient(180deg,#0a0f1f,#0c1224);
}
/* TEMA MARTÍ — estil Tony Hawk's (skate) */
body[data-theme="marti"]{
  --bg:#0c0a08; --text:#fdeede; --muted:#d6b08a; --muted2:#9c7a52;
  --border:rgba(255,160,80,0.16); --panel:rgba(255,140,40,0.06); --panel-strong:rgba(255,140,40,0.12);
  --c1:#ff7a18; --c2:#ff2d55; --c3:#c6ff2e;
  --grad:linear-gradient(135deg,#ffb000 0%,#ff5a00 45%,#ff1f4b 100%);
  --ia:#1c140d;
  --font-display:'Bungee',system-ui,sans-serif; --logo-size:19px; --logo-ls:.5px; --logo-tt:uppercase;
  --bgglow:
    radial-gradient(800px 480px at -5% -10%, rgba(255,120,20,0.22), transparent 60%),
    radial-gradient(820px 560px at 108% 112%, rgba(198,255,46,0.14), transparent 60%),
    radial-gradient(700px 500px at 60% -10%, rgba(255,45,85,0.12), transparent 60%),
    linear-gradient(180deg,#0c0a08,#120c0a);
}
/* TEMA CLÀUDIA — rosa */
body[data-theme="claudia"]{
  --bg:#160a14; --text:#ffe9f4; --muted:#f3a9cd; --muted2:#c97fa5;
  --border:rgba(255,150,200,0.18); --panel:rgba(255,120,180,0.07); --panel-strong:rgba(255,120,180,0.13);
  --c1:#ff8fc7; --c2:#ff4fa3; --c3:#ffd1e6;
  --grad:linear-gradient(135deg,#ffa6d5 0%,#ff5fae 50%,#c850c0 100%);
  --ia:#241020;
  --font-display:'Pacifico',cursive; --logo-size:23px; --logo-ls:.2px; --logo-tt:none;
  --bgglow:
    radial-gradient(900px 520px at -5% -10%, rgba(255,120,190,0.22), transparent 60%),
    radial-gradient(880px 600px at 106% 112%, rgba(200,80,192,0.20), transparent 60%),
    linear-gradient(180deg,#160a14,#1c0c18);
}
*{box-sizing:border-box}
html,body{height:100%}
body{
  margin:0; font-family:'Nunito',system-ui,Segoe UI,Arial,sans-serif;
  color:var(--text); background:var(--bg);
  background-image:var(--bgglow);
  overflow:hidden; transition:background-color .3s, color .3s;
}
.app{display:flex; height:100vh}

/* ---------- PORTADA D'INICI ---------- */
.start-screen{
  position:fixed; inset:0; z-index:100; display:grid; place-items:center; overflow:hidden;
  padding:28px; background:
    radial-gradient(700px 520px at 18% 12%, rgba(56,189,248,.24), transparent 65%),
    radial-gradient(760px 560px at 85% 88%, rgba(168,85,247,.25), transparent 65%),
    linear-gradient(145deg,#070b17 0%,#0a1023 52%,#100923 100%);
  transition:opacity .55s ease, visibility .55s ease;
}
.start-screen::before{
  content:""; position:absolute; inset:-100%; opacity:.18;
  background-image:linear-gradient(rgba(255,255,255,.06) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.06) 1px,transparent 1px);
  background-size:52px 52px; transform:perspective(500px) rotateX(58deg) translateY(18%);
  mask-image:linear-gradient(to bottom,transparent 22%,#000 72%);
}
.start-screen.sortint{opacity:0; visibility:hidden; pointer-events:none}
.start-card{position:relative; width:min(760px,100%); text-align:center; animation:startUp .8s cubic-bezier(.2,.8,.2,1)}
.hero-logo{display:flex; flex-direction:column; align-items:center; gap:24px}
.logo-mark{
  position:relative; width:52px; height:52px; flex-shrink:0; display:grid; place-items:center;
  border-radius:17px; color:#07101e; font-family:'Bungee',system-ui,sans-serif; font-size:24px;
  background:var(--grad); box-shadow:0 10px 30px rgba(124,140,255,.38),inset 0 1px 0 rgba(255,255,255,.7);
  transform:rotate(-5deg); isolation:isolate;
}
.logo-mark::before{content:""; position:absolute; inset:4px; z-index:-1; border:1px solid rgba(255,255,255,.38); border-radius:13px}
.logo-mark::after{content:""; position:absolute; width:8px; height:8px; right:-3px; top:-3px; border-radius:50%; background:var(--c3); box-shadow:0 0 16px var(--c3)}
.hero-logo-img{
  width:clamp(190px,28vw,260px); aspect-ratio:1; display:block; object-fit:cover;
  border-radius:38px; border:3px solid rgba(255,255,255,.28);
  box-shadow:0 28px 80px rgba(35,190,255,.28),0 15px 45px rgba(168,85,247,.38),inset 0 1px 0 rgba(255,255,255,.8);
  animation:logoFloat 3.4s ease-in-out infinite;
}
.hero-title{
  margin:0; font-family:'Bungee',system-ui,sans-serif; font-size:clamp(42px,8vw,78px); line-height:.98;
  letter-spacing:-2px; text-transform:uppercase; background:linear-gradient(110deg,#fff 8%,#70d9ff 38%,#a98bff 66%,#ef9cff 92%);
  -webkit-background-clip:text; background-clip:text; color:transparent; filter:drop-shadow(0 10px 30px rgba(124,140,255,.28));
}
.hero-title span{display:block; font:700 .34em 'Nunito',sans-serif; letter-spacing:10px; margin-top:13px; color:var(--muted); -webkit-text-fill-color:var(--muted)}
.start-description{max-width:610px; margin:24px auto 30px; color:#afbcda; font-size:clamp(16px,2vw,19px); line-height:1.65}
.start-btn{
  position:relative; border:0; border-radius:18px; padding:16px 27px; cursor:pointer; overflow:hidden;
  font:800 16px 'Nunito',sans-serif; letter-spacing:1.4px; color:#07101e; background:var(--grad);
  box-shadow:0 16px 38px rgba(124,140,255,.36); transition:transform .2s,box-shadow .2s,filter .2s;
}
.start-btn span{display:inline-block; margin-left:10px; font-size:20px; transition:transform .2s}
.start-btn:hover{transform:translateY(-3px) scale(1.02); box-shadow:0 22px 48px rgba(124,140,255,.48); filter:brightness(1.08)}
.start-btn:hover span{transform:translateX(5px)}
.start-btn:focus-visible{outline:3px solid #fff; outline-offset:5px}
@keyframes startUp{from{opacity:0; transform:translateY(24px) scale(.97)}to{opacity:1; transform:none}}
@keyframes logoFloat{0%,100%{transform:rotate(-5deg) translateY(0)}50%{transform:rotate(2deg) translateY(-10px)}}
@media(max-width:560px){
  .start-screen{padding:20px}.hero-logo-img{width:180px;border-radius:28px}
  .hero-title{letter-spacing:-1px}.hero-title span{letter-spacing:7px}.start-description{margin:20px auto 26px}
}

/* ---------- SIDEBAR ---------- */
.sidebar{
  width:300px; flex-shrink:0; padding:18px 16px; display:flex; flex-direction:column; gap:14px;
  background:linear-gradient(180deg, rgba(13,19,40,0.92), rgba(10,15,31,0.92));
  border-right:1px solid var(--border); backdrop-filter:blur(10px); overflow-y:auto;
}
.brand{display:flex; align-items:center; gap:12px}
.brand-logo-img{
  width:62px; height:62px; flex-shrink:0; display:block; object-fit:cover;
  border-radius:18px; border:2px solid rgba(255,255,255,.24);
  box-shadow:0 10px 28px rgba(56,189,248,.22),0 8px 22px rgba(168,85,247,.28);
  transform:rotate(-3deg); transition:transform .2s,box-shadow .2s;
}
.brand-logo-img:hover{transform:rotate(0) scale(1.05); box-shadow:0 12px 34px rgba(56,189,248,.32),0 10px 28px rgba(168,85,247,.38)}
.brand h1{
  margin:0; font-family:var(--font-display); font-size:var(--logo-size); font-weight:800;
  letter-spacing:var(--logo-ls); text-transform:var(--logo-tt); line-height:1.12;
  background:var(--grad); -webkit-background-clip:text; background-clip:text; color:transparent;
}
.brand .sub{font-size:12px; color:var(--muted2); margin-top:3px}

.card{background:var(--panel); border:1px solid var(--border); border-radius:16px; padding:14px}
.label{font-size:12px; color:var(--muted2); text-transform:uppercase; letter-spacing:.6px; margin-bottom:8px}

.profile{display:flex; align-items:center; gap:12px}
.avatar{
  width:42px; height:42px; border-radius:50%; display:grid; place-items:center;
  font-weight:800; font-size:18px; color:#0a0f1f; background:var(--grad); flex-shrink:0;
}
.profile .nom{font-weight:800; font-size:16px}
.profile .tr{font-size:12px; color:var(--muted)}
select{
  width:100%; margin-top:12px; padding:11px 12px; border-radius:12px; cursor:pointer;
  background:#0c1330; color:var(--text); border:1px solid var(--border); font-family:inherit; font-size:14px;
}

.menu{display:flex; flex-direction:column; gap:8px}
.menu button{
  display:flex; align-items:center; gap:11px; width:100%; text-align:left; cursor:pointer;
  padding:11px 13px; border-radius:12px; font-family:inherit; font-size:14.5px; font-weight:700;
  color:var(--text); background:var(--panel); border:1px solid var(--border);
  transition:.15s transform,.15s background,.15s border-color;
}
.menu button:hover{background:var(--panel-strong); border-color:rgba(124,140,255,.5); transform:translateX(3px)}
.menu button .ic{font-size:18px; width:22px; text-align:center}

.stats{display:grid; grid-template-columns:1fr 1fr 1fr; gap:8px}
.stat{background:var(--panel); border:1px solid var(--border); border-radius:14px; padding:10px 8px; text-align:center}
.stat .n{font-size:18px; font-weight:800; background:var(--grad); -webkit-background-clip:text; background-clip:text; color:transparent}
.stat .l{font-size:10.5px; color:var(--muted2); margin-top:2px}

.sb-foot{margin-top:auto; font-size:12px; color:var(--muted2); text-align:center; padding-top:6px}
.dot{display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--ok); box-shadow:0 0 0 3px rgba(52,211,153,.18)}

/* ---------- CHAT ---------- */
.chat{flex:1; display:flex; flex-direction:column; min-width:0}
.topbar{
  height:60px; display:flex; align-items:center; gap:12px; padding:0 18px;
  border-bottom:1px solid var(--border); background:rgba(10,15,31,.5); backdrop-filter:blur(8px);
}
.burger{display:none; background:none; border:none; color:var(--text); font-size:22px; cursor:pointer}
.topbar .t{font-weight:800; font-size:16px}
.pill{
  margin-left:auto; display:flex; align-items:center; gap:8px; font-size:13px; color:var(--muted);
  background:var(--panel); border:1px solid var(--border); padding:6px 12px; border-radius:999px;
}

.messages{flex:1; overflow-y:auto; padding:24px clamp(14px,5vw,60px); display:flex; flex-direction:column; gap:16px}

.row{display:flex; gap:12px; max-width:820px; width:100%; margin:0 auto; animation:pop .28s ease}
.row.tu{flex-direction:row-reverse; margin-left:auto; margin-right:0}
.row .av{
  width:38px; height:38px; border-radius:50%; flex-shrink:0; display:grid; place-items:center;
  font-size:19px; font-weight:800;
}
.row.ia .av{background:var(--grad); color:#0a0f1f}
.row.tu .av{background:#23314f; color:#fff; border:1px solid var(--border)}
.bubble{
  padding:13px 16px; border-radius:18px; line-height:1.55; font-size:15px; white-space:pre-wrap;
  word-wrap:break-word; overflow-wrap:anywhere; max-width:78%;
}
.row.ia .bubble{background:var(--ia); border:1px solid var(--border); border-top-left-radius:6px}
.row.tu .bubble{background:var(--grad); color:#08122b; font-weight:700; border-top-right-radius:6px}
.row.err .av{background:#7f1d1d; color:#fff}
.row.err .bubble{background:#3a1620; border:1px solid #7f1d1d}
.bubble a{color:var(--c3); font-weight:700}

@keyframes pop{
  from{opacity:0; transform:translateY(8px)}
  to{opacity:1; transform:none}
}

/* welcome / chips */
.welcome{max-width:760px; margin:auto; text-align:center; padding:20px}
.welcome .big{font-size:54px; filter:drop-shadow(0 10px 24px rgba(124,140,255,.5))}
.welcome h2{font-family:var(--font-display); font-size:26px; margin:14px 0 8px; font-weight:800; line-height:1.2}
.welcome p{color:var(--muted); margin:0 0 22px}
.chips{display:flex; flex-wrap:wrap; gap:10px; justify-content:center}
.chip{
  cursor:pointer; padding:10px 15px; border-radius:999px; font-size:14px; font-weight:700; color:var(--text);
  background:var(--panel); border:1px solid var(--border); transition:.15s;
}
.chip:hover{border-color:rgba(124,140,255,.7); background:var(--panel-strong); transform:translateY(-2px)}

/* typing */
.typing{display:flex; gap:5px; padding:14px 16px}
.typing span{width:8px; height:8px; border-radius:50%; background:var(--c1); animation:bd 1s infinite}
.typing span:nth-child(2){animation-delay:.15s; background:var(--c2)}
.typing span:nth-child(3){animation-delay:.3s; background:var(--c3)}
@keyframes bd{
  0%,60%,100%{transform:translateY(0); opacity:.5}
  30%{transform:translateY(-6px); opacity:1}
}

/* input */
.inputbar{padding:14px clamp(14px,5vw,60px); border-top:1px solid var(--border); background:rgba(10,15,31,.55); backdrop-filter:blur(8px)}
.inwrap{max-width:820px; margin:0 auto; display:flex; gap:10px; align-items:flex-end}
#entrada{
  flex:1; resize:none; max-height:140px; padding:14px 16px; border-radius:16px; font-family:inherit; font-size:15px;
  color:var(--text); background:#0c1330; border:1px solid var(--border); outline:none; transition:.15s;
}
#entrada:focus{border-color:var(--c2); box-shadow:0 0 0 4px rgba(168,85,247,.18)}
#enviarBtn{
  width:52px; height:52px; flex-shrink:0; border:none; border-radius:16px; cursor:pointer; font-size:22px; color:#08122b;
  background:var(--grad); box-shadow:0 8px 20px rgba(124,140,255,.4); transition:.15s;
}
#enviarBtn:hover{filter:brightness(1.08); transform:translateY(-1px)}
#enviarBtn:disabled{opacity:.55; cursor:default; transform:none}

/* ---------- EXTRES V9 ---------- */
.particles{position:absolute; inset:0; overflow:hidden; pointer-events:none}
.particles span{position:absolute; width:8px; height:8px; border-radius:50%; background:var(--c1); opacity:.35; box-shadow:0 0 16px currentColor; animation:particleRise 9s linear infinite}
.particles span:nth-child(2n){background:var(--c2); animation-duration:12s}.particles span:nth-child(3n){background:var(--c3); animation-duration:15s}
.particles span:nth-child(1){left:8%;top:82%}.particles span:nth-child(2){left:18%;top:35%;animation-delay:-4s}.particles span:nth-child(3){left:31%;top:72%;animation-delay:-7s}.particles span:nth-child(4){left:43%;top:18%;animation-delay:-2s}.particles span:nth-child(5){left:58%;top:78%;animation-delay:-5s}.particles span:nth-child(6){left:69%;top:28%;animation-delay:-8s}.particles span:nth-child(7){left:82%;top:66%;animation-delay:-3s}.particles span:nth-child(8){left:92%;top:22%;animation-delay:-6s}
@keyframes particleRise{0%{transform:translateY(40px) scale(.6);opacity:0}25%{opacity:.45}75%{opacity:.25}100%{transform:translateY(-120px) scale(1.35);opacity:0}}
.capabilities{display:grid; grid-template-columns:repeat(3,1fr); gap:10px; max-width:650px; margin:0 auto 28px}
.capability{padding:11px 12px; border-radius:14px; color:#cbd5ec; font-size:13px; font-weight:700; background:rgba(255,255,255,.055); border:1px solid rgba(255,255,255,.1); backdrop-filter:blur(8px)}
.capability span{font-size:18px; margin-right:6px}

.chat-tools{padding:12px}
.new-chat-btn{width:100%; border:0; border-radius:12px; padding:10px 12px; cursor:pointer; color:#07101e; background:var(--grad); font:800 14px 'Nunito',sans-serif; transition:.15s}
.new-chat-btn:hover{filter:brightness(1.08); transform:translateY(-1px)}
.history-list{display:flex; flex-direction:column; gap:6px; max-height:138px; overflow-y:auto; margin-top:9px}
.history-item{display:flex; align-items:center; gap:7px; min-width:0; padding:8px 9px; border-radius:10px; cursor:pointer; color:var(--muted); background:rgba(255,255,255,.025); border:1px solid transparent; font-size:12px; transition:.15s}
.history-item:hover,.history-item.active{color:var(--text); background:var(--panel-strong); border-color:var(--border)}
.history-item .history-title{overflow:hidden; text-overflow:ellipsis; white-space:nowrap; flex:1}
.history-item .history-delete{border:0; padding:0 2px; cursor:pointer; color:var(--muted2); background:transparent; font-size:13px}
.history-empty{padding:7px; color:var(--muted2); text-align:center; font-size:11px}
.appearance-card select{margin-top:0}

.message-content{display:flex; flex-direction:column; min-width:0; max-width:78%}
.message-content .bubble{max-width:100%}
.row.tu .message-content{align-items:flex-end}
.message-meta{display:flex; align-items:center; gap:5px; min-height:24px; padding:4px 5px 0; color:var(--muted2); font-size:10px}
.row.tu .message-meta{justify-content:flex-end}
.message-action{border:0; padding:2px 4px; border-radius:6px; cursor:pointer; color:var(--muted2); background:transparent; font-size:12px; transition:.15s}
.message-action:hover,.message-action.active{color:var(--text); background:var(--panel-strong)}
.message-action.copied{color:var(--ok)}

#micBtn{width:52px; height:52px; flex-shrink:0; border:1px solid var(--border); border-radius:16px; cursor:pointer; color:var(--text); background:var(--panel); font-size:20px; transition:.15s}
#micBtn:hover{background:var(--panel-strong); border-color:var(--c1)}
#micBtn.listening{color:#fff; background:#ef4444; border-color:#ff7a7a; animation:micPulse 1s infinite}
@keyframes micPulse{50%{box-shadow:0 0 0 7px rgba(239,68,68,.18)}}

body.light-mode{
  --bg:#eef3ff; --panel:rgba(255,255,255,.72); --panel-strong:rgba(255,255,255,.94); --border:rgba(35,52,90,.14);
  --text:#15203a; --muted:#536486; --muted2:#7583a0; --ia:#fff; --bgglow:radial-gradient(800px 500px at 0 0,rgba(56,189,248,.16),transparent 60%),radial-gradient(800px 500px at 100% 100%,rgba(168,85,247,.14),transparent 60%),linear-gradient(180deg,#f7f9ff,#eaf0fb);
}
body.light-mode .sidebar{background:linear-gradient(180deg,rgba(249,251,255,.94),rgba(235,241,252,.94))}
body.light-mode .topbar,body.light-mode .inputbar{background:rgba(245,248,255,.75)}
body.light-mode select,body.light-mode #entrada{background:#fff;color:var(--text)}
body.light-mode .row.tu .av{background:#dce5f7;color:#253454}
body.light-mode .row.ia .bubble{box-shadow:0 4px 16px rgba(31,47,81,.06)}

@media(max-width:820px){
  .sidebar{width:min(88vw,330px)}
  .messages{padding:18px 12px}.bubble{font-size:14.5px}.message-content{max-width:88%}
  .inputbar{padding:10px}.inwrap{gap:7px}#micBtn,#enviarBtn{width:46px;height:46px;border-radius:14px}
  #entrada{padding:12px 13px}.topbar{padding:0 12px}
}
@media(max-width:560px){
  .capabilities{grid-template-columns:1fr; gap:6px; margin-bottom:18px}.capability{padding:8px 10px}
  .start-card{max-height:94vh;overflow-y:auto;padding:10px 4px}.hero-logo{gap:14px}.start-description{font-size:15px;line-height:1.45}
  .row{gap:8px}.row .av{width:32px;height:32px;font-size:16px}.message-content{max-width:90%}
  .pill{padding:5px 8px}.topbar .t{font-size:14px}
}

::-webkit-scrollbar{width:10px}
::-webkit-scrollbar-thumb{background:rgba(124,140,255,.35); border-radius:10px}
::-webkit-scrollbar-track{background:transparent}

.backdrop{display:none}
@media(max-width:820px){
  .sidebar{position:fixed; z-index:30; height:100vh; left:0; top:0; transform:translateX(-105%); transition:.25s; box-shadow:0 0 40px rgba(0,0,0,.5)}
  .sidebar.open{transform:none}
  .burger{display:block}
  .backdrop.show{display:block; position:fixed; inset:0; background:rgba(0,0,0,.5); z-index:20}
}
</style>
</head>
<body>
<section class="start-screen" id="startScreen" aria-label="Benvinguda a MARTINAKUS IA">
  <div class="particles" aria-hidden="true"><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span></div>
  <div class="start-card">
    <div class="hero-logo">
      <img class="hero-logo-img" src="/static/logo-web.png" alt="Logo de MARTINAKUS WORLD">
      <h1 class="hero-title">MARTINAKUS <span>Intel·ligència artificial</span></h1>
    </div>
    <p class="start-description">La teva IA personal per descobrir, aprendre i conversar sobre tecnologia, història, geografia, Minecraft i molt més.</p>
    <div class="capabilities">
      <div class="capability"><span>🧠</span>Aprèn i explica</div>
      <div class="capability"><span>🌍</span>Explora el món</div>
      <div class="capability"><span>🎮</span>Juga i descobreix</div>
    </div>
    <button class="start-btn" id="startBtn" onclick="comencar()">COMENCEM <span aria-hidden="true">→</span></button>
  </div>
</section>

<div class="app" id="appPrincipal" inert>
  <aside class="sidebar" id="sidebar">
    <div class="brand">
      <img class="brand-logo-img" src="/static/logo-web.png" alt="Logo de MARTINAKUS WORLD">
      <div>
        <h1>MARTINAKUS IA</h1>
        <div class="sub">Web V8 · feta pel Martí 🔥</div>
      </div>
    </div>

    <div class="card">
      <div class="label">Perfil actiu</div>
      <div class="profile">
        <div class="avatar" id="avatarPerfil">M</div>
        <div>
          <div class="nom" id="nomPerfil">...</div>
          <div class="tr" id="tractePerfil">tracte: ...</div>
        </div>
      </div>
      <select id="perfilSelect" onchange="canviarPerfil()"></select>
    </div>

    <div class="card chat-tools">
      <button class="new-chat-btn" onclick="nouChat()">＋ Nou xat</button>
      <div class="history-list" id="historyList"></div>
    </div>

    <div class="menu">
      <button onclick="veurePerfil()"><span class="ic">👤</span> Veure perfil</button>
      <button onclick="veureStats()"><span class="ic">📊</span> Estadístiques</button>
      <button onclick="backup()"><span class="ic">💾</span> Fer una còpia</button>
      <button onclick="netejarChat()"><span class="ic">🧹</span> Netejar el xat</button>
    </div>

    <div class="stats">
      <div class="stat"><div class="n" id="statCon">–</div><div class="l">coneixement</div></div>
      <div class="stat"><div class="n" id="statBib">–</div><div class="l">biblioteca</div></div>
      <div class="stat"><div class="n" id="statNot">–</div><div class="l">notes</div></div>
    </div>

    <div class="card appearance-card">
      <div class="label">Aparença</div>
      <select id="temaVisual" onchange="canviarTemaVisual()">
        <option value="auto">Automàtic</option>
        <option value="dark">Fosc</option>
        <option value="light">Clar</option>
      </select>
    </div>

    <div class="sb-foot"><span class="dot"></span> <span id="estatCervell">connectant...</span></div>
  </aside>
  <div class="backdrop" id="backdrop" onclick="tancarMenu()"></div>

  <main class="chat">
    <div class="topbar">
      <button class="burger" onclick="obrirMenu()">☰</button>
      <span class="t">MARTINAKUS IA</span>
      <span class="pill"><span class="dot"></span> <span id="perfilActual">Martí</span></span>
    </div>

    <div class="messages" id="messages"></div>

    <div class="inputbar">
      <div class="inwrap">
        <textarea id="entrada" rows="1" placeholder="Escriu aquí... (prova: què és ELIZA?)" onkeydown="enterEnviar(event)" oninput="autosize(this)"></textarea>
        <button id="micBtn" onclick="iniciarVeu()" title="Escriure amb la veu">🎙️</button>
        <button id="enviarBtn" onclick="enviar()" title="Enviar">➤</button>
      </div>
    </div>
  </main>
</div>

<script>
function comencar(){
  const portada=document.getElementById("startScreen");
  const app=document.getElementById("appPrincipal");
  portada.classList.add("sortint");
  app.removeAttribute("inert");
  setTimeout(()=>{ portada.style.display="none"; document.getElementById("entrada").focus(); },560);
}

const CHIPS_PERFIL = {
claudia: [
  "Explica'm un acudit", "Dona'm idees de manualitats", "Com faig una polsera?",
  "Ensenya'm un origami fàcil", "Què puc fer amb cartó?", "Fes-me un repte creatiu",
  "Com faig un punt de llibre?", "Manualitats amb rotlles de paper", "Idees per decorar l'habitació"
],
convidat: [
  "Què pots fer?", "Què és la intel·ligència artificial?", "Com funciona Internet?",
  "Què és Minecraft?", "Els cinc oceans de la Terra", "La geografia d'Espanya",
  "Ciència i tecnologia", "La història de la intel·ligència artificial", "Explica'm un acudit"
],
default: [
  "Què és ELIZA?", "Explica les xarxes neuronals", "Com funciona Internet?",
  "Quins oceans hi ha?", "El Dia D", "Què és una bici de muntanya?",
  "Països del món i capitals", "Digues una curiositat", "Explica un acudit"
]};

const msgs = () => document.getElementById("messages");
const CHAT_STORAGE="martinakus_chats_v1";
const THEME_STORAGE="martinakus_theme_v1";
const AVATARS={marti:"🛹",claudia:"💖",convidat:"🙂",default:"🙂"};
let chats=[];
let chatActualId=null;
let reconeixementVeu=null;

function horaActual(){ return new Date().toLocaleTimeString("ca",{hour:"2-digit",minute:"2-digit"}); }
function idNou(){ return Date.now().toString(36)+Math.random().toString(36).slice(2,7); }
function chatActual(){ return chats.find(c=>c.id===chatActualId); }
function desarXats(){
  try{ localStorage.setItem(CHAT_STORAGE,JSON.stringify(chats.slice().sort((a,b)=>b.creat-a.creat).slice(0,30))); }catch(e){}
}
function crearChat(){ return {id:idNou(),titol:"Conversa nova",creat:Date.now(),missatges:[]}; }
function inicialitzarXats(){
  try{ chats=JSON.parse(localStorage.getItem(CHAT_STORAGE)||"[]"); }catch(e){ chats=[]; }
  if(!Array.isArray(chats)||!chats.length){ chats=[crearChat()]; }
  chats.sort((a,b)=>b.creat-a.creat);
  chatActualId=chats[0].id;
  renderChat(chatActualId);
}
function guardarMissatge(qui,text,tipus,hora){
  const c=chatActual(); if(!c) return;
  c.missatges.push({qui,text,tipus:tipus||"",hora:hora||horaActual()});
  if(qui==="Tu" && (c.titol==="Conversa nova"||c.missatges.filter(m=>m.qui==="Tu").length===1)){
    c.titol=text.length>31?text.slice(0,31)+"…":text;
  }
  c.creat=Date.now(); desarXats(); renderHistorial();
}
function renderHistorial(){
  const cont=document.getElementById("historyList"); if(!cont) return;
  cont.innerHTML="";
  if(!chats.length){ cont.innerHTML='<div class="history-empty">Encara no hi ha converses</div>'; return; }
  chats.slice().sort((a,b)=>b.creat-a.creat).forEach(c=>{
    const item=document.createElement("div"); item.className="history-item"+(c.id===chatActualId?" active":"");
    const titol=document.createElement("span"); titol.className="history-title"; titol.textContent="💬 "+c.titol;
    const del=document.createElement("button"); del.className="history-delete"; del.title="Eliminar"; del.textContent="✕";
    del.onclick=e=>eliminarChat(c.id,e); item.onclick=()=>obrirChat(c.id); item.append(titol,del); cont.appendChild(item);
  });
}
function renderChat(id){
  chatActualId=id; const c=chatActual(); msgs().innerHTML="";
  if(!c||!c.missatges.length) pantallaInici();
  else c.missatges.forEach(m=>afegirMissatge(m.qui,m.text,m.tipus,false,m.hora));
  renderHistorial(); msgs().scrollTop=msgs().scrollHeight;
}
function obrirChat(id){ renderChat(id); tancarMenu(); }
function nouChat(){
  const actual=chatActual();
  if(actual&&actual.missatges.length===0){ renderChat(actual.id); tancarMenu(); return; }
  const c=crearChat(); chats.unshift(c); chatActualId=c.id; desarXats(); renderChat(c.id); tancarMenu();
}
function eliminarChat(id,e){
  if(e) e.stopPropagation(); chats=chats.filter(c=>c.id!==id);
  if(!chats.length) chats=[crearChat()];
  if(chatActualId===id) chatActualId=chats[0].id;
  desarXats(); renderChat(chatActualId);
}

function copiarMissatge(btn){
  const text=btn.closest(".message-content").querySelector(".bubble").innerText;
  navigator.clipboard.writeText(text).then(()=>{btn.textContent="✓";btn.classList.add("copied");setTimeout(()=>{btn.textContent="⧉";btn.classList.remove("copied")},1200);});
}
function valorarMissatge(btn){
  const grup=btn.parentElement; grup.querySelectorAll(".vote").forEach(b=>{if(b!==btn)b.classList.remove("active")});
  btn.classList.toggle("active");
}

function avatarPerPerfil(clau,nom){ return AVATARS[clau]||((nom||"M")[0]||"M").toUpperCase(); }

function aplicarTemaVisual(valor){
  const clar=valor==="light"||(valor==="auto"&&window.matchMedia&&window.matchMedia("(prefers-color-scheme: light)").matches);
  document.body.classList.toggle("light-mode",clar);
}
function carregarTemaVisual(){
  const valor=localStorage.getItem(THEME_STORAGE)||"auto";
  document.getElementById("temaVisual").value=valor; aplicarTemaVisual(valor);
}
function canviarTemaVisual(){
  const valor=document.getElementById("temaVisual").value; localStorage.setItem(THEME_STORAGE,valor); aplicarTemaVisual(valor);
}

function iniciarVeu(){
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){ alert("Aquest navegador no permet l'entrada per veu."); return; }
  if(reconeixementVeu){ try{reconeixementVeu.stop()}catch(e){} return; }
  const boto=document.getElementById("micBtn");
  reconeixementVeu=new SR(); reconeixementVeu.lang="ca-ES"; reconeixementVeu.interimResults=false;
  reconeixementVeu.onstart=()=>boto.classList.add("listening");
  reconeixementVeu.onresult=e=>{const input=document.getElementById("entrada");input.value=e.results[0][0].transcript;autosize(input);input.focus();};
  reconeixementVeu.onend=()=>{boto.classList.remove("listening");reconeixementVeu=null;};
  reconeixementVeu.onerror=()=>{boto.classList.remove("listening");reconeixementVeu=null;};
  reconeixementVeu.start();
}

function autosize(el){ el.style.height="auto"; el.style.height=Math.min(el.scrollHeight,140)+"px"; }
function obrirMenu(){ document.getElementById("sidebar").classList.add("open"); document.getElementById("backdrop").classList.add("show"); }
function tancarMenu(){ document.getElementById("sidebar").classList.remove("open"); document.getElementById("backdrop").classList.remove("show"); }

function escapaHtml(t){ const d=document.createElement("div"); d.textContent=t; return d.innerHTML; }
function enllacar(t){ return escapaHtml(t).replace(/(https?:\/\/[^\s]+)/g, '<a href="$1" target="_blank" rel="noopener">$1</a>'); }

function inicialPerfil(){ return document.getElementById("avatarPerfil").textContent||"🙂"; }

function pantallaInici(){
  const th = document.body.dataset.theme;
  const emoji = th==="marti" ? "🛹" : th==="claudia" ? "💖" : th==="convidat" ? "🙂" : "🤖";
  const titol = th==="marti" ? "Hola, crack! Som-hi 🛹"
              : th==="claudia" ? "Hola, guapa! 💖"
              : th==="convidat" ? "Hola! Què vols descobrir? 🙂"
              : "Hola! Soc la MARTINAKUS IA";
  const descripcio = th==="claudia"
    ? "Podem fer manualitats, inventar projectes creatius, explicar acudits i descobrir coses noves juntes!"
    : th==="convidat"
    ? "Pregunta'm el que vulguis: podem parlar de ciència, història, geografia, tecnologia, jocs i molt més!"
    : "Pregunta'm el que vulguis. Sé de Minecraft, IA, geografia, història, tecnologia, bicis i molt més!";
  const chips = CHIPS_PERFIL[th] || CHIPS_PERFIL.default;
  msgs().innerHTML = `<div class="welcome">
      <div class="big">${emoji}</div>
      <h2>${titol}</h2>
      <p>${descripcio}</p>
      <div class="chips" id="chips"></div>
    </div>`;
  const cont = document.getElementById("chips");
  chips.forEach(c => { const b=document.createElement("div"); b.className="chip"; b.textContent=c; b.onclick=()=>enviarText(c); cont.appendChild(b); });
}

function afegirMissatge(qui, text, tipus, guardar=true, hora=null){
  const w = msgs().querySelector(".welcome"); if(w) msgs().innerHTML="";
  const ia = qui!=="Tu";
  const row = document.createElement("div");
  row.className = "row " + (qui==="Tu" ? "tu" : (tipus==="error" ? "err" : "ia"));
  const av = ia ? "🤖" : inicialPerfil();
  const cos = ia ? enllacar(text) : escapaHtml(text);
  const h=hora||horaActual();
  const accions=ia&&tipus!=="error"?`<button class="message-action" onclick="copiarMissatge(this)" title="Copiar">⧉</button><button class="message-action vote" onclick="valorarMissatge(this)" title="M'agrada">👍</button><button class="message-action vote" onclick="valorarMissatge(this)" title="No m'agrada">👎</button>`:"";
  row.innerHTML = `<div class="av">${av}</div><div class="message-content"><div class="bubble">${cos}</div><div class="message-meta"><span>${h}</span>${accions}</div></div>`;
  msgs().appendChild(row);
  msgs().scrollTop = msgs().scrollHeight;
  if(guardar) guardarMissatge(qui,text,tipus,h);
}

let typingEl=null;
function mostrarTyping(){
  typingEl=document.createElement("div"); typingEl.className="row ia";
  typingEl.innerHTML='<div class="av">🤖</div><div class="bubble typing"><span></span><span></span><span></span></div>';
  msgs().appendChild(typingEl); msgs().scrollTop=msgs().scrollHeight;
}
function treureTyping(){ if(typingEl){ typingEl.remove(); typingEl=null; } }

async function carregarPerfils(){
  try{
    const data = await (await fetch("/api/perfils")).json();
    document.body.dataset.theme = data.perfil_actiu;
    if(document.querySelector(".welcome")) pantallaInici();
    const sel = document.getElementById("perfilSelect"); sel.innerHTML="";
    for(const clau in data.perfils){
      const o=document.createElement("option"); o.value=clau;
      o.textContent=data.perfils[clau].nom||clau;
      if(clau===data.perfil_actiu) o.selected=true;
      sel.appendChild(o);
    }
    document.getElementById("nomPerfil").textContent=data.nom_actiu;
    document.getElementById("tractePerfil").textContent="tracte: "+data.tracte;
    document.getElementById("avatarPerfil").textContent=avatarPerPerfil(data.perfil_actiu,data.nom_actiu);
    document.getElementById("perfilActual").textContent=data.nom_actiu;
    document.getElementById("entrada").placeholder=data.perfil_actiu==="claudia"
      ? "Escriu aquí... (prova: dona'm idees de manualitats)"
      : data.perfil_actiu==="convidat"
      ? "Escriu aquí... (prova: què és la intel·ligència artificial?)"
      : "Escriu aquí... (prova: què és ELIZA?)";
    if(!document.querySelector(".welcome")) renderChat(chatActualId);
    document.getElementById("statCon").textContent=Number(data.total_coneixement).toLocaleString("ca");
    document.getElementById("statBib").textContent=Number(data.total_biblioteca).toLocaleString("ca");
    document.getElementById("statNot").textContent=Number(data.total_notes).toLocaleString("ca");
    document.getElementById("estatCervell").textContent="Cervell V7: "+data.estat_cervell;
  }catch(e){ document.getElementById("estatCervell").textContent="error de connexió"; }
}

function enviarText(t){ document.getElementById("entrada").value=t; enviar(); }

async function enviar(){
  const input=document.getElementById("entrada"); const boto=document.getElementById("enviarBtn");
  const text=input.value.trim(); if(text==="") return;
  afegirMissatge("Tu", text); input.value=""; autosize(input);
  boto.disabled=true; mostrarTyping();
  try{
    const res=await fetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({missatge:text})});
    const data=await res.json(); treureTyping();
    if(!res.ok) throw new Error(data.error||("Error HTTP "+res.status));
    afegirMissatge("IA", data.resposta||"No he rebut resposta.");
    carregarPerfils();
  }catch(e){ treureTyping(); afegirMissatge("IA","Error parlant amb el servidor: "+e.message,"error"); }
  boto.disabled=false; input.focus();
}

function enterEnviar(e){ if(e.key==="Enter" && !e.shiftKey){ e.preventDefault(); enviar(); } }

async function canviarPerfil(){
  const clau=document.getElementById("perfilSelect").value;
  try{
    const data=await (await fetch("/api/canviar_perfil",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({perfil:clau})})).json();
    afegirMissatge("IA", data.resposta); carregarPerfils();
  }catch(e){ afegirMissatge("IA","Error canviant perfil: "+e.message,"error"); }
}
async function veurePerfil(){ try{ const d=await (await fetch("/api/perfil_actual")).json(); afegirMissatge("IA", d.resposta);}catch(e){afegirMissatge("IA","Error: "+e.message,"error");} tancarMenu(); }
async function veureStats(){ try{ const d=await (await fetch("/api/stats")).json(); afegirMissatge("IA", d.resposta);}catch(e){afegirMissatge("IA","Error: "+e.message,"error");} tancarMenu(); }
async function backup(){ try{ const d=await (await fetch("/api/backup",{method:"POST"})).json(); afegirMissatge("IA", d.resposta);}catch(e){afegirMissatge("IA","Error: "+e.message,"error");} tancarMenu(); }
function netejarChat(){
  const c=chatActual(); if(c){c.missatges=[];c.titol="Conversa nova";c.creat=Date.now();desarXats();}
  pantallaInici(); renderHistorial(); tancarMenu();
}

inicialitzarXats();
carregarTemaVisual();
carregarPerfils();
</script>
</body>
</html>
"""


# =========================
# FUNCIONS BÀSIQUES
# =========================

def ara():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def treure_accents(text):
    text = unicodedata.normalize("NFD", str(text))
    text = text.encode("ascii", "ignore")
    text = text.decode("utf-8")
    return text


def normalitzar_text(text):
    if cervell and hasattr(cervell, "normalitzar_text"):
        try:
            return cervell.normalitzar_text(text)
        except Exception:
            pass

    text = str(text).lower().strip()
    text = treure_accents(text)

    caracters = ".,;:!?¿¡()[]{}\"'`´’“”"
    for caracter in caracters:
        text = text.replace(caracter, "")

    text = " ".join(text.split())
    return text


def respondre_gpu_actuals(text):
    if cervell and hasattr(cervell, "respondre_gpu_actuals"):
        try:
            resposta = cervell.respondre_gpu_actuals(text)
            if resposta:
                return resposta
        except Exception:
            pass

    if _respondre_consulta_gpu is not None:
        try:
            return _respondre_consulta_gpu(text)
        except Exception:
            pass
    return None


def carregar_json(ruta, defecte):
    if ruta.exists():
        try:
            with open(ruta, "r", encoding="utf-8") as fitxer:
                return json.load(fitxer)
        except Exception:
            return defecte

    guardar_json(ruta, defecte)
    return defecte


def guardar_json(ruta, dades):
    with open(ruta, "w", encoding="utf-8") as fitxer:
        json.dump(dades, fitxer, ensure_ascii=False, indent=4)


def guardar_historial(qui, missatge):
    try:
        with open(FITXER_HISTORIAL, "a", encoding="utf-8") as fitxer:
            fitxer.write(f"[{ara()}] {qui}: {missatge}\n")
    except Exception:
        pass


def clau_bonica(clau):
    noms = {
        "nom": "Nom",
        "genere": "Gènere",
        "tracte": "Tracte",
        "edat": "Edat",
        "color_preferit": "Color preferit",
        "web": "Web",
        "youtube": "YouTube",
        "li_agrada": "Li agrada"
    }

    if clau in noms:
        return noms[clau]

    return str(clau).replace("_", " ").capitalize()


def valor_bonic(valor):
    if isinstance(valor, list):
        return ", ".join(str(x) for x in valor)
    return str(valor)


# =========================
# DADES
# =========================

def perfils_inicials():
    return {
        "marti": {
            "nom": "Martí",
            "genere": "noi",
            "tracte": "bro",
            "color_preferit": "groc",
            "web": "https://martinakus.wordpress.com/",
            "youtube": "www.youtube.com/@MARTINAKUSWORLD",
            "li_agrada": [
                "tecnologia",
                "videojocs",
                "Minecraft",
                "LEGO",
                "màgia amb cartes",
                "kendama",
                "programar"
            ]
        },
        "claudia": {
            "nom": "Clàudia",
            "genere": "noia",
            "tracte": "tia",
            "edat": 10,
            "color_preferit": "rosa",
            "li_agrada": [
                "manualitats",
                "dibuixar i pintar",
                "fer origami",
                "crear coses amb paper i cartó",
                "fer polseres",
                "reciclar materials per fer art",
                "decorar la seva habitació",
                "inventar projectes creatius"
            ],
            "web": "https://elracodart.wordpress.com/"
        }
    }


def coneixement_inicial():
    return {
        "hola": {
            "resposta": "Hola, bro! 😎 Com va?",
            "vegades_utilitzat": 0,
            "creat": ara()
        },
        "qui ets": {
            "resposta": "Soc MARTINAKUS IA WEB V8, una IA creada pel Martí 🤖🔥",
            "vegades_utilitzat": 0,
            "creat": ara()
        },
        "que pots fer": {
            "resposta": "Puc parlar, recordar coses, gestionar perfils, fer càlculs i buscar dins la meva memòria.",
            "vegades_utilitzat": 0,
            "creat": ara()
        },
        "raspberry pi 5": {
            "resposta": "La Raspberry Pi 5 és un mini ordinador petit però bastant potent. Serveix per aprendre programació, provar Linux, fer servidors casolans, projectes d'electrònica, robots, domòtica, retro gaming i experiments de tecnologia.",
            "vegades_utilitzat": 0,
            "creat": ara()
        }
    }


def carregar_coneixement():
    if cervell and hasattr(cervell, "carregar_coneixement"):
        try:
            return cervell.carregar_coneixement()
        except Exception:
            pass

    return carregar_json(FITXER_CONEIXEMENT, coneixement_inicial())


def guardar_coneixement(coneixement):
    if cervell and hasattr(cervell, "guardar_coneixement"):
        try:
            cervell.guardar_coneixement(coneixement)
            return
        except Exception:
            pass

    guardar_json(FITXER_CONEIXEMENT, coneixement)


def carregar_biblioteca():
    if cervell and hasattr(cervell, "carregar_biblioteca"):
        try:
            return cervell.carregar_biblioteca()
        except Exception:
            pass

    return carregar_json(FITXER_BIBLIOTECA, {})


def carregar_perfils():
    if cervell and hasattr(cervell, "carregar_perfils"):
        try:
            return cervell.carregar_perfils()
        except Exception:
            pass

    perfils = carregar_json(FITXER_PERFILS, perfils_inicials())
    base = perfils_inicials()

    for clau, dades in base.items():
        if clau not in perfils:
            perfils[clau] = dades
        else:
            for camp, valor in dades.items():
                if camp not in perfils[clau]:
                    perfils[clau][camp] = valor

    guardar_json(FITXER_PERFILS, perfils)
    return perfils


def carregar_config():
    if cervell and hasattr(cervell, "carregar_config"):
        try:
            return cervell.carregar_config()
        except Exception:
            pass

    config = carregar_json(FITXER_CONFIG, {"perfil_actiu": "marti"})

    if "perfil_actiu" not in config:
        config["perfil_actiu"] = "marti"

    guardar_json(FITXER_CONFIG, config)
    return config


def guardar_config(config):
    if cervell and hasattr(cervell, "guardar_config"):
        try:
            cervell.guardar_config(config)
            return
        except Exception:
            pass

    guardar_json(FITXER_CONFIG, config)


def carregar_notes():
    if cervell and hasattr(cervell, "carregar_notes"):
        try:
            return cervell.carregar_notes()
        except Exception:
            pass

    return carregar_json(FITXER_NOTES, [])


def carregar_tot():
    coneixement = carregar_coneixement()
    biblioteca = carregar_biblioteca()
    perfils = carregar_perfils()
    config = carregar_config()
    notes = carregar_notes()

    return coneixement, biblioteca, perfils, config, notes


def obtenir_clau_perfil_actiu(perfils, config):
    if cervell and hasattr(cervell, "obtenir_clau_perfil_actiu"):
        try:
            return cervell.obtenir_clau_perfil_actiu(perfils, config)
        except Exception:
            pass

    clau = config.get("perfil_actiu", "marti")

    if clau not in perfils:
        clau = "marti"

    return clau


def obtenir_nom_perfil_actiu(perfils, config):
    clau = obtenir_clau_perfil_actiu(perfils, config)
    return perfils.get(clau, {}).get("nom", clau)


def obtenir_tracte(perfils, config):
    if cervell and hasattr(cervell, "obtenir_tracte"):
        try:
            return cervell.obtenir_tracte(perfils, config)
        except Exception:
            pass

    clau = obtenir_clau_perfil_actiu(perfils, config)
    return perfils.get(clau, {}).get("tracte", "bro")


def personalitzar_resposta(text, perfils, config):
    if cervell and hasattr(cervell, "personalitzar_resposta"):
        try:
            return cervell.personalitzar_resposta(text, perfils, config)
        except TypeError:
            try:
                return cervell.personalitzar_resposta(text)
            except Exception:
                pass
        except Exception:
            pass

    clau = obtenir_clau_perfil_actiu(perfils, config)

    if clau != "claudia":
        return str(text)

    resposta = str(text)
    resposta = resposta.replace("bro", "tia")
    resposta = resposta.replace("Bro", "Tia")
    resposta = resposta.replace("crack", "noia")
    resposta = resposta.replace("Crack", "Noia")
    return resposta


# =========================
# FORMATADORS
# =========================

def formatar_ajuda():
    resposta = "📌 Ajuda de MARTINAKUS IA WEB V8\n"
    resposta += "━━━━━━━━━━━━━━━━━━━━\n\n"

    resposta += "👤 Perfils:\n"
    resposta += "- /perfil → Mostra el perfil actiu ordenat.\n"
    resposta += "- /perfils → Mostra tots els perfils disponibles.\n"
    resposta += "- /perfil_actual → Diu amb quin perfil estàs ara.\n"
    resposta += "- També pots escriure: entra al perfil de Clàudia\n\n"

    resposta += "🧠 Memòria i coneixement:\n"
    resposta += "- /stats → Mostra quantes coses sap la IA.\n"
    resposta += "- /backup → Fa una còpia de seguretat completa.\n\n"

    resposta += "🎮 GPU actuals:\n"
    resposta += "- /gpu → Rànquing actual de targetes gaming.\n"
    resposta += "- /gpu_ia → GPU i acceleradors per entrenar IA.\n"
    resposta += "- També pots comparar: RTX 5070 Ti vs RX 9070 XT\n\n"

    resposta += "💬 Pots preguntar coses normals:\n"
    resposta += "- que saps de la Raspberry Pi 5?\n"
    resposta += "- que es una Raspberry Pi 5?\n"
    resposta += "- per que serveix una Raspberry Pi 5?\n"
    resposta += "- explica Minecraft\n"
    resposta += "- quins són els països del món?\n"
    resposta += "- quina és la capital d'Argentina?\n"
    resposta += "- que li agrada a la Clàudia?\n\n"

    resposta += "📝 Per ensenyar-li coses:\n"
    resposta += "- recorda que el meu color preferit és groc\n"
    resposta += "- recorda que el meu joc preferit és Minecraft"

    return resposta


def formatar_perfil(clau, dades):
    nom = dades.get("nom", clau)

    resposta = f"👤 Perfil actiu: {nom}\n"
    resposta += "━━━━━━━━━━━━━━━━━━━━\n\n"

    resposta += "📌 Dades principals:\n"

    camps_principals = ["nom", "genere", "tracte", "edat", "color_preferit"]

    for camp in camps_principals:
        if camp in dades:
            resposta += f"- {clau_bonica(camp)}: {valor_bonic(dades[camp])}\n"

    resposta += "\n🔗 Enllaços:\n"

    hi_ha_enllacos = False

    for camp in ["web", "youtube"]:
        if camp in dades:
            hi_ha_enllacos = True
            resposta += f"- {clau_bonica(camp)}: {valor_bonic(dades[camp])}\n"

    if not hi_ha_enllacos:
        resposta += "- No hi ha enllaços guardats.\n"

    if "li_agrada" in dades:
        resposta += "\n⭐ Li agrada:\n"

        if isinstance(dades["li_agrada"], list):
            for item in dades["li_agrada"]:
                resposta += f"- {item}\n"
        else:
            resposta += f"- {dades['li_agrada']}\n"

    altres = []

    for camp, valor in dades.items():
        if camp not in camps_principals and camp not in ["web", "youtube", "li_agrada"]:
            altres.append((camp, valor))

    if altres:
        resposta += "\n🧠 Altres dades:\n"

        for camp, valor in altres:
            resposta += f"- {clau_bonica(camp)}: {valor_bonic(valor)}\n"

    return resposta.strip()


def formatar_perfils(perfils, config):
    clau_activa = obtenir_clau_perfil_actiu(perfils, config)

    resposta = "👥 Perfils disponibles\n"
    resposta += "━━━━━━━━━━━━━━━━━━━━\n\n"

    for index, clau in enumerate(perfils.keys(), start=1):
        nom = perfils[clau].get("nom", clau)
        marca = "✅" if clau == clau_activa else "•"
        resposta += f"{marca} {index}. {nom}\n"

    resposta += "\nPer canviar de perfil pots usar el selector de l'esquerra o escriure:\n"
    resposta += "- entra al perfil de Martí\n"
    resposta += "- entra al perfil de Clàudia"

    return resposta


def formatar_stats(coneixement, biblioteca, perfils, config, notes):
    nom = obtenir_nom_perfil_actiu(perfils, config)
    tracte = obtenir_tracte(perfils, config)

    resposta = "📊 Estadístiques\n"
    resposta += "━━━━━━━━━━━━━━━━━━━━\n\n"
    resposta += f"- Preguntes apreses: {len(coneixement) + len(ACUDITS)}\n"
    resposta += f"- Acudits disponibles: {len(ACUDITS)}\n"
    resposta += f"- Temes biblioteca internet: {len(biblioteca)}\n"
    resposta += f"- Perfils guardats: {len(perfils)}\n"
    resposta += f"- Notes guardades: {len(notes)}\n"
    resposta += f"- Perfil actiu: {nom}\n"
    resposta += f"- Tracte actual: {tracte}\n"
    resposta += f"- Cervell V7 importat: {'sí' if cervell else 'no'}"

    if ERROR_CERVELL:
        resposta += f"\n- Error cervell V7: {ERROR_CERVELL}"

    return resposta


# =========================
# CALCULADORA
# =========================

OPERADORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow
}


def calcular_node(node):
    if isinstance(node, ast.Expression):
        return calcular_node(node.body)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value

    if isinstance(node, ast.BinOp):
        esquerra = calcular_node(node.left)
        dreta = calcular_node(node.right)
        operador = type(node.op)

        if operador not in OPERADORS:
            raise ValueError("Operació no permesa")

        return OPERADORS[operador](esquerra, dreta)

    if isinstance(node, ast.UnaryOp):
        valor = calcular_node(node.operand)

        if isinstance(node.op, ast.UAdd):
            return valor

        if isinstance(node.op, ast.USub):
            return -valor

    raise ValueError("Expressió no vàlida")


def intentar_calcular(text):
    if cervell and hasattr(cervell, "intentar_calcular"):
        try:
            resposta = cervell.intentar_calcular(text)
            if resposta:
                return resposta
        except Exception:
            pass

    text_normal = normalitzar_text(text)
    text_normal = text_normal.replace("quant fa", "")
    text_normal = text_normal.replace("calcula", "")
    text_normal = text_normal.replace("que fa", "")
    text_normal = text_normal.replace("x", "*")
    text_normal = text_normal.strip()

    if not re.fullmatch(r"[0-9+\-*/().%\s]+", text_normal):
        return None

    if not re.search(r"[+\-*/%]", text_normal):
        return None

    try:
        arbre = ast.parse(text_normal, mode="eval")
        resultat = calcular_node(arbre)

        if isinstance(resultat, float) and resultat.is_integer():
            resultat = int(resultat)

        return f"{text_normal} = {resultat}"

    except Exception:
        return None


# =========================
# CERCADOR DE MEMÒRIA
# =========================

PARAULES_BUIDES = {
    "el", "la", "els", "les", "un", "una", "uns", "unes",
    "de", "del", "dels", "a", "amb", "en", "i", "o",
    "que", "es", "per", "perque", "perquè", "serveix",
    "explica", "explicam", "parlem", "sobre", "vull",
    "saps", "saber", "dir", "em", "pots", "quin", "quina",
    "fes", "resum", "aixo", "això"
}


def paraules_importants(text):
    text = normalitzar_text(text)
    resultat = []

    for paraula in text.split():
        if len(paraula) <= 1:
            continue

        if paraula in PARAULES_BUIDES:
            continue

        resultat.append(paraula)

    return resultat


def extreure_tema(text):
    tema = tema_principal(text)
    if tema:
        return tema

    text_normal = normalitzar_text(text)
    paraules = paraules_importants(text_normal)

    if paraules:
        return " ".join(paraules)

    return text_normal


def puntuacio(pregunta, clau, resposta):
    pregunta_normal = normalitzar_text(pregunta)
    tema = extreure_tema(pregunta)
    candidat = normalitzar_text(str(clau) + " " + str(resposta))

    score = 0

    def conte_frase(frase, text):
        if not frase:
            return False
        patro = r"(?<!\w)" + re.escape(frase) + r"(?!\w)"
        return re.search(patro, text) is not None

    if conte_frase(tema, candidat):
        score += 90

    if conte_frase(pregunta_normal, candidat):
        score += 70

    paraules = paraules_importants(tema)

    for paraula in paraules:
        if conte_frase(paraula, candidat):
            score += 16

    if paraules and all(p in candidat for p in paraules):
        score += 40

    ratio = difflib.SequenceMatcher(None, tema, candidat[:250]).ratio()
    score += ratio * 25

    return score


def formatar_resposta_memoria(pregunta, resposta):
    pregunta_normal = normalitzar_text(pregunta)

    if "serveix" in pregunta_normal:
        return "Pel que tinc guardat, serveix o es pot utilitzar així:\n" + resposta

    if pregunta_normal.startswith("parlem"):
        return "Vale, parlem d’això. Tinc guardat això:\n" + resposta

    if pregunta_normal.startswith("explica") or "resum" in pregunta_normal:
        return "T’ho explico amb el que tinc a la memòria:\n" + resposta

    return resposta


def buscar_memoria_fallback(pregunta, coneixement, biblioteca):
    pregunta_normal = normalitzar_text(pregunta)

    for variant in generar_variants_pregunta(pregunta):
        if variant not in coneixement:
            continue

        dades = coneixement[variant]

        if isinstance(dades, dict):
            return dades.get("resposta", "")
        return str(dades)

    millor_score = 0
    millor_resposta = None

    for clau, dades in coneixement.items():
        if isinstance(dades, dict):
            resposta = dades.get("resposta", "")
        else:
            resposta = str(dades)

        score = puntuacio(pregunta, clau, resposta)

        if score > millor_score:
            millor_score = score
            millor_resposta = resposta

    for clau, entrada in biblioteca.items():
        if not isinstance(entrada, dict):
            continue

        titol = entrada.get("titol", "")
        tema = entrada.get("tema", "")
        resum = entrada.get("resum", "")
        font = entrada.get("font", "")
        url = entrada.get("url", "")

        resposta = f"{titol}: {resum}"

        if font or url:
            resposta += f"\n\nFont: {font} - {url}"

        score = puntuacio(pregunta, f"{clau} {titol} {tema}", resposta)

        if score > millor_score:
            millor_score = score
            millor_resposta = resposta

    if millor_score >= 55 and millor_resposta:
        return formatar_resposta_memoria(pregunta, millor_resposta)

    return None


def buscar_resposta_intelligent(pregunta, coneixement, biblioteca):
    if cervell and hasattr(cervell, "buscar_resposta_intelligent"):
        try:
            resposta = cervell.buscar_resposta_intelligent(pregunta, coneixement, biblioteca)
            if resposta:
                return resposta
        except Exception:
            pass

    return buscar_memoria_fallback(pregunta, coneixement, biblioteca)


def buscar_resposta_exacta(pregunta, coneixement):
    if cervell and hasattr(cervell, "buscar_resposta"):
        try:
            resposta, pregunta_trobada, semblanca = cervell.buscar_resposta(pregunta, coneixement)
            return resposta, pregunta_trobada, semblanca
        except Exception:
            pass

    pregunta_normal = normalitzar_text(pregunta)
    variants = generar_variants_pregunta(pregunta)

    for variant in variants:
        if variant not in coneixement:
            continue

        dades = coneixement[variant]

        if isinstance(dades, dict):
            return dades.get("resposta", ""), variant, 1.0

        return str(dades), variant, 1.0

    millor = None
    millor_score = 0

    variants_fuzzy = variants[:6] or [pregunta_normal]

    for clau in coneixement.keys():
        ratio = max(
            difflib.SequenceMatcher(None, variant, clau).ratio()
            for variant in variants_fuzzy
        )

        if ratio > millor_score:
            millor_score = ratio
            millor = clau

    cutoff = 0.88 if len(pregunta_normal) < 8 else 0.75

    if millor and millor_score >= cutoff:
        dades = coneixement[millor]

        if isinstance(dades, dict):
            return dades.get("resposta", ""), millor, millor_score

        return str(dades), millor, millor_score

    return None, None, 0


# =========================
# RESPOSTA PRINCIPAL
# =========================

def resposta_web(missatge):
    coneixement, biblioteca, perfils, config, notes = carregar_tot()

    pregunta = str(missatge).strip()

    if pregunta == "":
        return ""

    guardar_historial("TU", pregunta)

    comanda = normalitzar_text(pregunta)

    if comanda == "/sortir":
        return "A la web no cal fer /sortir. Tanca la pestanya o para el servidor amb Ctrl + C."

    if comanda == "/ajuda":
        resposta = formatar_ajuda()
        guardar_historial("IA", resposta)
        return personalitzar_resposta(resposta, perfils, config)

    if comanda == "/perfil":
        clau = obtenir_clau_perfil_actiu(perfils, config)
        resposta = formatar_perfil(clau, perfils[clau])
        guardar_historial("IA", resposta)
        return personalitzar_resposta(resposta, perfils, config)

    if comanda == "/perfils":
        resposta = formatar_perfils(perfils, config)
        guardar_historial("IA", resposta)
        return personalitzar_resposta(resposta, perfils, config)

    if comanda == "/perfil_actual":
        nom = obtenir_nom_perfil_actiu(perfils, config)
        tracte = obtenir_tracte(perfils, config)
        resposta = f"👤 Ara estàs amb el perfil de {nom}.\n💬 Tracte actual: {tracte}"
        guardar_historial("IA", resposta)
        return personalitzar_resposta(resposta, perfils, config)

    if comanda == "/stats":
        resposta = formatar_stats(coneixement, biblioteca, perfils, config, notes)
        guardar_historial("IA", resposta)
        return personalitzar_resposta(resposta, perfils, config)

    if comanda == "/backup":
        fer_backup_complet()
        resposta = "💾 Backup complet creat correctament ✅"
        guardar_historial("IA", resposta)
        return personalitzar_resposta(resposta, perfils, config)

    resposta_acudit = respondre_peticio_acudit(pregunta)

    if resposta_acudit:
        guardar_historial("IA", resposta_acudit)
        return personalitzar_resposta(resposta_acudit, perfils, config)

    resposta_canvi_perfil = intentar_canviar_perfil(pregunta, perfils, config)

    if resposta_canvi_perfil:
        guardar_historial("IA", resposta_canvi_perfil)
        return personalitzar_resposta(resposta_canvi_perfil, perfils, config)

    resposta_record = intentar_recordar(pregunta, perfils, config)

    if resposta_record:
        guardar_historial("IA", resposta_record)
        return personalitzar_resposta(resposta_record, perfils, config)

    resposta_gpu = respondre_gpu_actuals(pregunta)

    if resposta_gpu:
        guardar_historial("IA", resposta_gpu)
        return personalitzar_resposta(resposta_gpu, perfils, config)

    resposta_perfil = respondre_perfil(pregunta, perfils, config)

    if resposta_perfil:
        guardar_historial("IA", resposta_perfil)
        return personalitzar_resposta(resposta_perfil, perfils, config)

    resposta_mates = intentar_calcular(pregunta)

    if resposta_mates:
        guardar_historial("IA", resposta_mates)
        return personalitzar_resposta(resposta_mates, perfils, config)

    resposta_exacta, pregunta_trobada, semblanca = buscar_resposta_exacta(pregunta, coneixement)

    if resposta_exacta and semblanca >= 0.92:
        guardar_coneixement(coneixement)
        guardar_historial("IA", resposta_exacta)
        return personalitzar_resposta(resposta_exacta, perfils, config)

    resposta_memoria = buscar_resposta_intelligent(pregunta, coneixement, biblioteca)

    if resposta_memoria:
        guardar_coneixement(coneixement)
        guardar_historial("IA", resposta_memoria)
        return personalitzar_resposta(resposta_memoria, perfils, config)

    if resposta_exacta:
        resposta = f"Crec que vols dir: '{pregunta_trobada}' 🤔\n\n{resposta_exacta}"
        guardar_coneixement(coneixement)
        guardar_historial("IA", resposta)
        return personalitzar_resposta(resposta, perfils, config)

    resposta = "No sé respondre això encara 😅\n\nPer ensenyar-m'ho, escriu per exemple:\n- recorda que el meu joc preferit és Minecraft"
    guardar_historial("IA", resposta)
    return personalitzar_resposta(resposta, perfils, config)


def intentar_canviar_perfil(pregunta, perfils, config):
    if cervell and hasattr(cervell, "intentar_canviar_perfil_per_text"):
        try:
            resposta = cervell.intentar_canviar_perfil_per_text(pregunta, perfils, config)
            if resposta:
                return resposta
        except Exception:
            pass

    text = normalitzar_text(pregunta)

    if "perfil" not in text and "entra" not in text:
        return None

    for clau, dades in perfils.items():
        nom = normalitzar_text(dades.get("nom", clau))

        if clau in text or nom in text:
            config["perfil_actiu"] = clau
            guardar_config(config)

            tracte = dades.get("tracte", "bro")
            return f"Has entrat al perfil de {dades.get('nom', clau)}, {tracte} ✅"

    return None


def intentar_recordar(pregunta, perfils, config):
    if cervell and hasattr(cervell, "guardar_record_automatic_perfil_actiu"):
        try:
            resposta = cervell.guardar_record_automatic_perfil_actiu(pregunta, perfils, config)
            if resposta:
                return resposta
        except Exception:
            pass

    match = re.match(r"recorda que (.+?) (?:es|és) (.+)", pregunta, re.IGNORECASE)

    if not match:
        return None

    clau_perfil = obtenir_clau_perfil_actiu(perfils, config)
    camp = normalitzar_text(match.group(1)).replace(" ", "_")
    valor = match.group(2).strip()

    perfils[clau_perfil][camp] = valor
    guardar_json(FITXER_PERFILS, perfils)

    tracte = obtenir_tracte(perfils, config)

    return f"Guardat, {tracte}! {clau_bonica(camp)} és {valor} 🧠💾"


def respondre_perfil(pregunta, perfils, config):
    if cervell and hasattr(cervell, "respondre_des_de_perfils"):
        try:
            resposta = cervell.respondre_des_de_perfils(pregunta, perfils)
            if resposta:
                return resposta
        except Exception:
            pass

    if cervell and hasattr(cervell, "respondre_des_del_perfil_actiu"):
        try:
            resposta = cervell.respondre_des_del_perfil_actiu(pregunta, perfils, config)
            if resposta:
                return resposta
        except Exception:
            pass

    text = normalitzar_text(pregunta)

    clau = obtenir_clau_perfil_actiu(perfils, config)
    dades = perfils[clau]
    nom = dades.get("nom", clau)

    if text in ["que saps de mi", "que recordes de mi", "perfil", "veure perfil"]:
        return formatar_perfil(clau, dades)

    if "com em dic" in text:
        return f"Et dius {nom}."

    if "color preferit" in text and "color_preferit" in dades:
        return f"El color preferit de {nom} és {dades['color_preferit']}."

    if "que li agrada" in text or "que tagrada" in text:
        if "li_agrada" in dades:
            return f"A {nom} li agrada: {valor_bonic(dades['li_agrada'])}."

    return None


def fer_backup_complet():
    temps = datetime.now().strftime("%Y%m%d_%H%M%S")
    carpeta = CARPETA_BACKUPS / f"backup_web_{temps}"
    carpeta.mkdir(parents=True, exist_ok=True)

    fitxers = [
        FITXER_CONEIXEMENT,
        FITXER_BIBLIOTECA,
        FITXER_PERFILS,
        FITXER_CONFIG,
        FITXER_NOTES,
        FITXER_ACUDITS,
        FITXER_ACUDITS_CURATS
    ]

    for fitxer in fitxers:
        if fitxer.exists():
            shutil.copy(fitxer, carpeta / fitxer.name)


# =========================
# API WEB
# =========================

@app.route("/")
def index():
    return HTML


@app.route("/health")
def health():
    return jsonify({
        "ok": True,
        "app": "MARTINAKUS IA WEB V8"
    })


@app.route("/api/chat", methods=["POST"])
def api_chat():
    try:
        dades = request.get_json(silent=True) or {}
        missatge = dades.get("missatge", "")

        resposta = resposta_web(missatge)

        return jsonify({
            "resposta": resposta
        })

    except Exception as error:
        print("ERROR A /api/chat:")
        traceback.print_exc()

        return jsonify({
            "error": str(error),
            "resposta": "Error intern del servidor."
        }), 500


@app.route("/api/perfils")
def api_perfils():
    try:
        coneixement, biblioteca, perfils, config, notes = carregar_tot()

        clau = obtenir_clau_perfil_actiu(perfils, config)
        nom_actiu = perfils[clau].get("nom", clau)
        tracte = obtenir_tracte(perfils, config)

        return jsonify({
            "perfils": perfils,
            "perfil_actiu": clau,
            "nom_actiu": nom_actiu,
            "tracte": tracte,
            "total_coneixement": len(coneixement) + len(ACUDITS),
            "total_biblioteca": len(biblioteca),
            "total_notes": len(notes),
            "estat_cervell": "OK" if cervell else "fallback"
        })

    except Exception as error:
        print("ERROR A /api/perfils:")
        traceback.print_exc()

        return jsonify({
            "error": str(error)
        }), 500


@app.route("/api/canviar_perfil", methods=["POST"])
def api_canviar_perfil():
    try:
        dades = request.get_json(silent=True) or {}
        perfil_nou = dades.get("perfil", "marti")

        coneixement, biblioteca, perfils, config, notes = carregar_tot()

        if perfil_nou not in perfils:
            return jsonify({
                "resposta": "Aquest perfil no existeix 😅"
            })

        config["perfil_actiu"] = perfil_nou
        guardar_config(config)

        nom = perfils[perfil_nou].get("nom", perfil_nou)
        tracte = obtenir_tracte(perfils, config)

        resposta = f"Has entrat al perfil de {nom}, {tracte} ✅"
        resposta = personalitzar_resposta(resposta, perfils, config)

        guardar_historial("IA", resposta)

        return jsonify({
            "resposta": resposta
        })

    except Exception as error:
        print("ERROR A /api/canviar_perfil:")
        traceback.print_exc()

        return jsonify({
            "error": str(error)
        }), 500


@app.route("/api/perfil_actual")
def api_perfil_actual():
    try:
        coneixement, biblioteca, perfils, config, notes = carregar_tot()

        clau = obtenir_clau_perfil_actiu(perfils, config)
        resposta = formatar_perfil(clau, perfils[clau])
        resposta = personalitzar_resposta(resposta, perfils, config)

        return jsonify({
            "resposta": resposta
        })

    except Exception as error:
        print("ERROR A /api/perfil_actual:")
        traceback.print_exc()

        return jsonify({
            "error": str(error)
        }), 500


@app.route("/api/stats")
def api_stats():
    try:
        coneixement, biblioteca, perfils, config, notes = carregar_tot()

        resposta = formatar_stats(coneixement, biblioteca, perfils, config, notes)
        resposta = personalitzar_resposta(resposta, perfils, config)

        return jsonify({
            "resposta": resposta
        })

    except Exception as error:
        print("ERROR A /api/stats:")
        traceback.print_exc()

        return jsonify({
            "error": str(error)
        }), 500


@app.route("/api/backup", methods=["POST"])
def api_backup():
    try:
        fer_backup_complet()

        return jsonify({
            "resposta": "💾 Backup complet creat correctament ✅"
        })

    except Exception as error:
        print("ERROR A /api/backup:")
        traceback.print_exc()

        return jsonify({
            "error": str(error)
        }), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))

    print("MARTINAKUS IA WEB V8")
    print("Obre al navegador:")
    print(f"http://127.0.0.1:{port}")

    app.run(host="0.0.0.0", port=port, debug=False)
