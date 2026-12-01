//! Nomes/apelidos DOCUMENTADOS de suspeitos do Zodiaco contra o Z13.
//! Entrada (suspects.txt), blocos:
//!   P: nome do suspeito
//!   F: variantes do 1o nome      M: variantes do nome do meio      L: variantes do sobrenome
//!   N: apelidos (sozinhos ou com sobrenome)      X: aliases/handles completos (usados como estao, sem espacos)
//! Formas geradas: todas as ordens de subconjuntos de {F, M, L} (com iniciais), N, N+L, L+N, N+M, X.
//! Testes: ESTRITO (substituicao simples, formato exato do Z13), FROUXO (homofonico, so repeticoes),
//!         FROUXO com 1 erro (simbolo errado / letra omitida (14) / simbolo extra (12)).
//! Acaso: as mesmas formas contra padroes sorteados com a estrutura do Z13 (permutacao das posicoes).
//! Isto testa encaixe de letras; encaixar NAO e evidencia de culpa (muitos nomes encaixam por acaso).
use std::collections::HashSet;
use std::env;
use std::fs;

const Z13: &[u8] = b"AENz0K0M0[NAM";

fn canon(s: &[u8]) -> Vec<u8> {
    let mut m: Vec<u8> = Vec::new();
    s.iter().map(|&c| match m.iter().position(|&x| x == c) { Some(p) => p as u8, None => { m.push(c); (m.len() - 1) as u8 } }).collect()
}
fn loose(s: &[u8], pat: &[u8]) -> bool {
    s.len() == pat.len() && (0..pat.len()).all(|i| (i + 1..pat.len()).all(|j| pat[i] != pat[j] || s[i] == s[j]))
}
fn subst1(s: &[u8], pat: &[u8]) -> bool {
    // <=1 simbolo errado: existe posicao k tal que, ignorando k, o frouxo vale
    if s.len() != pat.len() { return false; }
    let n = pat.len();
    (0..n).any(|k| (0..n).all(|i| (i + 1..n).all(|j| i == k || j == k || pat[i] != pat[j] || s[i] == s[j])))
}
fn omit1(s: &[u8], pat: &[u8]) -> bool { s.len() == pat.len() + 1 && (0..s.len()).any(|k| { let mut t = s.to_vec(); t.remove(k); loose(&t, pat) }) }
fn extra1(s: &[u8], pat: &[u8]) -> bool {
    s.len() + 1 == pat.len() && (0..pat.len()).any(|k| { let mut p = pat.to_vec(); p.remove(k); loose(s, &p) })
}

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E3779B97F4A7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58476D1CE4E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D049BB133111EB);
        z ^ (z >> 31)
    }
}

struct P { name: String, f: Vec<String>, m: Vec<String>, l: Vec<String>, n: Vec<String>, x: Vec<String> }

fn forms(p: &P, n: usize) -> HashSet<String> {
    let ini = |v: &Vec<String>| -> Vec<String> {
        let mut o = v.clone();
        for w in v { o.push(w[..1].to_string()); }
        o.sort(); o.dedup(); o
    };
    let (f, m, l) = (ini(&p.f), ini(&p.m), p.l.clone());
    let mut out = HashSet::new();
    let groups: Vec<Vec<String>> = vec![f.clone(), m.clone(), l.clone()];
    // subconjuntos ordenados de {F, M, L}, cada um com uma variante
    let orders: Vec<Vec<usize>> = vec![vec![0], vec![1], vec![2], vec![0, 2], vec![2, 0], vec![0, 1], vec![1, 0], vec![1, 2], vec![2, 1],
        vec![0, 1, 2], vec![0, 2, 1], vec![1, 0, 2], vec![1, 2, 0], vec![2, 0, 1], vec![2, 1, 0]];
    for ord in orders.iter() {
        let mut acc: Vec<String> = vec![String::new()];
        for &g in ord { acc = acc.iter().flat_map(|a| groups[g].iter().filter(|w| !w.is_empty()).map(move |w| format!("{a}{w}"))).collect(); }
        out.extend(acc);
    }
    for nk in p.n.iter() {
        out.insert(nk.clone());
        for w in l.iter().chain(m.iter()).chain(f.iter()) { out.insert(format!("{nk}{w}")); out.insert(format!("{w}{nk}")); }
    }
    out.extend(p.x.iter().cloned());
    out.into_iter().filter(|s| (n - 1..=n + 1).contains(&s.len())).collect()
}

fn main() {
    let a: Vec<String> = env::args().collect();
    let txt = fs::read_to_string(&a[1]).unwrap();
    let mut ps: Vec<P> = Vec::new();
    for line in txt.lines() {
        let line = line.trim();
        if line.is_empty() || line.starts_with('#') { continue; }
        let (k, v) = line.split_once(':').unwrap();
        let toks: Vec<String> = v.split_whitespace().map(|t| t.chars().filter(|c| c.is_ascii_alphabetic()).collect::<String>().to_uppercase()).filter(|t| !t.is_empty()).collect();
        match k.trim() {
            "P" => ps.push(P { name: v.trim().to_string(), f: vec![], m: vec![], l: vec![], n: vec![], x: vec![] }),
            "F" => ps.last_mut().unwrap().f.extend(toks),
            "M" => ps.last_mut().unwrap().m.extend(toks),
            "L" => ps.last_mut().unwrap().l.extend(toks),
            "N" => ps.last_mut().unwrap().n.extend(toks),
            "X" => { let s: String = v.chars().filter(|c| c.is_ascii_alphabetic()).collect::<String>().to_uppercase(); ps.last_mut().unwrap().x.push(s) }
            _ => {}
        }
    }
    let zp: Vec<u8> = a.get(2).map(|s| s.as_bytes().to_vec()).unwrap_or(Z13.to_vec());
    let nz = zp.len();
    let real = canon(&zp);
    let mut rng = Rng(29);
    let pats: Vec<Vec<u8>> = (0..2000).map(|_| {
        let mut idx: Vec<usize> = (0..nz).collect();
        for i in (1..nz).rev() { let j = (rng.next() % (i as u64 + 1)) as usize; idx.swap(i, j); }
        let mut p = vec![0u8; nz];
        for i in 0..nz { p[idx[i]] = real[i]; }
        canon(&p)
    }).collect();
    let tests: [(&str, fn(&[u8], &[u8]) -> bool); 4] = [
        ("estrito", |s, p| s.len() == p.len() && canon(s) == p),
        ("frouxo", |s, p| loose(s, p)),
        ("1 erro", |s, p| subst1(s, p) || omit1(s, p) || extra1(s, p)),
        ("so 13", |s, _| s.len() == 13),
    ];
    println!("{:34} {:>6} {:>5} | {:>18} | {:>18} | {:>18}", "suspeito", "formas", "c/13", "estrito (acaso)", "frouxo (acaso)", "1 erro (acaso)");
    let mut tot = [0f64; 3];
    let mut totn = [0f64; 3];
    for p in ps.iter() {
        let fs: Vec<String> = { let mut v: Vec<String> = forms(p, nz).into_iter().collect(); v.sort(); v };
        let n13 = fs.iter().filter(|s| s.len() == nz).count();
        let mut cells = Vec::new();
        let mut hits = Vec::new();
        for (ti, (tn, t)) in tests.iter().take(3).enumerate() {
            let real_hits: Vec<&String> = fs.iter().filter(|s| t(s.as_bytes(), &real)).collect();
            let null: f64 = pats.iter().map(|q| fs.iter().filter(|s| t(s.as_bytes(), q)).count() as f64).sum::<f64>() / pats.len() as f64;
            tot[ti] += real_hits.len() as f64; totn[ti] += null;
            cells.push(format!("{:>3} ({:>7.3})", real_hits.len(), null));
            for h in real_hits { hits.push(format!("{tn}: {h}")); }
        }
        println!("{:34} {:>6} {:>5} | {:>18} | {:>18} | {:>18}", p.name, fs.len(), n13, cells[0], cells[1], cells[2]);
        for h in hits { println!("      -> {h}"); }
    }
    println!("\nTOTAL encaixes (acaso esperado): estrito {} ({:.2}), frouxo {} ({:.2}), 1 erro {} ({:.2})",
             tot[0], totn[0], tot[1], totn[1], tot[2], totn[2]);
}
