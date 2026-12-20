// Offline fixture reader. A real host authenticates the grant graph and caller.
include!("build/permissions.rs");
use std::{
    collections::BTreeMap,
    io::{self, BufRead},
};

struct Grant {
    parent: u64,
    issuer: u64,
    fields: [u64; 6],
    live: u64,
}

fn allowed(
    store: &BTreeMap<u64, Grant>,
    mut key: u64,
    now: u64,
    caller: u64,
    target: u64,
    r: u64,
    w: u64,
) -> bool {
    let mut path = Vec::new();
    let root = loop {
        let Some(node) = store.get(&key) else {
            return false;
        };
        if node.parent == 0 {
            break node;
        }
        path.push(node);
        key = node.parent;
    };
    let mut current = root.fields;
    let mut live = root.live;
    for child in path.into_iter().rev() {
        let [
            parent_holder,
            parent_scope,
            parent_read,
            parent_write,
            parent_expiry,
            parent_depth,
        ] = current;
        let [owner, resource, read, write, end, depth] = child.fields;
        let (user, scope, rd, wr, expiry, hops, status) = step(
            parent_holder,
            parent_scope,
            parent_read,
            parent_write,
            parent_expiry,
            parent_depth,
            live,
            now,
            child.issuer,
            resource,
            1,
            owner,
            read,
            write,
            end,
            depth,
        );
        if status != 1 {
            return false;
        }
        current = [user, scope, rd, wr, expiry, hops];
        live = child.live;
    }
    let [
        parent_holder,
        parent_scope,
        parent_read,
        parent_write,
        parent_expiry,
        parent_depth,
    ] = current;
    step(
        parent_holder,
        parent_scope,
        parent_read,
        parent_write,
        parent_expiry,
        parent_depth,
        live,
        now,
        caller,
        target,
        2,
        0,
        r,
        w,
        0,
        0,
    )
    .6 == 2
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut store = BTreeMap::<u64, Grant>::new();
    for line in io::stdin().lock().lines() {
        let line = line?;
        let mut words = line.split('#').next().unwrap().split_whitespace();
        let Some(cmd) = words.next() else { continue };
        let values = words
            .map(str::parse::<u64>)
            .collect::<Result<Vec<_>, _>>()?;
        match (cmd, values.as_slice()) {
            ("grant", &[id, parent, issuer, owner, scope, r, w, end, depth]) => {
                if id == 0 || store.contains_key(&id) {
                    return Err("zero or reused grant ID".into());
                }
                // Prior parents only. This makes cycles impossible, including self-parenting.
                if parent == 0 && (!store.is_empty() || issuer != 0)
                    || parent != 0 && !store.contains_key(&parent)
                {
                    return Err("invalid parent or second root".into());
                }
                store.insert(
                    id,
                    Grant {
                        parent,
                        issuer,
                        fields: [owner, scope, r, w, end, depth],
                        live: 1,
                    },
                );
            }
            ("revoke", &[id]) => store.get_mut(&id).ok_or("unknown grant")?.live = 0,
            ("check", &[id, now, caller, scope, r, w]) => {
                let yes = allowed(&store, id, now, caller, scope, r, w);
                println!(
                    "{} grant={id} at={now} actor={caller} scope={scope} read={r} write={w}",
                    if yes { "ALLOW" } else { "DENY" }
                );
            }
            _ => return Err("invalid command".into()),
        }
    }
    Ok(())
}
