from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[2]
base='ce1400ca4fc6b7f79abc480b610cd8cba0936a14'
def before(path):
    return subprocess.check_output(['git','show',base+':'+path],cwd=root).decode()
for path in ['DISTILLER_Pro/DISTILLER_Pro.ino','DISTILLER_Pro/web_source.html']:
    expected=before(path).replace('V1.1.28-beta.1','V1.1.29').replace('V1.1.28','V1.1.29').replace('Beta · V1.1.29','Stable · V1.1.29')
    assert (root/path).read_text()==expected, path+' changed beyond version labels'
changed=subprocess.check_output(['git','diff','--name-only',base,'--','DISTILLER_Pro','custom_components'],cwd=root,text=True).splitlines()
allowed={'DISTILLER_Pro/'+p for p in ['DISTILLER_Pro.ino','web_source.html','distiller_pro_web_page.h','tools/build_web.py','tools/check_web_versions.py','tools/test_setup_web122.py','README_RU.md','CHANGELOG_RU.md']}
assert set(changed)<=allowed, changed
print('PASS: V1.1.29 changes only version labels, generated UI, tests and documentation; functional modules unchanged')
