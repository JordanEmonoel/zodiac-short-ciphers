//! Teste de parentesco Z13 x Z32 (mesma chave?), versao Rust do kinship.py.
//! Entrada: kin_input.txt com 4 linhas: Z408, Z340 (ordem escrita), Z13, Z32.
//! Uso: kin <kin_input.txt> [amostras por classe] [seed]
//! Para cada "distancia maxima de vizinhanca" g = 1, 2, 3:
//!   O = simbolos em comum; S = pares ordenados (a,b), a!=b, a distancia <= g nas duas cifras.
//!   mesma chave: janela 13 + janela 32 (sem sobrepor) do mesmo texto (Z408 ou Z340)
//!   chave diferente: janela 13 de um texto + janela 32 do outro
//!   permutacao: Z13 e Z32 com a ordem dos simbolos embaralhada
use std::env;
use std::fs;

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E3779B97F4A7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58476D1CE4E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D049BB133111EB);
        z ^ (z >> 31)
    }
    fn below(&mut self, n: usize) -> usize {
        (self.next() % n as u64) as usize
    }
    fn shuffle(&mut self, v: &mut [u8]) {
        for i in (1..v.len()).rev() {
            let j = self.below(i + 1);
            v.swap(i, j);
        }
    }
}

fn pairs(s: &[u8], g: usize) -> Vec<u16> {
    let mut v = Vec::with_capacity(s.len() * g);
    for d in 1..=g {
        for i in 0..s.len().saturating_sub(d) {
            if s[i] != s[i + d] {
                v.push(((s[i] as u16) << 8) | s[i + d] as u16);
            }
        }
    }
    v.sort_unstable();
    v.dedup();
    v
}

fn common_sorted(a: &[u16], b: &[u16]) -> usize {
    let (mut i, mut j, mut n) = (0, 0, 0);
    while i < a.len() && j < b.len() {
        if a[i] == b[j] { n += 1; i += 1; j += 1; } else if a[i] < b[j] { i += 1; } else { j += 1; }
    }
    n
}

fn symset(s: &[u8]) -> [bool; 256] {
    let mut m = [false; 256];
    for &c in s { m[c as usize] = true; }
    m
}

fn stats(a: &[u8], b: &[u8], g: usize) -> (usize, usize) {
    let (sa, sb) = (symset(a), symset(b));
    let o = (0..256).filter(|&i| sa[i] && sb[i]).count();
    (o, common_sorted(&pairs(a, g), &pairs(b, g)))
}

fn main() {
    let a: Vec<String> = env::args().collect();
    let txt = fs::read_to_string(&a[1]).expect("entrada");
    let l: Vec<&[u8]> = txt.lines().map(|x| x.trim_end().as_bytes()).collect();
    let (z408, z340, z13, z32) = (l[0], l[1], l[2], l[3]);
    let n: usize = a.get(2).map(|x| x.parse().unwrap()).unwrap_or(2_000_000);
    let mut rng = Rng(a.get(3).map(|x| x.parse().unwrap()).unwrap_or(5));

    for g in 1..=3usize {
        let (o, s) = stats(z13, z32, g);
        // contagens: [classe][o>=O][s>=S]
        let mut cnt = [[0u64; 3]; 2]; // [mesma, diferente] x [P(O>=o), P(S>=s), P(ambos)]
        let mut sum_s = [0f64; 2];
        for cls in 0..2 {
            for t in 0..n {
                let (src13, src32) = match (cls, t % 2) {
                    (0, 0) => (z408, z408),
                    (0, _) => (z340, z340),
                    (_, 0) => (z408, z340),
                    _ => (z340, z408),
                };
                let (i, k) = loop {
                    let i = rng.below(src13.len() - 13 + 1);
                    let k = rng.below(src32.len() - 32 + 1);
                    if cls == 1 || k + 32 <= i || i + 13 <= k { break (i, k); }
                };
                let (oo, ss) = stats(&src13[i..i + 13], &src32[k..k + 32], g);
                sum_s[cls] += ss as f64;
                if oo >= o { cnt[cls][0] += 1; }
                if ss >= s { cnt[cls][1] += 1; }
                if oo >= o && ss >= s { cnt[cls][2] += 1; }
            }
        }
        let mut perm = 0u64;
        let (mut a13, mut a32) = (z13.to_vec(), z32.to_vec());
        for _ in 0..n {
            rng.shuffle(&mut a13);
            rng.shuffle(&mut a32);
            if common_sorted(&pairs(&a13, g), &pairs(&a32, g)) >= s { perm += 1; }
        }
        let f = |c: u64| c as f64 / n as f64;
        println!("\n=== vizinhanca ate distancia {g} ===  Z13 x Z32: O={o}, S={s}");
        for (cls, name) in ["mesma chave", "chave diferente"].iter().enumerate() {
            println!("  {name:16} media S {:.3}  P(O>={o}) {:.5}  P(S>={s}) {:.6}  P(ambos) {:.6}",
                     sum_s[cls] / n as f64, f(cnt[cls][0]), f(cnt[cls][1]), f(cnt[cls][2]));
        }
        let bf = |k: usize| if cnt[1][k] > 0 { f(cnt[0][k]) / f(cnt[1][k]) } else { f64::INFINITY };
        println!("  fator de Bayes mesma/diferente: por S {:.1}, por O e S {:.1}", bf(1), bf(2));
        println!("  permutacao da ordem: P(S>={s}) = {:.6}", f(perm));
    }
}
