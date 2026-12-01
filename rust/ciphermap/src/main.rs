//! Mapa "tipo de cifra x Z13/Z32".
//! Para cada familia de cifra conhecida por um amador americano em 1969-70, cifra trechos reais de ingles
//! (13 e 32 simbolos) e mede com que frequencia o resultado tem a "cara" das cifras reais:
//!   Z13: P(<= 8 distintos), P(mesmos tamanhos de classe {3,2,2,2,1,1,1,1}), P(isomorfo EXATO do Z13)
//!   Z32: P(>= 29 distintos), P(mesmos tamanhos de classe {2,2,2,1x26})
//! (isomorfo = padrao de igualdades; simbolos concretos nao importam).
//! O padrao de igualdades nao muda se a saida for trocada por desenhos via tabela fixa, entao
//! cifras de letras sao simuladas em letras.
//! Uso: ciphermap <corpus.txt> <amostras_13> <amostras_32>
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
    fn perm(&mut self, n: usize) -> Vec<usize> {
        let mut v: Vec<usize> = (0..n).collect();
        for i in (1..n).rev() { let j = self.below(i + 1); v.swap(i, j); }
        v
    }
}

fn canon(s: &[u16]) -> Vec<u8> {
    let mut m: Vec<u16> = Vec::new();
    s.iter().map(|&c| match m.iter().position(|&x| x == c) { Some(p) => p as u8, None => { m.push(c); (m.len() - 1) as u8 } }).collect()
}
fn class_sizes(s: &[u16]) -> Vec<usize> {
    let c = canon(s);
    let k = *c.iter().max().unwrap() as usize + 1;
    let mut v = vec![0usize; k];
    for &x in c.iter() { v[x as usize] += 1; }
    v.sort_unstable_by(|a, b| b.cmp(a));
    v
}

#[derive(Clone, Copy, Debug)]
enum Fam {
    Simple, Vig(usize), Playfair, Columnar, RailFence, Bifid, Polybius,
    Homo { nmin: usize, nmax: usize, lazy: bool }, SimpleNulls, MultiGlyph(usize),
}

/// letras do corpus a partir de uma posicao aleatoria (mensagem de n simbolos de saida)
fn plain(c: &[u8], n: usize, r: &mut Rng) -> Vec<u8> { let i = r.below(c.len() - n - 64); c[i..i + n + 64].iter().map(|x| x - b'A').collect() }

fn freq_alloc(n: usize, freq: &[f64; 26]) -> [usize; 26] {
    let mut k = [1usize; 26];
    for _ in 26..n {
        let b = (0..26).max_by(|&a, &b| (freq[a] / k[a] as f64).partial_cmp(&(freq[b] / k[b] as f64)).unwrap()).unwrap();
        k[b] += 1;
    }
    k
}

fn encipher(f: Fam, p: &[u8], n: usize, freq: &[f64; 26], r: &mut Rng) -> Vec<u16> {
    match f {
        Fam::Simple => { let k = r.perm(26); p[..n].iter().map(|&x| k[x as usize] as u16).collect() }
        Fam::Vig(per) => { let k: Vec<usize> = (0..per).map(|_| r.below(26)).collect(); (0..n).map(|i| ((p[i] as usize + k[i % per]) % 26) as u16).collect() }
        Fam::Playfair => {
            // grade 5x5 (I=J), preparo classico (X entre letras iguais no par, X no fim)
            let g: Vec<usize> = r.perm(25);
            let mut pos = [0usize; 25];
            for (i, &x) in g.iter().enumerate() { pos[x] = i; }
            let m = |x: u8| { let x = x as usize; if x >= 9 { x - 1 } else { x } }; // J->I
            let pl: Vec<usize> = p.iter().map(|&x| m(x)).collect();
            let mut pr = Vec::new();
            let mut i = 0;
            while pr.len() < n + 2 && i + 1 < pl.len() {
                let (a, b) = (pl[i], pl[i + 1]);
                if a == b { pr.push((a, 22)); i += 1; } else { pr.push((a, b)); i += 2; }
            }
            let mut out = Vec::new();
            for (a, b) in pr {
                let (pa, pb) = (pos[a], pos[b]);
                let (ra, ca, rb, cb) = (pa / 5, pa % 5, pb / 5, pb % 5);
                let (x, y) = if ra == rb { (ra * 5 + (ca + 1) % 5, rb * 5 + (cb + 1) % 5) }
                    else if ca == cb { (((ra + 1) % 5) * 5 + ca, ((rb + 1) % 5) * 5 + cb) }
                    else { (ra * 5 + cb, rb * 5 + ca) };
                out.push(g[x] as u16); out.push(g[y] as u16);
            }
            out.truncate(n); out
        }
        Fam::Columnar => {
            let cols = 4 + r.below(6);
            let ord = r.perm(cols);
            let mut out = Vec::new();
            for &c in ord.iter() { let mut i = c; while i < n { out.push(p[i] as u16); i += cols; } }
            out
        }
        Fam::RailFence => {
            let rails = 2 + r.below(4);
            let cyc = 2 * (rails - 1);
            let mut out = Vec::new();
            for rr in 0..rails { for i in 0..n { let t = i % cyc; if t == rr || t == cyc - rr { out.push(p[i] as u16); } } }
            out
        }
        Fam::Bifid => {
            let g = r.perm(25);
            let mut pos = [0usize; 25];
            for (i, &x) in g.iter().enumerate() { pos[x] = i; }
            let m = |x: u8| { let x = x as usize; if x >= 9 { x - 1 } else { x } };
            let per = 5;
            let mut out = Vec::new();
            let mut i = 0;
            while out.len() < n {
                let blk: Vec<usize> = (i..i + per).map(|j| pos[m(p[j])]).collect();
                let mut co: Vec<usize> = blk.iter().map(|x| x / 5).collect();
                co.extend(blk.iter().map(|x| x % 5));
                for k in 0..per { out.push(g[co[2 * k] * 5 + co[2 * k + 1]] as u16); }
                i += per;
            }
            out.truncate(n); out
        }
        Fam::Polybius => {
            let g = r.perm(25);
            let mut pos = [0usize; 25];
            for (i, &x) in g.iter().enumerate() { pos[x] = i; }
            let mut out = Vec::new();
            for &x in p.iter() { let x = if x >= 9 { x - 1 } else { x } as usize; out.push((pos[x] / 5) as u16); out.push((pos[x] % 5) as u16); if out.len() >= n { break; } }
            out.truncate(n); out
        }
        Fam::Homo { nmin, nmax, lazy } => {
            let nn = nmin + r.below(nmax - nmin + 1);
            let k = freq_alloc(nn, freq);
            let mut sym = Vec::with_capacity(26);
            let mut s = 0u16;
            for l in 0..26 { sym.push((s..s + k[l] as u16).collect::<Vec<u16>>()); s += k[l] as u16; }
            let c = 0.3 + 0.65 * r.f();
            let stick = if lazy && r.f() < 0.5 { 0.5 + 0.5 * r.f() } else { 0.0 };
            let mut st: Vec<Option<usize>> = vec![None; 26];
            (0..n).map(|i| {
                let l = p[i] as usize; let h = &sym[l];
                let q = match st[l] { None => r.below(h.len()), Some(q) => if r.f() < stick { q } else if r.f() < c { (q + 1) % h.len() } else { r.below(h.len()) } };
                st[l] = Some(q); h[q]
            }).collect()
        }
        Fam::SimpleNulls => {
            let k = r.perm(26);
            let nulls = 3 + r.below(18);
            let rate = 0.05 + 0.35 * r.f();
            let mut out = Vec::new();
            let mut i = 0;
            while out.len() < n { if r.f() < rate { out.push(26 + r.below(nulls) as u16); } else { out.push(k[p[i] as usize] as u16); i += 1; } }
            out
        }
        Fam::MultiGlyph(per) => {
            // per alfabetos de 26 desenhos tirados do repertorio de 73 (podem se sobrepor), usados em rodizio por posicao
            let al: Vec<Vec<usize>> = (0..per).map(|_| { let v = r.perm(73); v[..26].to_vec() }).collect();
            (0..n).map(|i| al[i % per][p[i] as usize] as u16).collect()
        }
    }
}

fn main() {
    let a: Vec<String> = env::args().collect();
    let corpus: Vec<u8> = fs::read(&a[1]).unwrap().into_iter().filter(|c| c.is_ascii_uppercase()).collect();
    let n13: u64 = a[2].parse().unwrap();
    let n32: u64 = a[3].parse().unwrap();
    let mut freq = [0f64; 26];
    for &c in corpus.iter() { freq[(c - b'A') as usize] += 1.0; }
    let s: f64 = freq.iter().sum();
    for x in freq.iter_mut() { *x /= s; }
    let z13: Vec<u16> = b"AENz0K0M0[NAM".iter().map(|&x| x as u16).collect();
    let z32: Vec<u16> = b"C9J|#Ok[AMf8?ORTGX6FDVj%HCELzPW9".iter().map(|&x| x as u16).collect();
    let (c13, cs13, cs32) = (canon(&z13), class_sizes(&z13), class_sizes(&z32));
    let corpus = Arc::new(corpus);
    let fams: Vec<(&str, Fam)> = vec![
        ("substituicao simples", Fam::Simple),
        ("Vigenere periodo 2", Fam::Vig(2)), ("Vigenere periodo 3", Fam::Vig(3)), ("Vigenere periodo 5", Fam::Vig(5)), ("Vigenere periodo 7", Fam::Vig(7)),
        ("Playfair", Fam::Playfair), ("Bifid (periodo 5)", Fam::Bifid), ("Polybius (pares de coordenadas)", Fam::Polybius),
        ("transposicao colunar", Fam::Columnar), ("rail fence", Fam::RailFence),
        ("simples + simbolos nulos", Fam::SimpleNulls),
        ("2 alfabetos de desenhos alternados", Fam::MultiGlyph(2)), ("3 alfabetos de desenhos alternados", Fam::MultiGlyph(3)),
        ("homofonica chave pequena (26-40)", Fam::Homo { nmin: 26, nmax: 40, lazy: false }),
        ("homofonica estilo Zodiaco (45-65)", Fam::Homo { nmin: 45, nmax: 65, lazy: false }),
        ("homofonica grande + preguicosa", Fam::Homo { nmin: 45, nmax: 65, lazy: true }),
    ];
    let th = std::thread::available_parallelism().map(|x| x.get()).unwrap_or(4) as u64;
    println!("{:38} | {:>9} {:>10} {:>10} | {:>9} {:>10}", "familia", "Z13 <=8d", "Z13 classe", "Z13 exato", "Z32 >=29d", "Z32 classe");
    for (fi, (name, f)) in fams.iter().enumerate() {
        let hs: Vec<_> = (0..th).map(|t| {
            let (corpus, f, c13, cs13, cs32) = (corpus.clone(), *f, c13.clone(), cs13.clone(), cs32.clone());
            std::thread::spawn(move || {
                let mut r = Rng(1 + fi as u64 * 1_000_003 + t * 7919);
                let mut acc = [0u64; 5];
                for _ in 0..n13 / th {
                    let p = plain(&corpus, 13, &mut r);
                    let c = encipher(f, &p, 13, &freq, &mut r);
                    let cc = canon(&c);
                    if (*cc.iter().max().unwrap() as usize) < 8 + 0 { acc[0] += 1; }
                    if class_sizes(&c) == cs13 { acc[1] += 1; if cc == c13 { acc[2] += 1; } }
                }
                for _ in 0..n32 / th {
                    let p = plain(&corpus, 32, &mut r);
                    let c = encipher(f, &p, 32, &freq, &mut r);
                    let cc = canon(&c);
                    if *cc.iter().max().unwrap() as usize + 1 >= 29 { acc[3] += 1; }
                    if class_sizes(&c) == cs32 { acc[4] += 1; }
                }
                acc
            })
        }).collect();
        let mut acc = [0u64; 5];
        for h in hs { let v = h.join().unwrap(); for i in 0..5 { acc[i] += v[i]; } }
        let (a13, a32) = ((n13 / th * th) as f64, (n32 / th * th) as f64);
        println!("{:38} | {:>9.2e} {:>10.2e} {:>10.2e} | {:>9.2e} {:>10.2e}", name,
                 acc[0] as f64 / a13, acc[1] as f64 / a13, acc[2] as f64 / a13, acc[3] as f64 / a32, acc[4] as f64 / a32);
    }
}
