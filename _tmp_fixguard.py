path='scripts/generate-optimized-images.py'
text=open(path,'r',encoding='utf-8').read()
# move guard to right after mkdir/report mkdir block (which is before emit-compact?)
old = """    report_out.parent.mkdir(parents=True, exist_ok=True)

    # isolated test mode: never allow writing production manifest/report destinations
    if os.environ.get('AAKRITI_MANIFEST_TEST_MODE') == '1':
        prod = {DEFAULT_MANIFEST_OUT.resolve(), DEFAULT_CANONICAL_MANIFEST_OUT.resolve(), DEFAULT_REPORT_OUT.resolve()}
        for p in [manifest_out.resolve(), canonical_manifest_out.resolve(), report_out.resolve()]:
            if p in prod:
                print(f'ERROR test-mode refused to write production artifact: {p}'); return 2"""
if old not in text:
    print('not found')
    raise SystemExit(1)
new = """    report_out.parent.mkdir(parents=True, exist_ok=True)

    # isolated test mode: never allow writing production manifest/report destinations
    if os.environ.get('AAKRITI_MANIFEST_TEST_MODE') == '1':
        prod = {DEFAULT_MANIFEST_OUT.resolve(), DEFAULT_CANONICAL_MANIFEST_OUT.resolve(), DEFAULT_REPORT_OUT.resolve()}
        for p in [manifest_out.resolve(), canonical_manifest_out.resolve(), report_out.resolve()]:
            if p in prod:
                print(f'ERROR test-mode refused to write production artifact: {p}'); return 2"""
# it's already there; but is it before emit-compact? emit-compact is at "if args.emit_compact_from_canonical:" which comes earlier (line ~252).
# We need guard before that.
# find emit block
idx = text.find("    # Deterministic compact manifest emission from canonical full manifest (no generation).")
guard = r"""
    # isolated test mode: never allow writing production manifest/report destinations
    if os.environ.get('AAKRITI_MANIFEST_TEST_MODE') == '1':
        prod = {DEFAULT_MANIFEST_OUT.resolve(), DEFAULT_CANONICAL_MANIFEST_OUT.resolve(), DEFAULT_REPORT_OUT.resolve()}
        for p in [manifest_out.resolve(), canonical_manifest_out.resolve(), report_out.resolve()]:
            if p in prod:
                print(f'ERROR test-mode refused to write production artifact: {p}'); return 2
"""
if idx == -1:
    print('no emit')
    raise SystemExit(1)
# insert guard before emit if not present there
if text[idx-len(guard):idx] != guard:
    text = text[:idx] + guard + text[idx:]
    print('inserted before emit')
else:
    print('already there')
open(path,'w',encoding='utf-8').write(text)
