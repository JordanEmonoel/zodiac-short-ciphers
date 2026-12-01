//! Busca conjunta Z13 + Z32 (chave compartilhada) com familias feitas do PROPRIO Zodiaco (pre-registradas).
//! Entradas (pasta joint/): z_vocab.txt, z_bigrams.txt, z_text.txt (cartas 1969-71 + Z408 + Z340),
//!                          z32_radianos.txt, z32_ingles.txt (controles).
//! Z13: ZV1/ZV2/ZV3 = 1-3 palavras do vocabulario dele; ZP = sequencias de palavras na ordem que ele usou
//!      (caminhos no grafo de bigramas); ZS = trechos continuos de 13 letras. Exato e <=1 erro.
//! Z32: ZP32 = caminhos em que todo trio de palavras ja apareceu nas cartas, 32 letras; ZS32 = trechos continuos; + radianos e ingles (controles).
//!      Z32 exige as 3 igualdades exatas.
//! Restricao conjunta: A E M [ z com a mesma letra.  Nulo: 5 posicoes falsas sorteadas no Z32.
use std::collections::{HashMap, HashSet};
use std::env;
use std::fs;

const Z13_GROUPS: [&[usize]; 4] = [&[0, 11], &[2, 10], &[4, 6, 8], &[7, 12]];
const Z13_SH: [usize; 5] = [0, 1, 7, 9, 3];
const Z32_SH: [usize; 5] = [8, 26, 9, 7, 28];
const Z32_REP: [usize; 6] = [0, 25, 1, 31, 5, 13];
const Z32_EQ: [(usize, usize); 3] = [(0, 25), (1, 31), (5, 13)];

fn errs13(s: &[u8]) -> u32 {
    let mut e = 0;
    for g in Z13_GROUPS.iter() {
        let best = g.iter().map(|&i| g.iter().filter(|&&j| s[j] == s[i]).count()).max().unwrap();
        e += (g.len() - best) as u32;
    }
    e
}
fn fit32(s: &[u8]) -> bool { Z32_EQ.iter().all(|&(a, b)| b >= s.len() || s[a] == s[b]) }
/// limite inferior de erros do Z13 num prefixo (so posicoes ja preenchidas)
fn errs13_prefix(s: &[u8]) -> u32 {
    let mut e = 0;
    for g in Z13_GROUPS.iter() {
        let f: Vec<usize> = g.iter().cloned().filter(|&i| i < s.len()).collect();
        if f.is_empty() { continue; }
        let best = f.iter().map(|&i| f.iter().filter(|&&j| s[j] == s[i]).count()).max().unwrap();
        e += (f.len() - best) as u32;
    }
    e
}
fn key(s: &[u8], pos: &[usize; 5]) -> u32 { pos.iter().fold(0u32, |k, &p| k * 26 + (s[p] - b'A') as u32) }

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

/// todos os caminhos no grafo de bigramas com exatamente `len` letras; `ok` filtra o resultado
fn paths(vocab: &[Vec<u8>], succ: &[Vec<usize>], len: usize, ok: &dyn Fn(&[u8]) -> bool) -> HashSet<Vec<u8>> {
    let mut out = HashSet::new();
    let mut buf: Vec<u8> = Vec::with_capacity(len);
    fn rec(w: usize, vocab: &[Vec<u8>], succ: &[Vec<usize>], len: usize, buf: &mut Vec<u8>,
           ok: &dyn Fn(&[u8]) -> bool, out: &mut HashSet<Vec<u8>>) {
        let n0 = buf.len();
        buf.extend_from_slice(&vocab[w]);
        if buf.len() == len {
            if ok(buf) { out.insert(buf.clone()); }
        } else if buf.len() < len && ok(buf) {
            for &nx in succ[w].iter() { rec(nx, vocab, succ, len, buf, ok, out); }
        }
        buf.truncate(n0);
    }
    for w in 0..vocab.len() { rec(w, vocab, succ, len, &mut buf, ok, &mut out); }
    out
}

/// caminhos em que todo trio de palavras seguidas ja apareceu nas cartas (cadeia de ordem 2)
fn paths3(vocab: &[Vec<u8>], big: &[(usize, usize)], tri: &HashMap<(usize, usize), Vec<usize>>, len: usize,
          ok: &dyn Fn(&[u8]) -> bool) -> HashSet<Vec<u8>> {
    let mut out = HashSet::new();
    fn rec(p: usize, c: usize, vocab: &[Vec<u8>], tri: &HashMap<(usize, usize), Vec<usize>>, len: usize,
           buf: &mut Vec<u8>, ok: &dyn Fn(&[u8]) -> bool, out: &mut HashSet<Vec<u8>>) {
        let n0 = buf.len();
        buf.extend_from_slice(&vocab[c]);
        if buf.len() == len {
            if ok(buf) { out.insert(buf.clone()); }
        } else if buf.len() < len && ok(buf) {
            if let Some(nx) = tri.get(&(p, c)) {
                for &n in nx.iter() { rec(c, n, vocab, tri, len, buf, ok, out); }
            }
        }
        buf.truncate(n0);
    }
    let mut buf = Vec::with_capacity(len);
    for &(a, b) in big.iter() {
        buf.clear();
        buf.extend_from_slice(&vocab[a]);
        if buf.len() < len && ok(&buf) { rec(a, b, vocab, tri, len, &mut buf, ok, &mut out); }
    }
    out
}

fn main() {
    let a: Vec<String> = env::args().collect();
    let d = &a[1];
    let draws: usize = a.get(2).map(|x| x.parse().unwrap()).unwrap_or(20000);
    let vocab = lines(&format!("{d}/z_vocab.txt"));
    let id: HashMap<Vec<u8>, usize> = vocab.iter().enumerate().map(|(i, w)| (w.clone(), i)).collect();
    let mut succ = vec![Vec::new(); vocab.len()];
    for l in fs::read_to_string(format!("{d}/z_bigrams.txt")).unwrap().lines() {
        let mut it = l.split_whitespace();
        if let (Some(x), Some(y)) = (it.next(), it.next()) {
            succ[id[x.as_bytes()]].push(id[y.as_bytes()]);
        }
    }
    let text = lines(&format!("{d}/z_text.txt"));

    // ---------- familias Z13 ----------
    let ok13 = |s: &[u8]| s.len() == 13 && errs13(s) <= 1;
    let mut f13: Vec<(&str, HashSet<Vec<u8>>)> = Vec::new();
    f13.push(("ZV1 1 palavra", vocab.iter().filter(|w| ok13(w)).cloned().collect()));
    let mut v2 = HashSet::new();
    for x in vocab.iter() { for y in vocab.iter() { let s = [x.as_slice(), y].concat(); if ok13(&s) { v2.insert(s); } } }
    f13.push(("ZV2 2 palavras", v2));
    let mut by_len: HashMap<usize, Vec<&Vec<u8>>> = HashMap::new();
    for w in vocab.iter() { by_len.entry(w.len()).or_default().push(w); }
    let mut v3 = HashSet::new();
    for x in vocab.iter() {
        for y in vocab.iter() {
            let n = x.len() + y.len();
            if n >= 13 { continue; }
            if let Some(ws) = by_len.get(&(13 - n)) {
                let mut buf = [x.as_slice(), y].concat();
                buf.resize(13, b'A');
                for z in ws { buf[n..].copy_from_slice(z); if errs13(&buf) <= 1 { v3.insert(buf.clone()); } }
            }
        }
    }
    f13.push(("ZV3 3 palavras", v3));
    f13.push(("ZP sequencia dele", paths(&vocab, &succ, 13, &|s| errs13_prefix(s) <= 1)));
    let mut zs = HashSet::new();
    for t in text.iter() { for i in 0..t.len().saturating_sub(12) { if ok13(&t[i..i + 13]) { zs.insert(t[i..i + 13].to_vec()); } } }
    f13.push(("ZS trecho continuo", zs));

    // ---------- familias Z32 ----------
    let mut f32v: Vec<(&str, Vec<Vec<u8>>)> = Vec::new();
    let mut big: Vec<(usize, usize)> = Vec::new();
    for (i, v) in succ.iter().enumerate() { for &j in v.iter() { big.push((i, j)); } }
    let mut tri: HashMap<(usize, usize), Vec<usize>> = HashMap::new();
    for l in fs::read_to_string(format!("{d}/z_trigrams.txt")).unwrap().lines() {
        let w: Vec<&str> = l.split_whitespace().collect();
        if w.len() == 3 { tri.entry((id[w[0].as_bytes()], id[w[1].as_bytes()])).or_default().push(id[w[2].as_bytes()]); }
    }
    let mut zp: Vec<Vec<u8>> = paths3(&vocab, &big, &tri, 32, &|s| fit32(s)).into_iter().collect();
    eprintln!("ZP32 (trigramas): {} frases", zp.len());
    zp.sort();
    f32v.push(("ZP32 sequencia dele", zp));
    let mut zs32 = HashSet::new();
    for t in text.iter() { for i in 0..t.len().saturating_sub(31) { if fit32(&t[i..i + 32]) { zs32.insert(t[i..i + 32].to_vec()); } } }
    let mut zs32: Vec<Vec<u8>> = zs32.into_iter().collect();
    zs32.sort();
    f32v.push(("ZS32 trecho continuo", zs32));
    f32v.push(("radianos (controle)", lines(&format!("{d}/z32_radianos.txt"))));
    f32v.push(("ingles comum (controle)", lines(&format!("{d}/z32_ingles.txt"))));

    let free: Vec<usize> = (0..32).filter(|p| !Z32_REP.contains(p)).collect();
    let mut rng = Rng(17);
    let fake: Vec<[usize; 5]> = (0..draws).map(|_| {
        let mut v = free.clone();
        for i in 0..5 { let j = i + (rng.next() % (v.len() - i) as u64) as usize; v.swap(i, j); }
        [v[0], v[1], v[2], v[3], v[4]]
    }).collect();

    for (zname, z32) in f32v.iter() {
        println!("\n######## Z32 = {zname} ({} frases que respeitam as 3 igualdades) ########", z32.len());
        for s in z32.iter().take(3) { println!("   ex. Z32: {}", String::from_utf8_lossy(s)); }
        println!("{:22} {:>6} {:>9} {:>11} {:>12} {:>8}  exemplos", "familia Z13", "erros", "Z13 cands", "sobrevivem", "acaso media", "p-valor");
        for (fname, set) in f13.iter() {
            for maxe in [0u32, 1] {
                let cands: Vec<&Vec<u8>> = set.iter().filter(|s| errs13(s) <= maxe).collect();
                let mut idx: HashMap<u32, Vec<usize>> = HashMap::new();
                let mut cnt = vec![0u32; 26usize.pow(5)];
                for (i, s) in cands.iter().enumerate() {
                    let k = key(s, &Z13_SH);
                    idx.entry(k).or_default().push(i);
                    cnt[k as usize] += 1;
                }
                let mut real = 0u64;
                let mut ex: Vec<String> = Vec::new();
                for p in z32.iter() {
                    if let Some(v) = idx.get(&key(p, &Z32_SH)) {
                        real += v.len() as u64;
                        for &i in v.iter().take(2) {
                            if ex.len() < 4 { ex.push(format!("{} | {}", String::from_utf8_lossy(cands[i]), String::from_utf8_lossy(p))); }
                        }
                    }
                }
                let (mut ge, mut tot) = (0usize, 0f64);
                for fp in fake.iter() {
                    let c: u64 = z32.iter().map(|p| cnt[key(p, fp) as usize] as u64).sum();
                    tot += c as f64;
                    if c >= real { ge += 1; }
                }
                println!("{:22} {:>6} {:>9} {:>11} {:>12.2} {:>8.4}  {}", fname, format!("<={maxe}"), cands.len(), real,
                         tot / draws as f64, ge as f64 / draws as f64, ex.join("  ;  "));
            }
        }
    }
}
