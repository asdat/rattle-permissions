"""Look for a counterexample to each claim over the full unsigned input space."""
from pathlib import Path
import z3 as z
from mir import MAX, interpret
from source import evaluate

args = z.Ints('holder scope rd wr expiry depth live now actor target kind subject r w until hops')
holder, scope, rd, wr, expiry, depth, live, now, actor, target, kind, subject, r, w, until, hops = args
domain = z.And(*[z.And(0 <= v, v <= MAX) for v in args])
empty = (0,) * 6


def same(xs, ys):
    return z.And(*[x == y for x, y in zip(xs, ys, strict=True)])


# Independent set model. Explicitly enumerate the three nonempty permission sets.
read = same((r, w), (1, 0))
write = same((r, w), (0, 1))
both = same((r, w), (1, 1))
subset = z.Or(z.And(read, rd == 1), z.And(write, wr == 1), z.And(both, rd == 1, wr == 1))
valid = z.And(actor > 0, target > 0, actor == holder, target == scope, live == 1,
              expiry > now, z.Or(rd == 0, rd == 1), z.Or(wr == 0, wr == 1), subset)
issue = z.And(valid, kind == 1, subject > 0, until >= now+1, until <= expiry, depth >= hops+1)
use = z.And(valid, kind == 2, z.Or(read, write), same((subject, until, hops), (0, 0, 0)))
child = (subject, target, r, w, until, hops)

# Pick any ancestor and let n count the edges from it. The ancestor can be
# the root, or any intermediate grant. Ghost arithmetic uses unbounded integers.
a_scope, a_rd, a_wr, a_expiry, a_depth, n = z.Ints('a_scope a_rd a_wr a_expiry a_depth n')


def bounded(state, distance):
    _, resource, can_read, can_write, end, remaining = state
    return z.And(distance >= 0, resource == a_scope, can_read <= a_rd, can_write <= a_wr,
                 end <= a_expiry, remaining >= 0, remaining + distance <= a_depth)


def properties(out):
    grant = out[:6]
    owner, resource, can_read, can_write, end, remaining, status = out
    accepted, delegated, allowed = status != 0, status == 1, status == 2
    before = bounded(args[:6], n)
    return {
        'status': z.Or(status == 0, delegated, allowed),
        'exact_delegation': delegated == issue,
        'exact_access': allowed == use,
        'child_binding': z.Implies(delegated, same(grant, child)),
        'identity': z.Implies(accepted, z.And(actor == holder, holder > 0)),
        'scope': z.Implies(accepted, z.And(target == scope, target > 0)),
        'revocation': z.Implies(live != 1, status == 0),
        'expiry': z.Implies(accepted, z.And(now < expiry,
                            z.Implies(delegated, z.And(now < end, end <= expiry)))),
        'rights': z.Implies(accepted, z.And(r <= rd, w <= wr, rd <= 1, wr <= 1, r+w >= 1)),
        'single_action': z.Implies(allowed, z.And(kind == 2, r+w == 1)),
        'depth': z.Implies(delegated, remaining < depth),
        'leaf_access': z.Implies(z.And(depth == 0, use), allowed),
        'erasure': z.Implies(z.Not(delegated), same(grant, empty)),
        'absorbing_denial': z.Implies(holder == 0, z.And(status == 0, same(grant, empty))),
        'ancestor_step': z.Implies(z.And(before, delegated), bounded(grant, n+1)),
        'ancestor_access': z.Implies(z.And(before, allowed), z.And(target == a_scope, r <= a_rd,
                                     w <= a_wr, now < a_expiry, n <= a_depth)),
        'ranges': z.And(*[z.And(0 <= v, v <= MAX) for v in out]),
    }


def obligations():
    direct, unsafe = evaluate(Path('permissions/src/lib.rt').read_text(), args, 7)
    paths, risk = interpret('permissions', args, 7)
    cases = {'source_contracts': [unsafe], 'missing_return_or_overflow': [risk]}
    for path, output in paths:
        claims = properties(output)
        claims['source_equals_mir'] = same(output, direct)
        for key, claim in claims.items():
            cases.setdefault(key, []).append(z.And(path, z.Not(claim)))
    # Base case: the current grant itself is an ancestor at distance zero.
    cases['ancestor_base'] = [
        z.And(same((a_scope, a_rd, a_wr, a_expiry, a_depth), args[1:6]),
              z.Not(bounded(args[:6], 0)))]
    return {key: z.And(domain, z.Or(*bad)) for key, bad in cases.items()}


if __name__ == '__main__':
    for name, formula in obligations().items():
        solver = z.Solver()
        solver.add(formula)
        Path('build', name + '.smt2').write_text(solver.to_smt2())
        answer = solver.check()
        if answer != z.unsat:
            raise SystemExit(f'{name}: {solver.model() if answer == z.sat else solver.reason_unknown()}')
        print(name, 'UNSAT')
