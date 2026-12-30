//! Regions of calls: `let a = read_log(path)?`, where the function reads a file and makes much that it does not give
//! back, becomes a loop of one round that keeps what the call gives (spec/memory.md, "Regions of calls"):
//!
//!     let box: [T] = []
//!     for REGION in 0..1 { push(box, read_log(path)) }
//!     let a = box[0]?
//!
//! The round's arena then holds all that the call made; at its end what it gave back moves below it (`Keep::made`,
//! own.rs `region_made`), and the rest is freed. Without this it stayed until the calling function returned.

use crate::ast::*;
use crate::fast::{blocks, declares, exprs, parts, Facts};
use std::collections::{HashMap, HashSet};

/// The name of the loop variable of a region
pub const REGION: &str = "\u{1}region";
/// and of a part of a round (`free_parts`)
const PART: &str = "\u{1}part";

pub fn is_region(s: &Stmt) -> bool {
    matches!(&s.k, SK::For(n, ..) if n == REGION)
}

pub fn regions(p: &mut Prog) {
    let heavy: Vec<bool> = p.funcs.iter().map(|f| f.ext.is_none() && reads_file(&f.body)).collect();
    for f in &mut p.funcs {
        if f.ext.is_some() || f.name.contains(' ') {
            continue; // parallel code and other functions that the compiler made
        }
        let mut locals = std::mem::take(&mut f.locals);
        block(&mut f.body, &mut locals, &heavy);
        f.locals = locals;
    }
}

/// Does the body call read_file itself? A file is the usual reason for a large temporary.
fn reads_file(b: &[Stmt]) -> bool {
    fn expr(e: &Expr) -> bool {
        let mut found = matches!(e.k, EK::Call(_, _, _, Callee::Builtin(B::ReadFile)));
        if !found && !matches!(e.k, EK::Fun(..)) {
            parts(e, &mut |x| found |= expr(x));
        }
        found
    }
    b.iter().any(|s| exprs(s).iter().any(|(e, _)| expr(e)) || blocks(s).into_iter().any(reads_file))
}

/// The call of `let a = f(x)` or `let a = f(x)?` when f is heavy and gives data
fn call<'a>(e: &'a Expr, heavy: &[bool]) -> Option<&'a Expr> {
    let c = match &e.k {
        EK::Call(..) => e,
        // `?`: the arms give the value of `Ok` or leave the function
        EK::Match(m) if m.arms.iter().all(|a| a.value.is_none() || a.body.is_empty() && a.value.as_ref().and_then(crate::fast::var).is_some_and(|v| a.binds.iter().any(|b| b.1 == v))) => &m.on,
        _ => return None,
    };
    let EK::Call(_, _, a, Callee::User(g)) = &c.k else { return None };
    let simple = a.iter().all(|x| matches!(x.k, EK::Var(..) | EK::Int(_) | EK::Str(_) | EK::Field(..) | EK::Bin(..)));
    (heavy[*g] && simple && !crate::fast::scalar(&c.ty) && c.ty != Ty::Str).then_some(c)
}

fn ex(k: EK, sp: crate::diag::Span, ty: Ty) -> Expr {
    Expr { k, sp, ty, paren: false, height: 1, rg: ANY }
}

fn block(b: &mut Vec<Stmt>, locals: &mut Vec<Ty>, heavy: &[bool]) {
    let mut i = 0;
    while i < b.len() {
        let SK::Let(_, _, _, _, _, init, _) = &b[i].k else {
            i += 1;
            continue;
        };
        let Some(c) = call(init, heavy) else {
            i += 1;
            continue;
        };
        let (sp, t) = (b[i].sp, c.ty.clone());
        let at = Ty::Arr(Box::new(t.clone()));
        locals.push(at.clone());
        let bx = locals.len() - 1;
        locals.push(Ty::Int);
        let r = locals.len() - 1;
        let var = |sp| ex(EK::Var(format!("{REGION} box"), bx), sp, at.clone());
        // the value of the `let` becomes box[0]: the call itself, or what `?` takes out of it
        let SK::Let(_, _, _, _, _, init, _) = &mut b[i].k else { unreachable!() };
        let item = ex(EK::Index(Box::new(var(sp)), Box::new(ex(EK::Int(0), sp, Ty::Int))), sp, t.clone());
        let c = match &mut init.k {
            EK::Match(m) => std::mem::replace(&mut m.on, item),
            _ => std::mem::replace(init, item),
        };
        let push = ex(EK::Call("push".into(), sp, vec![var(sp), c], Callee::Builtin(B::Push)), sp, Ty::Void);
        let round = Stmt { k: SK::For(REGION.into(), sp, ex(EK::Int(0), sp, Ty::Int), ex(EK::Int(1), sp, Ty::Int), vec![Stmt { k: SK::Expr(push), sp }], r), sp };
        let decl = Stmt { k: SK::Let(format!("{REGION} box"), sp, sp, false, None, ex(EK::Array(vec![]), sp, at.clone()), bx), sp };
        b.insert(i, round);
        b.insert(i, decl);
        i += 3;
    }
    for s in b.iter_mut() {
        if let SK::If(_, x, y) = &mut s.k {
            block(x, locals, heavy);
            block(y, locals, heavy);
        }
    }
}

/// A loop that stores something which own.rs cannot plan frees nothing until it ends, also not what its other statements
/// make: the texts of `n += len(report(w))`. So those of its statements that keep nothing become a loop of one round,
/// which frees what they made. The same in the functions that such a loop calls and whose garbage goes to it.
pub fn free_parts(p: &mut Prog) {
    if !p.funcs.iter().any(|f| f.ext.is_none() && looped(&f.body)) || crate::cgen::has_private_region(p) {
        return;
    }
    let facts = Facts::new(p);
    let n = p.funcs.len();
    let std = crate::inline::in_std(p);
    // not in parallel code and other functions that the compiler made
    let may = |i: usize| p.funcs[i].ext.is_none() && !std[i] && (p.funcs[i].is_test || !p.funcs[i].name.contains(' '));
    // the functions called where nothing is freed until a loop outside ends
    let mut called = vec![false; n];
    let mut cuts: Vec<Vec<Cut>> = (0..n).map(|_| vec![]).collect();
    let mut todo: Vec<(usize, bool)> = (0..n).filter(|i| may(*i) && looped(&p.funcs[*i].body)).map(|i| (i, false)).collect();
    let mut done = vec![[false; 2]; n];
    while let Some((i, whole)) = todo.pop() {
        if std::mem::replace(&mut done[i][whole as usize], true) {
            continue;
        }
        let f = &p.funcs[i];
        let plan = crate::own::plan(p, &facts, f, i);
        let mut w = Cuts { p, facts: &facts, plan: &plan, out: vec![], calls: vec![] };
        w.block(&f.body, whole);
        for g in w.calls {
            // a tidy function frees what it made itself, and so does one of `pkeep`; one that keeps nothing but gives
            // back data leaves its work with that data
            let (info, tidy) = facts.info(g);
            let own = tidy || facts.pkeep[g] || !(info.keeps || info.makes);
            if may(g) && (!own || crate::splice::everything()) && !std::mem::replace(&mut called[g], true) {
                todo.push((g, true));
            }
        }
        if whole || !called[i] {
            cuts[i] = w.out;
        }
    }
    for (i, c) in cuts.into_iter().enumerate().filter(|c| !c.1.is_empty()) {
        let mut body = std::mem::take(&mut p.funcs[i].body);
        let at: HashMap<(usize, usize), usize> = c.into_iter().map(|c| ((c.0, c.1), c.2)).collect();
        wrap(&mut body, &at, &mut p.funcs[i].locals);
        p.funcs[i].body = body;
    }
}
fn looped(b: &[Stmt]) -> bool {
    b.iter().any(|s| matches!(s.k, SK::While(..) | SK::For(..) | SK::Each(..)) || blocks(s).into_iter().any(looped))
}

/// The statements `.1..=.2` of the block at address `.0`
struct Cut(usize, usize, usize);
struct Cuts<'a> {
    p: &'a Prog,
    facts: &'a Facts,
    plan: &'a crate::own::Keep,
    out: Vec<Cut>,
    calls: Vec<usize>,
}
impl Cuts<'_> {
    /// `on`: what this block makes stays until a loop outside ends
    fn block(&mut self, b: &[Stmt], on: bool) {
        let last = if on { last_uses(b) } else { HashMap::new() };
        let mut i = 0;
        while i < b.len() {
            if on {
                if let Some(j) = self.run(b, i, &last) {
                    self.out.push(Cut(b.as_ptr() as usize, i, j));
                    i = j + 1;
                    continue;
                }
                exprs(&b[i]).iter().for_each(|e| calls(e.0, &mut self.calls));
            }
            let s = &b[i];
            match &s.k {
                SK::While(c, x) => self.looped(s, Some(c), x),
                SK::For(.., x, _) | SK::Each(.., x, _) => self.looped(s, None, x),
                _ => blocks(s).into_iter().for_each(|x| self.block(x, on)),
            }
            i += 1;
        }
    }
    fn looped(&mut self, s: &Stmt, c: Option<&Expr>, x: &[Stmt]) {
        // a loop that frees its rounds frees what is in them too
        if crate::splice::everything() || !self.plan.loops.contains_key(&(s as *const Stmt)) && !self.facts.cleans(c, x) {
            self.block(x, true);
        }
    }
    /// Does the statement use objects of Objective-C, handles or pointers, call C, or start or wait for other threads?
    /// These may count on what lives until the round ends, although no statement names it (spec/memory.md).
    fn outside(&self, s: &Stmt) -> bool {
        fn expr(p: &Prog, e: &Expr) -> bool {
            let mut found = holds(p, &e.ty, &mut HashSet::new())
                || match e.k {
                    EK::Call(_, _, _, Callee::User(g)) => p.funcs[g].ext.is_some(),
                    EK::Call(_, _, _, Callee::Builtin(b)) => b == B::Conc,
                    _ => false,
                };
            parts(e, &mut |x| found = found || expr(p, x));
            found
        }
        fn holds(p: &Prog, t: &Ty, seen: &mut HashSet<Ty>) -> bool {
            match t {
                Ty::Obj | Ty::Ptr | Ty::Handle(..) => true,
                Ty::Arr(x) => holds(p, x, seen),
                Ty::Map(k, x) => holds(p, k, seen) || holds(p, x, seen),
                Ty::Struct(i) => seen.insert(t.clone()) && p.structs[*i].tys.iter().any(|t| holds(p, t, seen)),
                Ty::Enum(i, _) => seen.insert(t.clone()) && p.enums[*i].variants.iter().any(|v| v.tys.iter().any(|t| holds(p, t, seen))),
                _ => false,
            }
        }
        exprs(s).iter().any(|e| expr(self.p, e.0)) || blocks(s).into_iter().any(|b| b.iter().any(|s| self.outside(s)))
    }
    /// The last statement of the longest part of `b` from `i` that can free what it makes. `last`: see `last_uses`
    fn run(&self, b: &[Stmt], i: usize, last: &HashMap<usize, usize>) -> Option<usize> {
        const MOST: usize = 24;
        let clean = |j: usize| self.facts.cleans(None, &b[i..=j]);
        if self.outside(&b[i]) || leaves(&b[i], false) || !clean(i) {
            return None;
        }
        // where a part may end: no later statement uses its variables
        let (mut ends, mut to) = (vec![], i);
        for j in i..b.len().min(i + MOST) {
            if j > i && (leaves(&b[j], false) || self.outside(&b[j])) {
                break;
            }
            declared(&b[j], &mut |v| to = to.max(last.get(&v).copied().unwrap_or(j)));
            if to <= j {
                ends.push(j);
            }
        }
        // a longer part than one that keeps something keeps it too
        let n = ends.partition_point(|j| clean(*j));
        n.checked_sub(1).map(|k| ends[k])
    }
}
/// The last statement of the block that names each variable
fn last_uses(b: &[Stmt]) -> HashMap<usize, usize> {
    fn expr(e: &Expr, i: usize, out: &mut HashMap<usize, usize>) {
        if let Some(v) = crate::fast::var(e) {
            out.insert(v, i);
        }
        if let EK::Match(m) = &e.k {
            m.arms.iter().for_each(|a| a.body.iter().for_each(|s| stmt(s, i, out)));
        }
        parts(e, &mut |x| expr(x, i, out));
    }
    fn stmt(s: &Stmt, i: usize, out: &mut HashMap<usize, usize>) {
        exprs(s).iter().for_each(|e| expr(e.0, i, out));
        blocks(s).into_iter().for_each(|b| b.iter().for_each(|s| stmt(s, i, out)));
    }
    let mut out = HashMap::new();
    b.iter().enumerate().for_each(|(i, s)| stmt(s, i, &mut out));
    out
}
fn calls(e: &Expr, out: &mut Vec<usize>) {
    if let EK::Call(_, _, _, Callee::User(g)) = &e.k {
        out.push(*g);
    }
    if let EK::Match(m) = &e.k {
        m.arms.iter().for_each(|a| a.body.iter().for_each(|s| exprs(s).iter().for_each(|e| calls(e.0, out))));
    }
    parts(e, &mut |x| calls(x, out));
}
fn declared(s: &Stmt, f: &mut dyn FnMut(usize)) {
    declares(s).for_each(&mut *f);
    blocks(s).into_iter().for_each(|b| b.iter().for_each(|s| declared(s, f)));
}
/// Can the statement go on somewhere else than at the next one? `inner`: in a loop of its own
fn leaves(s: &Stmt, inner: bool) -> bool {
    fn expr(e: &Expr) -> bool {
        let mut found = matches!(&e.k, EK::Match(m) if m.arms.iter().any(|a| a.body.iter().any(|s| leaves(s, false))));
        parts(e, &mut |x| found = found || expr(x));
        found
    }
    match &s.k {
        SK::Return(_) => true,
        SK::Break | SK::Continue => !inner,
        k => {
            let inner = inner || matches!(k, SK::While(..) | SK::For(..) | SK::Each(..));
            exprs(s).iter().any(|e| expr(e.0)) || blocks(s).into_iter().any(|b| b.iter().any(|s| leaves(s, inner)))
        }
    }
}
fn wrap(b: &mut Vec<Stmt>, at: &HashMap<(usize, usize), usize>, locals: &mut Vec<Ty>) {
    let place = b.as_ptr() as usize;
    let mut out = vec![];
    let mut all = std::mem::take(b).into_iter().enumerate();
    while let Some((i, mut s)) = all.next() {
        if let Some(j) = at.get(&(place, i)) {
            let sp = s.sp;
            let mut part = vec![s];
            part.extend(all.by_ref().take(j - i).map(|s| s.1));
            locals.push(Ty::Int);
            out.push(Stmt { k: SK::For(PART.into(), sp, ex(EK::Int(0), sp, Ty::Int), ex(EK::Int(1), sp, Ty::Int), part, locals.len() - 1), sp });
            continue;
        }
        match &mut s.k {
            SK::While(_, x) | SK::For(.., x, _) | SK::Each(.., x, _) => wrap(x, at, locals),
            SK::If(_, x, y) => {
                wrap(x, at, locals);
                wrap(y, at, locals);
            }
            SK::Match(m) => m.arms.iter_mut().for_each(|a| wrap(&mut a.body, at, locals)),
            _ => {}
        }
        out.push(s);
    }
    *b = out;
}
