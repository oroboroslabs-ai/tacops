from pathlib import Path

p = Path(__file__).resolve().parent / "client" / "index.html"
s = p.read_text(encoding="utf-8")

a1 = """  STATE.identities=s.identities;STATE.groups=s.groups;STATE.relay=s.relay;
  if(s.preview&&!STATE.current){STATE.current=s.preview;renderStage();}"""
b1 = """  STATE.identities=s.identities;STATE.groups=s.groups;STATE.relay=s.relay;"""

a2 = """  $('#idSelect').innerHTML=s.identities.map(i=>`<option value="${esc(i.handle)}">${esc(i.handle)}</option>`).join('');"""
b2 = a2 + """
  if(s.preview&&!STATE.current){STATE.current=s.preview;renderStage();}"""

if a1 in s:
    s = s.replace(a1, b1)
    print("removed early render")
else:
    print("early render anchor miss")

if a2 in s:
    s = s.replace(a2, b2)
    print("inserted render after selector")
else:
    print("selector anchor miss")

p.write_text(s, encoding="utf-8")
