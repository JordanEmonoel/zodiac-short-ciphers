//! Sensibilidade a transcricao (PRE-REGISTRADO). Recalcula as conclusoes principais para cada leitura alternativa
//! documentada (repositorio winchxyz/zodiac-z13-z32, data/ciphers/*.json) e para TODOS os erros de leitura unicos:
//!   fusao  = dois simbolos diferentes que seriam o mesmo desenho;
//!   separacao = uma ocorrencia de um simbolo repetido que seria outro desenho.
//! Metricas Z13: (1) distintos e perfil; (2) anomalia = fracao das janelas do Z408/Z340 com <= tantos distintos;
//!   (3) tamanho da chave: P(K<=40) e BF pequena(26-40)/estilo Zodiaco(50-65), modelos normal e preguicoso;
//!   (4) taxa de encaixe por acaso em trechos reais de ingles: estrito (isomorfo exato) e frouxo (so repeticoes).
//! Metricas Z32: (1) distintos e pares iguais; (2) bits das repeticoes = -log2(fracao de trechos de ingles que respeitam as
//!   igualdades); (3) P(K>=45); (4) quantos dos 371 candidatos de radianos ainda encaixam; (5) unicidade d*log2(26)/3.2.
//! Uso: transcr <corpus.txt> <ciphers.txt> <z32_radianos.txt> <amostras_por_K>
use std::collections::HashMap;
use std::env;
use std::fs;
use std::sync::Arc;

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E3779B97F4A7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58476D1CE4E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D049BB133111EB);
        z ^ (z >> 31)
    }
    fn f(&mut self) -> f64 { (self.next() >> 11) as f64 / (1u64 << 53) as f64 }
    fn below(&mut self, n: usize) -> usize { (self.next() % n as u64) as usize }
}

fn canon(s: &[u16]) -> Vec<u8> {
    let mut m: Vec<u16> = Vec::new();
    s.iter().map(|&c| match m.iter().position(|&x| x == c) { Some(p) => p as u8, None => { m.push(c); (m.len() - 1) as u8 } }).collect()
}
fn profile(s: &[u16]) -> Vec<u8> {
    let c = canon(s);
    let k = *c.iter().max().unwrap() as usize + 1;
    let mut v = vec![0u8; k];
    for &x in c.iter() { v[x as usize] += 1; }
    v.sort_unstable_by(|a, b| b.cmp(a));
    v
}
fn pairs(p: &[u8]) -> Vec<(usize, usize)> {
    let mut v = Vec::new();
    for i in 0..p.len() { for j in i + 1..p.len() { if p[i] == p[j] { v.push((i, j)); } } }
    v
}
fn freq_alloc(n: usize, freq: &[f64; 26]) -> [usize; 26] {
    let mut k = [1usize; 26];
    for _ in 26..n {
        let b = (0..26).max_by(|&a, &b| (freq[a] / k[a] as f64).partial_cmp(&(freq[b] / k[b] as f64)).unwrap()).unwrap();
        k[b] += 1;
    }
    k
}

/// variantes de erro unico: (rotulo, sequencia). Novos simbolos recebem codigos 200+.
fn single_errors(s: &[u16]) -> Vec<(String, Vec<u16>)> {
    let mut out = Vec::new();
    let mut distinct: Vec<u16> = Vec::new();
    for &c in s { if !distinct.contains(&c) { distinct.push(c); } }
    for i in 0..distinct.len() { for j in i + 1..distinct.len() {
        let (a, b) = (distinct[i], distinct[j]);
        let v: Vec<u16> = s.iter().map(|&c| if c == b { a } else { c }).collect();
        out.push((format!("fusao {}={}", a as u8 as char, b as u8 as char), v));
    } }
    for (pos, &c) in s.iter().enumerate() {
        if s.iter().filter(|&&x| x == c).count() > 1 {
            let mut v = s.to_vec(); v[pos] = 200;
            out.push((format!("separa pos {pos} ({})", c as u8 as char), v));
        }
    }
    out
}

type Lik = Vec<Vec<HashMap<Vec<u8>, u64>>>; // [modelo][ki] -> perfil -> contagem (chaves: perfis de 12, 13 e 32 juntos)

fn post_stats(lk: &Lik, mi: usize, ks: &[usize], prof: &[u8], ntot: f64) -> (f64, f64, f64, f64) {
    let l: Vec<f64> = (0..ks.len()).map(|ki| *lk[mi][ki].get(prof).unwrap_or(&0) as f64 / ntot).collect();
    let z: f64 = l.iter().sum();
    if z == 0.0 { return (f64::NAN, f64::NAN, f64::NAN, f64::NAN); }
    let ps = |a: usize, b: usize| ks.iter().zip(l.iter()).filter(|(&k, _)| k >= a && k <= b).map(|(_, x)| x).sum::<f64>() / z;
    let ml = |a: usize, b: usize| { let v: Vec<f64> = ks.iter().zip(l.iter()).filter(|(&k, _)| k >= a && k <= b).map(|(_, x)| *x).collect(); v.iter().sum::<f64>() / v.len() as f64 };
    let mut acc = 0.0; let mut med = 0.0;
    for (ki, x) in l.iter().enumerate() { let prev = acc; acc += x / z; if prev < 0.5 && acc >= 0.5 { med = ks[ki] as f64; } }
    (ps(26, 40), ml(26, 40) / ml(50, 65), ps(45, 90), med)
}

fn main() {
    let a: Vec<String> = env::args().collect();
    let corpus: Vec<u8> = fs::read(&a[1]).unwrap().into_iter().filter(|c| c.is_ascii_uppercase()).map(|c| c - b'A').collect();
    let cl: Vec<Vec<u16>> = fs::read_to_string(&a[2]).unwrap().lines().map(|l| l.bytes().map(|b| b as u16).collect()).collect();
    let rad: Vec<Vec<u8>> = fs::read_to_string(&a[3]).unwrap().lines().map(|l| l.trim().as_bytes().to_vec()).filter(|l| l.len() == 32).collect();
    let samples: usize = a[4].parse().unwrap();
    let (z408, z340) = (cl[0].clone(), cl[1].clone());
    let mut freq = [0f64; 26];
    for &c in corpus.iter() { freq[c as usize] += 1.0; }
    let u = |s: &str| -> Vec<u16> { s.bytes().map(|b| b as u16).collect() };

    // ---------- simulacao: verossimilhanca dos perfis por K ----------
    let ks: Vec<usize> = (26..=90).collect();
    let corpus = Arc::new(corpus);
    let nth = 12usize;
    let mut lk: Lik = vec![vec![HashMap::new(); ks.len()]; 2];
    for lazy in [false, true] {
        let mut hs = Vec::new();
        for t in 0..nth {
            let (corpus, ks) = (corpus.clone(), ks.clone());
            hs.push(std::thread::spawn(move || {
                let mut r = Rng(5000 + t as u64 * 104729 + lazy as u64 * 17);
                let mut out: Vec<HashMap<Vec<u8>, u64>> = vec![HashMap::new(); ks.len()];
                for (ki, &k) in ks.iter().enumerate() {
                    let al = freq_alloc(k, &freq);
                    let mut sym: Vec<Vec<u16>> = Vec::with_capacity(26);
                    let mut s = 0u16;
                    for l in 0..26 { sym.push((s..s + al[l] as u16).collect()); s += al[l] as u16; }
                    for _ in 0..samples / nth {
                        let c = 0.3 + 0.65 * r.f();
                        let stick = if lazy && r.f() < 0.5 { 0.5 + 0.5 * r.f() } else { 0.0 };
                        let start = r.below(corpus.len() - 40);
                        let mut st: [i32; 26] = [-1; 26];
                        let mut ct = Vec::with_capacity(32);
                        for i in 0..32 {
                            let l = corpus[start + i] as usize;
                            let h = &sym[l];
                            let q = if st[l] < 0 { r.below(h.len()) } else {
                                let q0 = st[l] as usize;
                                if r.f() < stick { q0 } else if r.f() < c { (q0 + 1) % h.len() } else { r.below(h.len()) }
                            };
                            st[l] = q as i32;
                            ct.push(h[q]);
                        }
                        for n in [12usize, 13, 32] { *out[ki].entry(profile(&ct[..n])).or_insert(0) += 1; }
                    }
                }
                out
            }));
        }
        for h in hs { let o = h.join().unwrap(); for ki in 0..ks.len() { for (p, c) in o[ki].iter() { *lk[lazy as usize][ki].entry(p.clone()).or_insert(0) += c; } } }
    }
    let ntot = (samples / nth * nth) as f64;

    // ---------- metricas ----------
    let window_frac = |n: usize, d: usize| -> f64 {
        let mut tot = 0.0; let mut le = 0.0;
        for s in [&z408, &z340] { for i in 0..=s.len() - n { tot += 1.0; if profile(&s[i..i + n]).len() <= d { le += 1.0; } } }
        le / tot
    };
    let corpus_rates = |p: &[u16]| -> (f64, f64) {
        let n = p.len();
        let cp = canon(p);
        let pr = pairs(&cp);
        let (mut st, mut lo) = (0u64, 0u64);
        let w = corpus.len() - n;
        for i in 0..w {
            let s = &corpus[i..i + n];
            if pr.iter().all(|&(x, y)| s[x] == s[y]) {
                lo += 1;
                let sc: Vec<u16> = s.iter().map(|&c| c as u16).collect();
                if canon(&sc) == cp { st += 1; }
            }
        }
        (st as f64 / w as f64, lo as f64 / w as f64)
    };
    let inv = |x: f64| if x > 0.0 { format!("1 em {:.0}", 1.0 / x) } else { "0 encontrados".to_string() };

    let z13_row = |name: &str, p: &[u16], full: bool| {
        let pf = profile(p);
        let wf = window_frac(p.len(), pf.len());
        let (sm, bf, _, _) = post_stats(&lk, 0, &ks, &pf, ntot);
        let (_, bfl, _, _) = post_stats(&lk, 1, &ks, &pf, ntot);
        if full {
            let (st, lo) = corpus_rates(p);
            println!("{:30} {:>2} {:>3} {:>9.4} | {:>7.3} {:>8.1} {:>8.1} | {:>16} {:>14}", name, p.len(), pf.len(), wf, sm, bf, bfl, inv(st), inv(lo));
        } else {
            println!("{:30} {:>2} {:>3} {:>9.4} | {:>7.3} {:>8.1} {:>8.1}", name, p.len(), pf.len(), wf, sm, bf, bfl);
        }
    };
    let hdr13 = || println!("{:30} {:>2} {:>3} {:>9} | {:>7} {:>8} {:>8} | {:>16} {:>14}", "leitura", "n", "d", "janelas<=", "P(K<=40)", "BF norm", "BF preg", "acaso estrito", "acaso frouxo");

    println!("=== Z13: leituras documentadas ===");
    hdr13();
    let z13v = [
        ("canonica AENz0K0M0[NAM", "AENz0K0M0[NAM"),
        ("[ = t do Z408/Z340 (media)", "AENz0K0M0tNAM"),
        ("circulos diferentes (baixa)", "AENz0K{M}[NAM"),
        ("so o 2o circulo diferente", "AENz0K{M0[NAM"),
        ("so o 3o circulo diferente", "AENz0K0M}[NAM"),
        ("so o 1o circulo diferente", "AENz{K0M0[NAM"),
        ("mira = nulo, 12 simb. (baixa)", "AEN0K0M0[NAM"),
        ("lida de tras p/ frente (baixa)", "MAN[0M0K0zNEA"),
    ];
    for (nm, s) in z13v.iter() { z13_row(nm, &u(s), true); }

    println!("\n=== Z13: todos os erros de leitura unicos (fusoes e separacoes) ===");
    hdr13();
    let z13 = u("AENz0K0M0[NAM");
    for (nm, v) in single_errors(&z13) { z13_row(&nm, &v, true); }

    println!("\n=== Z32: leituras documentadas ===");
    let z32 = u("C9J|#Ok[AMf8?ORTGX6FDVj%HCELzPW9");
    println!("{:34} {:>3} {:>5} {:>8} {:>9} {:>8} {:>7} {:>9} {:>6}", "leitura", "d", "pares", "bits rep", "P(K>=45)", "K mediana", "radianos", "unicidade", "U>32?");
    let z32_row = |name: &str, p: &[u16]| {
        let pf = profile(p);
        let cp = canon(p);
        let pr = pairs(&cp);
        let (_, lo) = corpus_rates(p);
        let bits = if lo > 0.0 { -lo.log2() } else { f64::INFINITY };
        let (_, _, pk45, med) = post_stats(&lk, 0, &ks, &pf, ntot);
        let radok = rad.iter().filter(|s| pr.iter().all(|&(x, y)| s[x] == s[y])).count();
        let un = pf.len() as f64 * 26f64.log2() / 3.2;
        println!("{:34} {:>3} {:>5} {:>8.1} {:>9.3} {:>8.0} {:>7}/371 {:>9.1} {:>6}", name, pf.len(), pr.len(), bits, pk45, med, radok, un, if un > 32.0 { "sim" } else { "NAO" });
    };
    z32_row("canonica", &z32);
    z32_row("| = I serifado (baixa)", &u("C9JI#Ok[AMf8?ORTGX6FDVj%HCELzPW9"));
    z32_row("[ = t (media)", &u("C9J|#OktAMf8?ORTGX6FDVj%HCELzPW9"));
    z32_row("j = tau separado (baixa)", &u("C9J|#Ok[AMf8?ORTGX6FDV$%HCELzPW9"));
    z32_row("triangulos iguais (baixa)", &u("C9J|#Ok[AMf9?ORTGX6FDVj%HCELzPW9"));

    println!("\n=== Z32: separacoes (cada repeticao lida como 2 desenhos) ===");
    let errs = single_errors(&z32);
    for (nm, v) in errs.iter().filter(|(n, _)| n.starts_with("separa")) { z32_row(nm, v); }
    println!("\n=== Z32: fusoes (406 pares de simbolos lidos como o mesmo) - resumo ===");
    let mut bits_v: Vec<f64> = Vec::new();
    let mut pk_v: Vec<f64> = Vec::new();
    let mut un_ok = 0;
    let mut worst: Vec<(f64, String)> = Vec::new();
    for (nm, v) in errs.iter().filter(|(n, _)| n.starts_with("fusao")) {
        let pf = profile(v);
        let (_, lo) = corpus_rates(v);
        let bits = if lo > 0.0 { -lo.log2() } else { 40.0 };
        let (_, _, pk45, _) = post_stats(&lk, 0, &ks, &pf, ntot);
        bits_v.push(bits); pk_v.push(pk45);
        if pf.len() as f64 * 26f64.log2() / 3.2 > 32.0 { un_ok += 1; }
        worst.push((bits, nm.clone()));
    }
    bits_v.sort_by(|a, b| a.partial_cmp(b).unwrap());
    pk_v.sort_by(|a, b| a.partial_cmp(b).unwrap());
    worst.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap());
    let q = |v: &Vec<f64>, x: f64| v[((v.len() - 1) as f64 * x) as usize];
    println!("bits das repeticoes: min {:.1}, mediana {:.1}, max {:.1}", q(&bits_v, 0.0), q(&bits_v, 0.5), q(&bits_v, 1.0));
    println!("P(K>=45): min {:.3}, mediana {:.3}", q(&pk_v, 0.0), q(&pk_v, 0.5));
    println!("unicidade continua > 32 em {un_ok}/406");
    println!("fusoes que mais informam: {}", worst.iter().take(5).map(|(b, n)| format!("{n} ({b:.1} bits)")).collect::<Vec<_>>().join("; "));
}
