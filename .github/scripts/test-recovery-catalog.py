from web_factory import recovery_catalog
def releases(*versions):
    return [{'tag_name':v} for v in versions]
def tags(*versions):
    return [r['tag_name'] for r in recovery_catalog(releases(*versions))]
assert tags('V1.1.22','v1.1.18','V1.1.29','V1.1.21','V1.1.28')==['V1.1.29','V1.1.28','V1.1.22']
assert tags('V1.1.31','V1.1.29','V1.1.28','V1.1.22')==['V1.1.31','V1.1.29','V1.1.22']
assert tags('V1.1.36','V1.1.34','V1.1.33','V1.1.22')==['V1.1.36','V1.1.34','V1.1.22']
assert tags('V1.1.34','V1.1.33','V1.1.32','V1.1.22')==['V1.1.34','V1.1.33','V1.1.22']
assert tags('V1.1.33','V1.1.32','V1.1.31','V1.1.22')==['V1.1.33','V1.1.32','V1.1.22']
assert tags('V1.1.32','V1.1.31','V1.1.29','V1.1.22')==['V1.1.32','V1.1.31','V1.1.22']
assert tags('V1.1.22','V1.1.21','v1.1.18')==['V1.1.22','V1.1.21','v1.1.18']
for bad in [('V1.1.29','V1.1.28'),('V1.1.22','V1.1.29','v1.1.29')]:
    try: tags(*bad)
    except ValueError: pass
    else: raise AssertionError('unsafe catalog accepted')
print('PASS: at most three images; two newest and pinned recovery; reject missing recovery and duplicate versions')
