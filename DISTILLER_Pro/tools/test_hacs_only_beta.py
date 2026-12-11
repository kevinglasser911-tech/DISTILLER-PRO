"""Static compatibility and actual extracted rollover deadline test."""
from pathlib import Path
import ast, json, re, subprocess, tempfile
root = Path(__file__).resolve().parents[1]
repo = root.parent
ha = (root / "ha_mqtt.h").read_text()
tg = (root / "telegram_notify.h").read_text()
payload = (root / "ha_payload.h").read_text()
assert "PubSubClient" not in ha and "xTaskCreate" not in ha
assert '"/api/ha/local/state"' in ha and "haAuthorized30()" in ha
assert '"/api/ha/local/config"' in ha
assert 'href="/ha"' in (root / "web_source.html").read_text()
keys = set(re.findall(r'\{"([a-z0-9_]+)","', payload))
component = repo / "custom_components" / "distiller_pro"
actual = set()
for filename in ("sensor.py", "binary_sensor.py"):
    tree = ast.parse((component / filename).read_text())
    for item in tree.body:
        if isinstance(item, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "DESCRIPTIONS" for t in item.targets):
            actual.update(t[0] for t in ast.literal_eval(item.value))
assert len(keys) == 30 and actual == keys, (keys-actual,actual-keys)
assert json.loads((component/"manifest.json").read_text())["iot_class"] == "local_polling"

web=(root/"web_source.html").read_text()
for id_ in ("haEnabled","haNotice","haIp30","haKey30","haRepo30","haCopyRepo30","haRotate30"):
    assert len(re.findall(r'id="'+id_+r'"',web))==1, id_
assert 'id="haHost"' not in web and 'id="haPort"' not in web
for script in re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>",web,re.S|re.I):
    if not script.strip(): continue
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)/"script.js";p.write_text(script)
        subprocess.run(["node","--check",str(p)],check=True)
ino=(root/"DISTILLER_Pro.ino").read_text()
assert '"X-Thermo-Key"' in ino
assert 'dp30-ha' in ino
print("PASS: HACS contract, 30 entities, UI identifiers and JavaScript syntax")
