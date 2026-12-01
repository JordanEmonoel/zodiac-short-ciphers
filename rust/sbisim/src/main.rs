//! Simulador para inferencia baseada em simulacao (teste otimo de parentesco Z13 x Z32).
//!
//! Cada amostra = par (cifra de 13, cifra de 32) no estilo do Zodiaco, rotulo 1 = mesma chave, 0 = chaves diferentes.
//! Modelo gerativo:
//!   chave: N ~ U{45..65} simbolos escolhidos sem reposicao do repertorio dele (73 desenhos, peso = popularidade);
//!          homofonos por letra pelo metodo D'Hondt sobre a frequencia das letras (minimo 1) -> soma N;
//!          simbolos distribuidos as letras ao acaso (as chaves reais nao compartilham sentidos: testado).
//!   cifragem: rodizio por letra com prob. c ~ U(0.3, 0.95) de seguir o ciclo, senao salto ao acaso;
//!             erros de cifragem com taxa e ~ U(0, 0.06) (Z340: ~6%); cada mensagem comeca o ciclo em ponto aleatorio.
//!   textos: trechos de ingles de lugares diferentes do corpus (mensagens diferentes).
//! Registro (49 bytes): 13 + 32 indices de simbolo no repertorio, rotulo, c*100, e*100, N.
//!
//! Modos:
//!   sim  <dir> <n> <seed> <saida.bin>
//!   real <dir> <saida.bin> <n_por_classe> <seed>   pares de janelas reais (validacao) + o par Z13xZ32 no fim
//!   check <dir> <arquivo.bin>                       estatisticas simples para comparar simulado x real
use std::env;
use std::fs;
use std::io::Write;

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

struct Data { rep: Vec<u8>, w: Vec<f64>, corpus: Vec<u8>, freq: [f64; 26], ciphers: Vec<Vec<u8>> }

fn load(dir: &str) -> Data {
    let mut rep = Vec::new();
    let mut w = Vec::new();
    for l in fs::read_to_string(format!("{dir}/repertoire.txt")).unwrap().lines() {
        let b = l.as_bytes();
        rep.push(b[0]);
        w.push(l[2..].trim().parse::<f64>().unwrap());
    }
    let corpus: Vec<u8> = fs::read(format!("{dir}/corpus.txt")).unwrap().into_iter().filter(|c| c.is_ascii_uppercase()).collect();
    let mut freq = [0f64; 26];
    for &c in corpus.iter() { freq[(c - b'A') as usize] += 1.0; }
    let s: f64 = freq.iter().sum();
    for f in freq.iter_mut() { *f /= s; }
    let ciphers = fs::read_to_string(format!("{dir}/ciphers.txt")).unwrap().lines().map(|l| l.trim().as_bytes().to_vec()).collect();
    Data { rep, w, corpus, freq, ciphers }
}

/// chave: para cada letra, a lista (em ordem de ciclo) de indices de simbolo no repertorio
fn make_key(d: &Data, r: &mut Rng) -> (Vec<Vec<u8>>, u8) { make_key_n(d, r, 45, 65) }

fn make_key_n(d: &Data, r: &mut Rng, nmin: usize, nmax: usize) -> (Vec<Vec<u8>>, u8) {
    let n = nmin + r.below(nmax - nmin + 1);
    // escolha ponderada sem reposicao (Efraimidis-Spirakis)
    let mut keys: Vec<(f64, u8)> = d.w.iter().enumerate().map(|(i, &w)| (r.f().powf(1.0 / w), i as u8)).collect();
    keys.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap());
    let mut syms: Vec<u8> = keys[..n].iter().map(|x| x.1).collect();
    for i in (1..syms.len()).rev() { let j = r.below(i + 1); syms.swap(i, j); }
    let mut k = [1usize; 26];
    for _ in 26..n {
        let best = (0..26).max_by(|&a, &b| (d.freq[a] / k[a] as f64).partial_cmp(&(d.freq[b] / k[b] as f64)).unwrap()).unwrap();
        k[best] += 1;
    }
    let mut out = Vec::with_capacity(26);
    let mut p = 0;
    for l in 0..26 { out.push(syms[p..p + k[l]].to_vec()); p += k[l]; }
    (out, n as u8)
}

fn encipher(key: &[Vec<u8>], plain: &[u8], c: f64, e: f64, r: &mut Rng) -> Vec<u8> { encipher_s(key, plain, c, e, 0.0, r) }

fn encipher_s(key: &[Vec<u8>], plain: &[u8], c: f64, e: f64, stick: f64, r: &mut Rng) -> Vec<u8> {
    let mut pos: Vec<Option<usize>> = vec![None; 26];
    let all: Vec<u8> = key.iter().flatten().cloned().collect();
    plain.iter().map(|&ch| {
        let l = (ch - b'A') as usize;
        let h = &key[l];
        let p = match pos[l] {
            None => r.below(h.len()),
            Some(q) => if r.f() < stick { q } else if r.f() < c { (q + 1) % h.len() } else { r.below(h.len()) },
        };
        pos[l] = Some(p);
        if r.f() < e { all[r.below(all.len())] } else { h[p] }
    }).collect()
}

fn window<'a>(d: &'a Data, n: usize, r: &mut Rng) -> &'a [u8] {
    let i = r.below(d.corpus.len() - n);
    &d.corpus[i..i + n]
}

fn sim(dir: &str, n: usize, seed: u64, outp: &str) {
    let d = load(dir);
    let mut r = Rng(seed);
    let mut buf = Vec::with_capacity(n * 49);
    for t in 0..n {
        let same = t % 2 == 0;
        let c = 0.3 + 0.65 * r.f();
        let e = 0.06 * r.f();
        let (k1, n1) = make_key(&d, &mut r);
        let k2 = if same { k1.clone() } else { make_key(&d, &mut r).0 };
        let p13 = window(&d, 13, &mut r).to_vec();
        let p32 = window(&d, 32, &mut r).to_vec();
        buf.extend(encipher(&k1, &p13, c, e, &mut r));
        buf.extend(encipher(&k2, &p32, c, e, &mut r));
        buf.extend([same as u8, (c * 100.0) as u8, (e * 100.0) as u8, n1]);
    }
    fs::File::create(outp).unwrap().write_all(&buf).unwrap();
    eprintln!("{n} pares simulados -> {outp}");
}

fn real(dir: &str, outp: &str, n: usize, seed: u64) {
    let d = load(dir);
    let idx = |s: &[u8]| -> Vec<u8> { s.iter().map(|c| d.rep.iter().position(|x| x == c).unwrap() as u8).collect() };
    let (z408, z340) = (idx(&d.ciphers[0]), idx(&d.ciphers[1]));
    let mut r = Rng(seed);
    let mut buf = Vec::new();
    // mesma chave: janelas do mesmo texto a >= 60 posicoes de distancia (reduz palavras em comum)
    for t in 0..2 * n {
        let same = t % 2 == 0;
        let (a, b): (&Vec<u8>, &Vec<u8>) = match (same, t % 4 < 2) {
            (true, true) => (&z408, &z408), (true, false) => (&z340, &z340),
            (false, true) => (&z408, &z340), (false, false) => (&z340, &z408),
        };
        let (i, k) = loop {
            let i = r.below(a.len() - 13 + 1);
            let k = r.below(b.len() - 32 + 1);
            if !same || k >= i + 13 + 60 || i >= k + 32 + 60 { break (i, k); }
        };
        buf.extend_from_slice(&a[i..i + 13]);
        buf.extend_from_slice(&b[k..k + 32]);
        buf.extend([same as u8, 0, 0, 0]);
    }
    buf.extend(idx(&d.ciphers[2]));
    buf.extend(idx(&d.ciphers[3]));
    buf.extend([2u8, 0, 0, 0]); // rotulo 2 = o par real Z13 x Z32
    fs::File::create(outp).unwrap().write_all(&buf).unwrap();
    eprintln!("{} pares reais + Z13xZ32 -> {outp}", 2 * n);
}

fn pairs(s: &[u8]) -> Vec<u16> {
    let mut v = Vec::new();
    for g in 1..=2 { for i in 0..s.len() - g { if s[i] != s[i + g] { v.push(((s[i] as u16) << 8) | s[i + g] as u16); } } }
    v.sort_unstable(); v.dedup(); v
}

fn check(_dir: &str, f: &str) {
    let b = fs::read(f).unwrap();
    let mut acc = [[0f64; 4]; 3];
    let mut cnt = [0f64; 3];
    for rec in b.chunks(49) {
        let (a, c, lab) = (&rec[..13], &rec[13..45], rec[45] as usize);
        let o = (0..=255u8).filter(|x| a.contains(x) && c.contains(x)).count() as f64;
        let (pa, pc) = (pairs(a), pairs(c));
        let s = pa.iter().filter(|x| pc.binary_search(x).is_ok()).count() as f64;
        let mut u = c.to_vec(); u.sort(); u.dedup();
        let mut u13 = a.to_vec(); u13.sort(); u13.dedup();
        let l = lab.min(2);
        acc[l][0] += o; acc[l][1] += s; acc[l][2] += u.len() as f64; acc[l][3] += u13.len() as f64; cnt[l] += 1.0;
    }
    for (l, name) in ["chave diferente", "mesma chave", "Z13xZ32"].iter().enumerate() {
        if cnt[l] == 0.0 { continue; }
        println!("{name:16} n={:8}  media O {:5.2}  media S(<=2) {:5.2}  distintos em 32: {:5.2}  em 13: {:5.2}",
                 cnt[l], acc[l][0] / cnt[l], acc[l][1] / cnt[l], acc[l][2] / cnt[l], acc[l][3] / cnt[l]);
    }
}

fn distinct(s: &[u8]) -> usize { let mut v = s.to_vec(); v.sort_unstable(); v.dedup(); v.len() }

/// Simulacao condicionada (ABC): gera `total` pares por classe e guarda so os que se parecem com o par real:
/// parte de 13 com <= d13max simbolos distintos E parte de 32 com >= d32min distintos.
/// Tamanho da chave N ~ U{nmin..nmax} (inclui chaves pequenas). Imprime a taxa de aceitacao por classe.
fn simcond(dir: &str, total: u64, seed: u64, outp: &str, nmin: usize, nmax: usize, d13max: usize, d32min: usize, lazy: bool) {
    let d = std::sync::Arc::new(load(dir));
    let th = std::thread::available_parallelism().map(|x| x.get()).unwrap_or(4) as u64;
    let hs: Vec<_> = (0..th).map(|t| {
        let d = d.clone();
        std::thread::spawn(move || {
            let mut r = Rng(seed.wrapping_mul(1000003).wrapping_add(t * 7919 + 1));
            let mut buf = Vec::new();
            let mut acc = [0u64; 2];
            let per = total / th;
            for i in 0..2 * per {
                let same = i % 2 == 0;
                let c = 0.3 + 0.65 * r.f();
                let e = 0.06 * r.f();
                let (k1, n1) = make_key_n(&d, &mut r, nmin, nmax);
                let k2 = if same { k1.clone() } else { make_key_n(&d, &mut r, nmin, nmax).0 };
                let p13 = window(&d, 13, &mut r).to_vec();
                let mut st = || if lazy && r.f() < 0.5 { 0.5 + 0.5 * r.f() } else { 0.0 };
                let (s13, s32) = (st(), st());
                let c13 = encipher_s(&k1, &p13, c, e, s13, &mut r);
                if distinct(&c13) > d13max { continue; }
                let p32 = window(&d, 32, &mut r).to_vec();
                let c32 = encipher_s(&k2, &p32, c, e, s32, &mut r);
                if distinct(&c32) < d32min { continue; }
                acc[same as usize] += 1;
                buf.extend(c13); buf.extend(c32);
                buf.extend([same as u8, (c * 100.0) as u8, (e * 100.0) as u8, n1]);
            }
            (buf, acc, per)
        })
    }).collect();
    let mut all = Vec::new();
    let (mut acc, mut per) = ([0u64; 2], 0u64);
    for h in hs { let (b, a, p) = h.join().unwrap(); all.extend(b); acc[0] += a[0]; acc[1] += a[1]; per += p; }
    fs::File::create(outp).unwrap().write_all(&all).unwrap();
    println!("simulados por classe: {per}  aceitos: mesma chave {} ({:.3e}), chave diferente {} ({:.3e}); razao de aceitacao mesma/diferente = {:.3}",
             acc[1], acc[1] as f64 / per as f64, acc[0], acc[0] as f64 / per as f64, acc[1] as f64 / acc[0].max(1) as f64);
}

fn main() {
    let a: Vec<String> = env::args().collect();
    match a[1].as_str() {
        "sim" => sim(&a[2], a[3].parse().unwrap(), a[4].parse().unwrap(), &a[5]),
        "real" => real(&a[2], &a[3], a[4].parse().unwrap(), a[5].parse().unwrap()),
        "simcond" => simcond(&a[2], a[3].parse().unwrap(), a[4].parse().unwrap(), &a[5], a[6].parse().unwrap(),
                             a[7].parse().unwrap(), a[8].parse().unwrap(), a[9].parse().unwrap(), a.get(10).map(|x| x == "lazy").unwrap_or(false)),
        "check" => check(&a[2], &a[3]),
        _ => eprintln!("modo?"),
    }
}
