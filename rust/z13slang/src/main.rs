//! Z13 como "apelido sujo" (pre-registrado).
//! Familias: base B (giria = LDNOOBW + insultos dos anos 60, ou CONTROLE = palavras comuns sorteadas, mesmo tamanho)
//!           + afixos de apelido A.  F1 = 1 termo de B; F2 = 2 pedacos; F3 = 3 pedacos (sempre >= 1 de B). 13 letras.
//! Modelos: ESTRITO = substituicao simples (formato exato ABCDEFEGEHCAG: simbolos diferentes = letras diferentes);
//!          FROUXO  = homofonico (so as repeticoes).
//! Nulo: padroes sorteados com a mesma estrutura do Z13 (permutacao das posicoes: 1 trinca, 3 pares, 2 isolados).
//! Uso: z13slang <pasta slang/> [sorteios]
use std::collections::{HashMap, HashSet};
use std::env;
use std::fs;

const Z13: &[u8] = b"AENz0K0M0[NAM";

fn canon(s: &[u8]) -> [u8; 13] {
    let mut m: Vec<u8> = Vec::new();
    let mut out = [0u8; 13];
    for (i, &c) in s.iter().enumerate() {
        out[i] = match m.iter().position(|&x| x == c) { Some(p) => p as u8, None => { m.push(c); (m.len() - 1) as u8 } };
    }
    out
}
fn loose_fit(form: &[u8; 13], pat: &[u8; 13]) -> bool {
    // texto (forma canonica) respeita as igualdades do padrao
    for i in 0..13 { for j in i + 1..13 { if pat[i] == pat[j] && form[i] != form[j] { return false; } } }
    true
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
fn lines(p: &str) -> Vec<Vec<u8>> {
    fs::read_to_string(p).expect(p).lines().map(|l| l.trim().as_bytes().to_vec()).filter(|l| !l.is_empty()).collect()
}

fn family(base: &[Vec<u8>], aff: &[Vec<u8>], k: usize) -> HashSet<Vec<u8>> {
    let mut pieces: Vec<(&Vec<u8>, bool)> = base.iter().map(|w| (w, true)).collect();
    pieces.extend(aff.iter().map(|w| (w, false)));
    let mut out = HashSet::new();
    match k {
        1 => { for w in base { if w.len() == 13 { out.insert(w.clone()); } } }
        2 => {
            for (x, bx) in pieces.iter() { for (y, by) in pieces.iter() {
                if (*bx || *by) && x.len() + y.len() == 13 { out.insert([x.as_slice(), y].concat()); }
            } }
        }
        _ => {
            let mut by_len: HashMap<usize, Vec<(&Vec<u8>, bool)>> = HashMap::new();
            for &(w, b) in pieces.iter() { by_len.entry(w.len()).or_default().push((w, b)); }
            for (x, bx) in pieces.iter() { for (y, by) in pieces.iter() {
                let n = x.len() + y.len();
                if n >= 13 { continue; }
                if let Some(zs) = by_len.get(&(13 - n)) {
                    for (z, bz) in zs.iter() { if *bx || *by || *bz { out.insert([x.as_slice(), y, z].concat()); } }
                }
            } }
        }
    }
    out
}

fn main() {
    let a: Vec<String> = env::args().collect();
    let d = &a[1];
    let draws: usize = a.get(2).map(|x| x.parse().unwrap()).unwrap_or(2000);
    let slang = lines(&format!("{d}/slang.txt"));
    let ctrl = lines(&format!("{d}/control.txt"));
    let aff = lines(&format!("{d}/affix.txt"));
    // padrao opcional (leitura alternativa do Z13, 13 simbolos) como 3o argumento
    let zp: Vec<u8> = a.get(3).map(|s| s.as_bytes().to_vec()).unwrap_or(Z13.to_vec());
    assert_eq!(zp.len(), 13);
    let real = canon(&zp);
    let mut rng = Rng(23);
    let pats: Vec<[u8; 13]> = (0..draws).map(|_| {
        let mut idx: Vec<usize> = (0..13).collect();
        for i in (1..13).rev() { let j = (rng.next() % (i as u64 + 1)) as usize; idx.swap(i, j); }
        let mut p = [0u8; 13];
        for i in 0..13 { p[idx[i]] = real[i]; }
        canon(&p)
    }).collect();

    println!("{:9} {:4} {:>9} | {:>7} {:>9} {:>7} | {:>7} {:>9} {:>7}", "base", "fam", "frases", "estrito", "acaso", "p", "frouxo", "acaso", "p");
    let mut strict_hits: Vec<(String, String)> = Vec::new();
    for (bname, base) in [("giria", &slang), ("controle", &ctrl)] {
        for k in 1..=3 {
            let fam = family(base, &aff, k);
            let mut forms: HashMap<[u8; 13], u64> = HashMap::new();
            for s in fam.iter() { *forms.entry(canon(s)).or_insert(0) += 1; }
            let strict = |p: &[u8; 13]| *forms.get(p).unwrap_or(&0);
            let loose = |p: &[u8; 13]| forms.iter().filter(|(f, _)| loose_fit(f, p)).map(|(_, c)| *c).sum::<u64>();
            let (rs, rl) = (strict(&real), loose(&real));
            let ns: Vec<u64> = pats.iter().map(|p| strict(p)).collect();
            let nl: Vec<u64> = pats.iter().take(300).map(|p| loose(p)).collect();
            let mean = |v: &[u64]| v.iter().sum::<u64>() as f64 / v.len() as f64;
            let pv = |v: &[u64], r: u64| v.iter().filter(|&&x| x >= r).count() as f64 / v.len() as f64;
            println!("{:9} F{:<3} {:>9} | {:>7} {:>9.2} {:>7.3} | {:>7} {:>9.1} {:>7.3}", bname, k, fam.len(),
                     rs, mean(&ns), pv(&ns, rs), rl, mean(&nl), pv(&nl, rl));
            let mut hits: Vec<&Vec<u8>> = fam.iter().filter(|s| canon(s) == real).collect();
            hits.sort();
            for h in hits { strict_hits.push((format!("{bname} F{k}"), String::from_utf8_lossy(h).into_owned())); }
        }
    }
    println!("\nencaixes no modelo ESTRITO (formato exato do Z13):");
    for (f, s) in strict_hits.iter() { println!("  [{f}] {s}"); }
}
