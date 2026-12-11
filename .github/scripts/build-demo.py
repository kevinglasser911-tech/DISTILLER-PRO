from pathlib import Path
import json
root=Path(__file__).resolve().parents[2]
demo=root/'docs/demo'
html=(root/'DISTILLER_Pro/web_source.html').read_text()
decor=json.loads((demo/'decor.json').read_text())
csp="""<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'; frame-src 'none'; object-src 'none'">"""
html=html.replace('<head>','<head>'+csp+'<script>'+(demo/'mock.js').read_text()+'</script>',1)
html=html.replace('</head>',decor['css']+'</head>',1)
html=html.replace('<header class="top">',decor['ribbon']+'<header class="top">',1)
html=html.replace('</body>','<script>'+decor['tail']+'</script></body>',1)
html=html.replace('V1.1.28-beta.1','V1.1.28').replace('Beta · V1.1.28','Demo · V1.1.28')
(demo/'index.html').write_text(html)
