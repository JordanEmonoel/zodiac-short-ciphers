//! Tamanho da chave (quantos simbolos diferentes a chave tem) a partir das repeticoes. PRE-REGISTRADO:
//!  Parte 1: estimadores classicos de Good-Turing / Chao1 (cobertura, Chao1, Chao1 corrigido) no Z13 e no Z32.
//!  Parte 2: calibracao - os mesmos estimadores em todas as janelas de 13 e 32 do Z408 (chave real 54) e Z340 (63).
//!  Parte 3 (teste principal): verossimilhanca de K = 26..90. Para cada K, cifra trechos reais de ingles com
//!    homofonica de K simbolos (alocacao D'Hondt pela frequencia das letras; rodizio c ~ U(0.3,0.95)),
//!    modelos "normal" e "preguicoso" (50% das chaves repetem o mesmo homofono com prob. 0.5-1).
//!    Estatistica: P(perfil de tamanhos de classe == observado | K). Prior uniforme em K.
//!    Reporta: mediana, intervalo de 90%, P(K <= 40), P(50 <= K <= 65), fator de Bayes pequena(26-40)/estilo Zodiaco(50-65).
//!  K = 26 = substituicao simples (1 simbolo por letra).
//! Uso: goodturing <corpus.txt> <ciphers.txt> <amostras_por_K>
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

fn profile(s: &[u16]) -> Vec<usize> {
    let mut m: Vec<(u16, usize)> = Vec::new();
    for &c in s { match m.iter_mut().find(|x| x.0 == c) { Some(x) => x.1 += 1, None => m.push((c, 1)) } }
    let mut v: Vec<usize> = m.into_iter().map(|x| x.1).collect();
    v.sort_unstable_by(|a, b| b.cmp(a));
    v
}
/// (n, d, f1, f2, cobertura, chao1, chao1 corrigido)
fn gt(s: &[u16]) -> (usize, usize, usize, usize, f64, f64, f64) {
    let p = profile(s);
    let (n, d) = (s.len(), p.len());
    let f1 = p.iter().filter(|&&x| x == 1).count();
    let f2 = p.iter().filter(|&&x| x == 2).count();
    let cov = 1.0 - f1 as f64 / n as f64;
    let chao = if f2 > 0 { d as f64 + (f1 * f1) as f64 / (2.0 * f2 as f64) } else { d as f64 + (f1 * f1.saturating_sub(1)) as f64 / 2.0 };
    let chaobc = d as f64 + (f1 * f1.saturating_sub(1)) as f64 / (2.0 * (f2 + 1) as f64);
    (n, d, f1, f2, cov, chao, chaobc)
}

fn freq_alloc(n: usize, freq: &[f64; 26]) -> [usize; 26] {
    let mut k = [1usize; 26];
    for _ in 26..n {
        let b = (0..26).max_by(|&a, &b| (freq[a] / k[a] as f64).partial_cmp(&(freq[b] / k[b] as f64)).unwrap()).unwrap();
        k[b] += 1;
    }
    k
}

fn quant(v: &mut Vec<f64>, q: f64) -> f64 { v.sort_by(|a, b| a.partial_cmp(b).unwrap()); v[((v.len() - 1) as f64 * q) as usize] }

fn main() {
    let a: Vec<String> = env::args().collect();
    let corpus: Vec<u8> = fs::read(&a[1]).unwrap().into_iter().filter(|c| c.is_ascii_uppercase()).map(|c| c - b'A').collect();
    let cl: Vec<Vec<u16>> = fs::read_to_string(&a[2]).unwrap().lines().map(|l| l.bytes().map(|b| b as u16).collect()).collect();
    let samples: usize = a[3].parse().unwrap();
    let (z408, z340, z13, z32) = (&cl[0], &cl[1], &cl[2], &cl[3]);
    let mut freq = [0f64; 26];
    for &c in corpus.iter() { freq[c as usize] += 1.0; }

    println!("=== Parte 1: estimadores de Good-Turing / Chao1 ===");
    println!("{:6} {:>3} {:>3} {:>3} {:>3} {:>10} {:>7} {:>15}  {}", "cifra", "n", "d", "f1", "f2", "cobertura", "Chao1", "Chao1 corrigido", "perfil");
    for (nm, s) in [("Z13", z13), ("Z32", z32), ("Z408", z408), ("Z340", z340)] {
        let (n, d, f1, f2, cov, c, cb) = gt(s);
        let p = profile(s);
        let ps = if p.len() <= 12 { format!("{:?}", p) } else { format!("maior classe {}", p[0]) };
        println!("{:6} {:>3} {:>3} {:>3} {:>3} {:>10.2} {:>7.1} {:>15.1}  {}", nm, n, d, f1, f2, cov, c, cb, ps);
    }

    println!("\n=== Parte 2: calibracao em janelas das cifras resolvidas (chave real: Z408 54, Z340 63) ===");
    println!("{:6} {:>3} {:>8} | {:>26} | {:>26} | {:>12}", "cifra", "n", "janelas", "Chao1 corrigido p5/p50/p95", "distintos p5/p50/p95", "Chao1c >= 26");
    for (nm, s) in [("Z408", z408), ("Z340", z340)] {
        for n in [13usize, 32] {
            let mut ch: Vec<f64> = Vec::new();
            let mut dd: Vec<f64> = Vec::new();
            for i in 0..=s.len() - n { let g = gt(&s[i..i + n]); ch.push(g.6); dd.push(g.1 as f64); }
            let ge = ch.iter().filter(|&&x| x >= 26.0).count() as f64 / ch.len() as f64;
            let (c5, c50, c95) = (quant(&mut ch, 0.05), quant(&mut ch, 0.5), quant(&mut ch, 0.95));
            let (d5, d50, d95) = (quant(&mut dd, 0.05), quant(&mut dd, 0.5), quant(&mut dd, 0.95));
            println!("{:6} {:>3} {:>8} | {:>8.1} {:>8.1} {:>8.1} | {:>8.0} {:>8.0} {:>8.0} | {:>11.0}%", nm, n, ch.len(), c5, c50, c95, d5, d50, d95, 100.0 * ge);
        }
    }

    println!("\n=== Parte 3: verossimilhanca do tamanho da chave K (homofonica, {} amostras por K) ===", samples);
    let ks: Vec<usize> = (26..=90).collect();
    let p13 = profile(z13);
    let p32 = profile(z32);
    let corpus = Arc::new(corpus);
    let nth = 12usize;
    // res[modelo][k] = (perfil Z13, d Z13, perfil Z32, d Z32)
    let mut res = vec![vec![[0u64; 4]; ks.len()]; 2];
    for lazy in [false, true] {
        let mut hs = Vec::new();
        for t in 0..nth {
            let (corpus, ks, p13, p32) = (corpus.clone(), ks.clone(), p13.clone(), p32.clone());
            hs.push(std::thread::spawn(move || {
                let mut r = Rng(1000 + t as u64 * 7919 + lazy as u64 * 31);
                let mut out = vec![[0u64; 4]; ks.len()];
                let per = samples / nth;
                for (ki, &k) in ks.iter().enumerate() {
                    let al = freq_alloc(k, &freq);
                    let mut sym: Vec<Vec<u16>> = Vec::with_capacity(26);
                    let mut s = 0u16;
                    for l in 0..26 { sym.push((s..s + al[l] as u16).collect()); s += al[l] as u16; }
                    for _ in 0..per {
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
                        let a13 = profile(&ct[..13]);
                        if a13.len() == p13.len() { out[ki][1] += 1; if a13 == p13 { out[ki][0] += 1; } }
                        let a32 = profile(&ct);
                        if a32.len() == p32.len() { out[ki][3] += 1; if a32 == p32 { out[ki][2] += 1; } }
                    }
                }
                out
            }));
        }
        for h in hs { let o = h.join().unwrap(); for ki in 0..ks.len() { for j in 0..4 { res[lazy as usize][ki][j] += o[ki][j]; } } }
    }
    let ntot = (samples / nth * nth) as f64;
    for (mi, mn) in ["normal", "preguicoso"].iter().enumerate() {
        println!("\n--- modelo {mn} ---");
        println!("{:>3} | {:>12} {:>12} | {:>12} {:>12}", "K", "Z13 perfil", "Z13 d=8", "Z32 perfil", "Z32 d=29");
        for (ki, &k) in ks.iter().enumerate() {
            if k % 6 == 2 || k == 26 || k == 54 || k == 63 {
                let r = res[mi][ki];
                println!("{:>3} | {:>12.2e} {:>12.2e} | {:>12.2e} {:>12.2e}", k, r[0] as f64 / ntot, r[1] as f64 / ntot, r[2] as f64 / ntot, r[3] as f64 / ntot);
            }
        }
        for (ci, cn) in [(0usize, "Z13"), (2, "Z32")] {
            let l: Vec<f64> = ks.iter().enumerate().map(|(ki, _)| res[mi][ki][ci] as f64 / ntot).collect();
            let z: f64 = l.iter().sum();
            let post: Vec<f64> = l.iter().map(|x| x / z).collect();
            let mut acc = 0.0;
            let (mut lo, mut med, mut hi) = (0, 0, 0);
            for (ki, &p) in post.iter().enumerate() {
                let prev = acc;
                acc += p;
                if prev < 0.05 && acc >= 0.05 { lo = ks[ki]; }
                if prev < 0.5 && acc >= 0.5 { med = ks[ki]; }
                if prev < 0.95 && acc >= 0.95 { hi = ks[ki]; }
            }
            let mode = ks[(0..ks.len()).max_by(|&a, &b| l[a].partial_cmp(&l[b]).unwrap()).unwrap()];
            let ps = |a: usize, b: usize| ks.iter().zip(post.iter()).filter(|(&k, _)| k >= a && k <= b).map(|(_, p)| p).sum::<f64>();
            let ml = |a: usize, b: usize| {
                let v: Vec<f64> = ks.iter().zip(l.iter()).filter(|(&k, _)| k >= a && k <= b).map(|(_, x)| *x).collect();
                v.iter().sum::<f64>() / v.len() as f64
            };
            println!("{cn}: K mais provavel {mode}, mediana {med}, 90% em [{lo}, {hi}]; P(K=26 simples) {:.3}, P(K<=40) {:.3}, P(50-65) {:.3}; BF pequena(26-40)/estilo Zodiaco(50-65) = {:.1}",
                     ps(26, 26), ps(26, 40), ps(50, 65), ml(26, 40) / ml(50, 65));
        }
    }
}
