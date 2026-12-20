"""Require a concrete witness for each deliberate bug in a temporary copy."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import z3

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'proof'))
from verify import obligations

source = (root / 'permissions/src/lib.rt').read_text()
header, body = source.split('\n{\n')
bugs = [
    ('identity', 'actor != holder', 'actor > holder'),
    ('scope', 'target != scope', 'target > scope'),
    ('revocation', 'live != 1', 'live > 1'),
    ('expiry', 'now >= expiry', 'now > expiry'),
    ('expiry', 'until <= expiry', 'until >= expiry'),
    ('expiry', 'now < until', 'now <= until'),
    ('rights', 'r > rd', 'r > 1'),
    ('rights', 'w > wr', 'w > 1'),
    ('single_action', ' && r != w', ''),
    ('exact_delegation', 'subject > 0', 'subject == 0'),
    ('depth', 'hops < depth', 'hops <= depth'),
    ('leaf_access', 'kind == 2', 'kind == 2 && depth > 0'),
    ('child_binding', 'return (subject, scope', 'return (holder, scope'),
    ('ancestor_step', 'scope, r, w, until', 'scope, r, 1, until'),
    ('erasure', '0, 0, 0, 0, 0, 0, 2', 'holder, 0, 0, 0, 0, 0, 2'),
    ('absorbing_denial', 'holder == 0 || ', ''),
]
with tempfile.TemporaryDirectory() as work:
    os.chdir(work)
    Path('permissions/src').mkdir(parents=True)
    for prop, old, new in bugs:
        if old not in body:
            raise RuntimeError(old)
        Path('permissions/src/lib.rt').write_text(header + "\n{\n" + body.replace(old, new, 1))
        subprocess.run([root / 'compile.sh'], check=True)
        s = z3.Solver()
        s.add(obligations()[prop])
        if s.check() != z3.sat:
            raise RuntimeError(f'No counterexample for {prop} after changing {old}')
        print('Detected', prop, old.strip())
    os.chdir(root)
