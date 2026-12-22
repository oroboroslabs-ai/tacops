import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "client"

MAP = {
    # core text
    "#eaf3f5": "#f4efe6",
    "#8fa3ad": "#9aa6a3",
    "#cfe9e4": "#d9d2c4",
    "#c9ffef": "#fff1cf",
    # accent system: verdigris = trust/verified, brass = action, coral = fork/error
    "#8bf3d3": "#6fe0b8",
    "#4fb79c": "#3f9c81",
    "#87f5d4": "#f0c979",
    "#ffc98a": "#e8c07a",
    "#ff8f8f": "#ef8a70",
    "#39b894": "#c99a3f",
    # buttons / active nav
    "#b9ffe9": "#f7d488",
    "#6ee7c7": "#d9a441",
    "#06110d": "#171007",
    "#04110c": "#171007",
    "#07110d": "#171007",
    # background auroras
    "#123a44": "#2a2317",
    "#1a2a5a": "#14231f",
    "#0c3a33": "#1b2340",
    "#1fd3a7": "#e3b04b",
    "#3b6bff": "#57c7a3",
    "#7b3bff": "#3a4a8c",
    # rgba accents
    "rgba(139,243,211,": "rgba(111,224,184,",
    "rgba(255,201,138,": "rgba(232,192,122,",
    "rgba(255,143,143,": "rgba(239,138,112,",
    "rgba(207,233,228,": "rgba(217,210,196,",
    "rgba(99,227,193,": "rgba(227,176,75,",
    "rgba(110,231,199,": "rgba(227,176,75,",
    # percent-encoded favicon colours
    "%2387f5d4": "%23f0c979",
    "%238bf3d3": "%236fe0b8",
}

for name in ("index.html", "p2p.html"):
    p = ROOT / name
    s = p.read_text(encoding="utf-8")
    before = s
    for a, b in MAP.items():
        s = s.replace(a, b)
    # non-blocking relay probe + immediate hash view (index only)
    if name == "index.html":
        old_tail = """  try{
    const c=new AbortController();const t=setTimeout(()=>c.abort(),2500);
    const h=await fetch('/api/relay/health',{signal:c.signal}).then(r=>r.json());clearTimeout(t);
    $('#relayPill').textContent=h.ok?`relay ${h.groups??0} groups`:'relay down';
    $('#relayPill').className='pill '+(h.ok?'ok':'bad');
  }catch{$('#relayPill').textContent='relay offline';$('#relayPill').className='pill bad';}
}"""
        new_tail = """  probeRelay();
}

async function probeRelay(){
  try{
    const c=new AbortController();const t=setTimeout(()=>c.abort(),2500);
    const h=await fetch('/api/relay/health',{signal:c.signal}).then(r=>r.json());clearTimeout(t);
    $('#relayPill').textContent=h.ok?`relay ${h.groups??0} groups`:'relay down';
    $('#relayPill').className='pill '+(h.ok?'ok':'bad');
  }catch{$('#relayPill').textContent='relay offline';$('#relayPill').className='pill bad';}
}"""
        s = s.replace(old_tail, new_tail)
        old_boot = "refresh().then(()=>{const h=location.hash.slice(1);if(['groups','wire','solo','spadial','p2p'].includes(h))switchView(h);}).catch(e=>toast(e.message));"
        new_boot = "const _v=location.hash.slice(1);if(['groups','wire','solo','spadial','p2p'].includes(_v))switchView(_v);refresh().catch(e=>toast(e.message));"
        s = s.replace(old_boot, new_boot)
    p.write_text(s, encoding="utf-8")
    print(name, "changed" if s != before else "UNCHANGED")
