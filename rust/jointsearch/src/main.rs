//! Busca conjunta Z13 + Z32 sob a hipotese de CHAVE COMPARTILHADA (pre-registrada).
//! Familias Z13: N1 nome+sobrenome, N2 nome+inicial+sobrenome, N3 apelido+sobrenome, N4 sobrenome+nome,
//!               F2 2 palavras (top 5000), F3 3 palavras (top 1000). Encaixe exato e com <=1 simbolo errado.
//! Familias Z32: radianos (371 frases da gramatica) e ingles comum (trechos que respeitam as 3 igualdades).
//! Restricao conjunta: simbolos comuns A E M [ z tem a mesma letra nas duas.
//!   Z13: A@0 E@1 M@7 [@9 z@3   |   Z32: A@8 E@26 M@9 [@7 z@28
//! Nulo: 5 posicoes falsas sorteadas no Z32 (entre as 26 sem repeticao) no lugar das verdadeiras.
//! Uso: jointsearch <pasta joint/> [sorteios do nulo]
use std::collections::{HashMap, HashSet};
use std::env;
use std::fs;

const Z13_GROUPS: [&[usize]; 4] = [&[0, 11], &[2, 10], &[4, 6, 8], &[7, 12]];
const Z13_SH: [usize; 5] = [0, 1, 7, 9, 3];
const Z32_SH: [usize; 5] = [8, 26, 9, 7, 28];
const Z32_REP: [usize; 6] = [0, 25, 1, 31, 5, 13];

fn errs(s: &[u8]) -> u32 {
    let mut e = 0;
    for g in Z13_GROUPS.iter() {
        let mut best = 0;
        for &i in g.iter() {
            best = best.max(g.iter().filter(|&&j| s[j] == s[i]).count());
        }
        e += (g.len() - best) as u32;
    }
    e
}

/// checa so as igualdades do Z13 com as duas posicoes < n (poda)
fn prefix_ok(s: &[u8], n: usize) -> bool {
    Z13_GROUPS.iter().all(|g| {
        let v: Vec<u8> = g.iter().filter(|&&i| i < n).map(|&i| s[i]).collect();
        v.windows(2).all(|w| w[0] == w[1])
    })
}

fn key(s: &[u8], pos: &[usize; 5]) -> u32 {
    pos.iter().fold(0u32, |k, &p| k * 26 + (s[p] - b'A') as u32)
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

fn main() {
    let a: Vec<String> = env::args().collect();
    let d = &a[1];
    let draws: usize = a.get(2).map(|x| x.parse().unwrap()).unwrap_or(20000);
    let first = lines(&format!("{d}/first.txt"));
    let nick = lines(&format!("{d}/nick.txt"));
    let last = lines(&format!("{d}/last.txt"));
    let words = lines(&format!("{d}/words.txt"));
    let (first, nick, last, words) = (&first, &nick, &last, &words);

    // ---- familias do Z13: (nome, conjunto de strings de 13 letras com <=1 erro) ----
    let mut fams: Vec<(&str, HashSet<Vec<u8>>)> = Vec::new();
    let mut add = |name: &'static str, it: &mut dyn Iterator<Item = Vec<u8>>| {
        let set: HashSet<Vec<u8>> = it.filter(|s| s.len() == 13 && errs(s) <= 1).collect();
        fams.push((name, set));
    };
    let cat = |x: &[u8], y: &[u8]| [x, y].concat();
    add("N1 nome+sobrenome", &mut first.iter().flat_map(|f| last.iter().map(move |l| cat(f, l))));
    add("N2 nome+inicial+sobrenome", &mut first.iter().flat_map(|f| {
        (b'A'..=b'Z').flat_map(move |c| last.iter().map(move |l| [f.as_slice(), &[c], l.as_slice()].concat()))
    }));
    add("N3 apelido+sobrenome", &mut nick.iter().flat_map(|f| last.iter().map(move |l| cat(f, l))));
    add("N4 sobrenome+nome", &mut last.iter().flat_map(|l| first.iter().map(move |f| cat(l, f))));
    add("F2 2 palavras", &mut words.iter().flat_map(|x| words.iter().map(move |y| cat(x, y))));
    // F3: 3 palavras do top 1000, com poda pelo prefixo
    let w1k = &words[..1000];
    let mut by_len: HashMap<usize, Vec<&Vec<u8>>> = HashMap::new();
    for w in w1k { by_len.entry(w.len()).or_default().push(w); }
    let mut f3 = HashSet::new();
    for x in w1k {
        for y in w1k {
            let n = x.len() + y.len();
            if n >= 13 { continue; }
            let mut buf = [x.as_slice(), y.as_slice()].concat();
            buf.resize(13, b'A');
            // poda: com 1 erro permitido nao da para podar estritamente; poda so se prefixo tem >=2 erros
            if let Some(ws) = by_len.get(&(13 - n)) {
                for z in ws {
                    buf[n..].copy_from_slice(z);
                    if errs(&buf) <= 1 { f3.insert(buf.clone()); }
                }
            }
        }
    }
    let _ = prefix_ok;
    fams.push(("F3 3 palavras", f3));

    let z32fams = [("radianos", lines(&format!("{d}/z32_radianos.txt"))), ("ingles comum", lines(&format!("{d}/z32_ingles.txt")))];
    let free: Vec<usize> = (0..32).filter(|p| !Z32_REP.contains(p)).collect();
    let mut rng = Rng(11);
    // mesmas posicoes falsas para todas as familias (comparabilidade)
    let fake: Vec<[usize; 5]> = (0..draws).map(|_| {
        let mut v = free.clone();
        for i in 0..5 { let j = i + (rng.next() % (v.len() - i) as u64) as usize; v.swap(i, j); }
        [v[0], v[1], v[2], v[3], v[4]]
    }).collect();

    for (zname, z32) in z32fams.iter() {
        println!("\n######## Z32 = {zname} ({} frases) ########", z32.len());
        println!("{:28} {:>6} {:>9} {:>11} {:>12} {:>8}  exemplos", "familia Z13", "erros", "Z13 cands", "sobrevivem", "acaso media", "p-valor");
        for (fname, set) in fams.iter() {
            for maxe in [0u32, 1] {
                let cands: Vec<&Vec<u8>> = set.iter().filter(|s| errs(s) <= maxe).collect();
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
                let mut ge = 0usize;
                let mut tot = 0f64;
                for fp in fake.iter() {
                    let c: u64 = z32.iter().map(|p| cnt[key(p, fp) as usize] as u64).sum();
                    tot += c as f64;
                    if c >= real { ge += 1; }
                }
                println!("{:28} {:>6} {:>9} {:>11} {:>12.2} {:>8.4}  {}", fname, format!("<={maxe}"), cands.len(), real,
                         tot / draws as f64, ge as f64 / draws as f64, ex.join("  ;  "));
            }
        }
    }
}
