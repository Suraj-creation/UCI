from pathlib import Path

root = Path(__file__).resolve().parent / 'concepts'
changes = {
    # Lower the outer terminal by eight units to open the continuation aperture.
    'a-continuity': [('V120A12 12 0 0 0 212 120', 'V128A12 12 0 0 0 212 128')],
    # Give the white I four extra units of breathing room at icon sizes.
    'b-invariant': [('H112V180', 'H110V180'), ('H144V180', 'H146V180')],
    # Join the left foundation into its branch; keep the right frontier open.
    'c-root-and-reach': [('H24V64H56C86 64', 'H24V24H64V64C90 64'), (' M24 24H64V48H24Z', '')],
}
for name, edits in changes.items():
    for kind in ['', '-lockup']:
        source = root / f'{name}{kind}-v1.svg'
        raw = source.read_text()
        for old, new in edits:
            assert old in raw, (source, old)
            raw = raw.replace(old, new)
        (root / f'{name}{kind}-v2.svg').write_text(raw)
print('Saved v2 optical refinements; all v1 artwork retained.')
