//! Solver de substituicao homofonica: simulated annealing + quadrigramas, multithread.
//!
//! zsolve <quadgrams.bin> <modo> <cifra|@arquivo> [restarts] [iters] [t0] [w] [verdade|@arquivo]
//!   modo "kl":  score = soma(log10 q) - w * n * KL(freq || ingles)
//!   modo "ent": score = soma(q_pos) * H^w   (estilo AZdecrypt: n-gramas positivos x entropia)

use std::collections::HashMap;
use std::sync::Arc;
use std::thread;

const A: usize = 26;
const ENG: [f64; 26] = [
    0.0817, 0.0149, 0.0278, 0.0425, 0.1270, 0.0223, 0.0202, 0.0609, 0.0697, 0.0015, 0.0077,
    0.0403, 0.0241, 0.0675, 0.0751, 0.0193, 0.0010, 0.0599, 0.0633, 0.0906, 0.0276, 0.0098,
    0.0236, 0.0015, 0.0197, 0.0007,
];

#[derive(Clone, Copy, PartialEq)]
enum Mode {
    Kl,
    Ent,
    /// Ravi & Knight (2011): canal com prior de Dirichlet esparso (CRP), beta = 0.01.
    /// Com chave deterministica (cada simbolo -> 1 letra), o log P(c|p) da cifra inteira
    /// vira const + soma_p [lnG(beta) - lnG(beta + N_p)] sobre as letras usadas.
    Crp,
    /// Crp + dicionario de palavras: score = seg(pt) + w * quadrigramas - termo_canal.
    /// seg(pt) = melhor segmentacao em palavras (DP), cada palavra com
    /// log10(0.9*P_dic(palavra) + 0.1*P_letras(palavra)), como em Ravi & Knight 2011.
    Dict,
}

const MAXW: usize = 20;
const P_END: f64 = 0.2; // modelo geometrico de tamanho de palavra para P_letras

struct Trie {
    next: Vec<[u32; 26]>,
    logp: Vec<f32>, // log10 P_dic da palavra que termina neste no (NaN se nenhuma)
}

impl Trie {
    fn load(path: &str) -> Trie {
        let txt = std::fs::read_to_string(path).expect("nao li words.txt");
        let mut words: Vec<(Vec<u8>, f64)> = Vec::new();
        for l in txt.lines() {
            let mut it = l.split_whitespace();
            if let (Some(w), Some(c)) = (it.next(), it.next()) {
                words.push((w.bytes().map(|b| b - b'A').collect(), c.parse().unwrap()));
            }
        }
        let tot: f64 = words.iter().map(|w| w.1).sum();
        let mut t = Trie { next: vec![[0; 26]], logp: vec![f32::NAN] };
        for (w, c) in words {
            let mut node = 0usize;
            for &ch in &w {
                let nx = t.next[node][ch as usize];
                node = if nx == 0 {
                    t.next.push([0; 26]);
                    t.logp.push(f32::NAN);
                    let id = t.next.len() - 1;
                    t.next[node][ch as usize] = id as u32;
                    id
                } else {
                    nx as usize
                };
            }
            t.logp[node] = (c / tot).log10() as f32;
        }
        t
    }
}

const BETA: f64 = 0.01;

/// ln Gamma(x) via Lanczos (g=7, n=9), x > 0.
fn ln_gamma(x: f64) -> f64 {
    const G: [f64; 9] = [
        0.999_999_999_999_809_9, 676.520_368_121_885_1, -1_259.139_216_722_402_8,
        771.323_428_777_653_1, -176.615_029_162_140_6, 12.507_343_278_686_905,
        -0.138_571_095_265_720_12, 9.984_369_578_019_572e-6, 1.505_632_735_149_311_6e-7,
    ];
    if x < 0.5 {
        let pi = std::f64::consts::PI;
        return (pi / (pi * x).sin()).ln() - ln_gamma(1.0 - x);
    }
    let x = x - 1.0;
    let mut a = G[0];
    let t = x + 7.5;
    for (i, &g) in G.iter().enumerate().skip(1) {
        a += g / (x + i as f64);
    }
    0.5 * (2.0 * std::f64::consts::PI).ln() + (x + 0.5) * t.ln() - t + a.ln()
}

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        // xorshift64*
        self.0 ^= self.0 >> 12;
        self.0 ^= self.0 << 25;
        self.0 ^= self.0 >> 27;
        self.0.wrapping_mul(0x2545F4914F6CDD1D)
    }
    fn below(&mut self, n: usize) -> usize {
        (self.next() % n as u64) as usize
    }
    fn unit(&mut self) -> f64 {
        (self.next() >> 11) as f64 / (1u64 << 53) as f64
    }
}

struct Problem {
    ct: Vec<usize>,
    nsym: usize,
    positions: Vec<Vec<usize>>,
    affected: Vec<Vec<usize>>,
    qg: Arc<Vec<f32>>,
    mode: Mode,
    w: f64,
    lg: Vec<f64>, // lg[N] = lnGamma(BETA + N)
    lg_beta: f64,
    trie: Option<Arc<Trie>>,
}

impl Problem {
    fn new(cipher: &[u8], qg: Arc<Vec<f32>>, mode: Mode, w: f64) -> (Self, Vec<u8>) {
        let mut syms: Vec<u8> = cipher.to_vec();
        syms.sort();
        syms.dedup();
        let idx: HashMap<u8, usize> = syms.iter().enumerate().map(|(i, &s)| (s, i)).collect();
        let ct: Vec<usize> = cipher.iter().map(|c| idx[c]).collect();
        let n = ct.len();
        let nsym = syms.len();
        let mut positions = vec![Vec::new(); nsym];
        for (p, &c) in ct.iter().enumerate() {
            positions[c].push(p);
        }
        let affected = positions
            .iter()
            .map(|ps| {
                let mut v: Vec<usize> = ps
                    .iter()
                    .flat_map(|&p| p.saturating_sub(3)..=p.min(n.saturating_sub(4)))
                    .collect();
                v.sort();
                v.dedup();
                v
            })
            .collect();
        let lg = (0..=n).map(|k| ln_gamma(BETA + k as f64)).collect();
        let lg_beta = ln_gamma(BETA);
        let trie = if mode == Mode::Dict {
            Some(Arc::new(Trie::load(&std::env::var("ZWORDS").unwrap_or("words.txt".into()))))
        } else {
            None
        };
        (Problem { ct, nsym, positions, affected, qg, mode, w, lg, lg_beta, trie }, syms)
    }

    #[inline]
    fn q(&self, pt: &[u8], j: usize) -> f64 {
        let i = ((pt[j] as usize * A + pt[j + 1] as usize) * A + pt[j + 2] as usize) * A
            + pt[j + 3] as usize;
        self.qg[i] as f64
    }

    fn penalty_term(&self, cnt: &[usize; A]) -> f64 {
        let n = self.ct.len() as f64;
        match self.mode {
            Mode::Kl => {
                let kl: f64 = cnt
                    .iter()
                    .enumerate()
                    .filter(|(_, &c)| c > 0)
                    .map(|(i, &c)| {
                        let p = c as f64 / n;
                        p * (p / ENG[i]).log10()
                    })
                    .sum();
                self.w * n * kl
            }
            Mode::Ent => {
                // entropia de Shannon (bits) das letras do texto claro
                cnt.iter()
                    .filter(|&&c| c > 0)
                    .map(|&c| {
                        let p = c as f64 / n;
                        -p * p.log2()
                    })
                    .sum::<f64>()
                    .powf(self.w)
            }
            Mode::Crp | Mode::Dict => {
                let w = if self.mode == Mode::Dict { 1.0 } else { self.w };
                // termo = -w * log10 P(canal), para subtrair do score de quadrigramas
                let chan: f64 = cnt
                    .iter()
                    .filter(|&&c| c > 0)
                    .map(|&c| self.lg_beta - self.lg[c])
                    .sum();
                -w * chan / std::f64::consts::LN_10
            }
        }
    }

    #[inline]
    fn combine(&self, qsum: f64, term: f64) -> f64 {
        match self.mode {
            Mode::Kl | Mode::Crp => qsum - term,
            Mode::Dict => self.w * qsum - term,
            Mode::Ent => qsum * term,
        }
    }

    /// Melhor segmentacao em palavras: (score, posicoes de inicio de palavra).
    fn seg_full(&self, pt: &[u8]) -> (f64, Vec<usize>) {
        let t = self.trie.as_ref().unwrap();
        let n = pt.len();
        let mut best = vec![f64::NEG_INFINITY; n + 1];
        let mut back = vec![0usize; n + 1];
        best[0] = 0.0;
        let l_end = P_END.log10();
        let l_cont = (1.0 - P_END).log10();
        for j in 0..n {
            if best[j] == f64::NEG_INFINITY {
                continue;
            }
            let mut node = 0usize;
            let mut lc = l_end - l_cont; // log10 P_letras acumulado
            for i in j..(j + MAXW).min(n) {
                let ch = pt[i] as usize;
                lc += ENG[ch].log10() + l_cont;
                if node != usize::MAX {
                    let nx = t.next[node][ch];
                    node = if nx == 0 { usize::MAX } else { nx as usize };
                }
                let pc = 0.1 * 10f64.powf(lc);
                let p = if node != usize::MAX && !t.logp[node].is_nan() {
                    0.9 * 10f64.powf(t.logp[node] as f64) + pc
                } else {
                    pc
                };
                let cand = best[j] + p.log10();
                if cand > best[i + 1] {
                    best[i + 1] = cand;
                    back[i + 1] = j;
                }
            }
        }
        let mut starts = Vec::new();
        let mut i = n;
        while i > 0 {
            i = back[i];
            starts.push(i);
        }
        starts.reverse();
        (best[n], starts)
    }

    fn extra(&self, pt: &[u8]) -> f64 {
        if self.mode == Mode::Dict { self.seg_full(pt).0 } else { 0.0 }
    }

    /// Score de um texto claro completo (letras 0..25), mesmo objetivo da busca.
    fn score_pt(&self, pt: &[u8]) -> f64 {
        let mut cnt = [0usize; A];
        for &v in pt {
            cnt[v as usize] += 1;
        }
        let qsum: f64 = (0..pt.len().saturating_sub(3)).map(|j| self.q(pt, j)).sum();
        self.combine(qsum, self.penalty_term(&cnt)) + self.extra(pt)
    }

    fn run(&self, iters: usize, t0: f64, rng: &mut Rng) -> (f64, Vec<u8>) {
        let n = self.ct.len();
        let mut key: Vec<u8> = (0..self.nsym).map(|_| rng.below(A) as u8).collect();
        let mut pt: Vec<u8> = self.ct.iter().map(|&c| key[c]).collect();
        let mut cnt = [0usize; A];
        for &v in &pt {
            cnt[v as usize] += 1;
        }
        let mut qsum: f64 = (0..n.saturating_sub(3)).map(|j| self.q(&pt, j)).sum();
        let mut term = self.penalty_term(&cnt);
        let mut cur = self.combine(qsum, term) + self.extra(&pt);
        let (mut best, mut bkey) = (cur, key.clone());
        for it in 0..iters {
            let t = t0 * (1.0 - it as f64 / iters as f64) + 1e-3;
            let s = rng.below(self.nsym);
            let new = rng.below(A) as u8;
            let old = key[s];
            if new == old {
                continue;
            }
            let aff = &self.affected[s];
            let before: f64 = aff.iter().map(|&j| self.q(&pt, j)).sum();
            for &p in &self.positions[s] {
                pt[p] = new;
            }
            let after: f64 = aff.iter().map(|&j| self.q(&pt, j)).sum();
            let k = self.positions[s].len();
            cnt[old as usize] -= k;
            cnt[new as usize] += k;
            let nq = qsum + after - before;
            let nterm = self.penalty_term(&cnt);
            let ns = self.combine(nq, nterm) + self.extra(&pt);
            let delta = ns - cur;
            if delta >= 0.0 || rng.unit() < (delta / t).exp() {
                key[s] = new;
                qsum = nq;
                term = nterm;
                cur = ns;
                if cur > best {
                    best = cur;
                    bkey = key.clone();
                }
            } else {
                cnt[old as usize] += k;
                cnt[new as usize] -= k;
                for &p in &self.positions[s] {
                    pt[p] = old;
                }
            }
        }
        let _ = term;
        (best, self.ct.iter().map(|&c| b'A' + bkey[c]).collect())
    }
}

fn load_qg(path: &str, mode: Mode) -> Vec<f32> {
    let bytes = std::fs::read(path).expect("nao li quadgrams.bin");
    let mut v: Vec<f32> = bytes
        .chunks_exact(4)
        .map(|b| f32::from_le_bytes([b[0], b[1], b[2], b[3]]))
        .collect();
    assert_eq!(v.len(), A.pow(4));
    if mode == Mode::Ent {
        // AZdecrypt usa valores positivos: desloca log10 para >= 0
        let mn = v.iter().cloned().fold(f32::INFINITY, f32::min);
        for x in v.iter_mut() {
            *x -= mn;
        }
    }
    v
}

fn typ_transform(v: &mut [f32], ca: f32, cl: f32) {
    for ctx in 0..A * A * A {
        let row = &mut v[ctx * A..ctx * A + A];
        let p: Vec<f64> = row.iter().map(|&x| 10f64.powf(x as f64)).collect();
        let z: f64 = p.iter().sum();
        let h: f64 = p.iter().map(|&x| { let c = x / z; -c * c.log10() }).sum();
        for d in 0..A {
            let info = -(p[d] / z).log10();
            row[d] = ca * row[d] - cl * (info - h).abs() as f32;
        }
    }
}

fn arg_text(s: &str) -> Vec<u8> {
    let raw = if let Some(p) = s.strip_prefix('@') {
        std::fs::read_to_string(p).expect("nao li arquivo")
    } else {
        s.to_string()
    };
    raw.trim().bytes().filter(|b| !b.is_ascii_whitespace()).collect()
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    if a.len() < 4 {
        eprintln!("uso: zsolve <quadgrams.bin> <kl|ent> <cifra|@arq> [restarts] [iters] [t0] [w] [verdade|@arq]");
        std::process::exit(1);
    }
    let mode = match a[2].as_str() {
        "ent" => Mode::Ent,
        "crp" => Mode::Crp,
        "dict" => Mode::Dict,
        _ => Mode::Kl,
    };
    let cipher = arg_text(&a[3]);
    let restarts: usize = a.get(4).map_or(200, |x| x.parse().unwrap());
    let iters: usize = a.get(5).map_or(0, |x| x.parse().unwrap());
    let t0: f64 = a.get(6).map_or(3.0, |x| x.parse().unwrap());
    let w: f64 = a.get(7).map_or(if mode == Mode::Kl { 4.0 } else { 1.0 }, |x| x.parse().unwrap());
    let truth: Option<Vec<u8>> = a.get(8).map(|x| arg_text(x));

    let mut qgv = load_qg(&a[1], mode);
    if a[2] == "typ" {
        // tipicidade local (Meister et al. 2022): penaliza a distancia entre a surpresa da
        // 4a letra dado o contexto de 3 e a entropia condicional esperada nesse contexto.
        // tabela nova = ZTYP_A * log10 p(abcd) - ZTYP_L * |(-log10 p(d|abc)) - H10(.|abc)|
        let ca: f32 = std::env::var("ZTYP_A").ok().and_then(|x| x.parse().ok()).unwrap_or(1.0);
        let cl: f32 = std::env::var("ZTYP_L").ok().and_then(|x| x.parse().ok()).unwrap_or(1.0);
        typ_transform(&mut qgv, ca, cl);
    }
    let qg = Arc::new(qgv);
    let (prob, syms) = Problem::new(&cipher, qg, mode, w);
    let iters = if iters == 0 { (400 * prob.nsym).max(20000) } else { iters };
    let prob = Arc::new(prob);

    let nth = thread::available_parallelism().map_or(4, |n| n.get());
    let start = std::time::Instant::now();
    let handles: Vec<_> = (0..nth)
        .map(|tid| {
            let prob = Arc::clone(&prob);
            thread::spawn(move || {
                let mut rng = Rng(0x9E3779B97F4A7C15 ^ ((tid as u64 + 1) * 0x1234567));
                let mut out = Vec::new();
                let mut r = tid;
                while r < restarts {
                    out.push(prob.run(iters, t0, &mut rng));
                    r += nth;
                }
                out
            })
        })
        .collect();
    let mut res: HashMap<Vec<u8>, f64> = HashMap::new();
    for h in handles {
        for (sc, pt) in h.join().unwrap() {
            let e = res.entry(pt).or_insert(f64::NEG_INFINITY);
            if sc > *e {
                *e = sc;
            }
        }
    }
    let el = start.elapsed().as_secs_f64();
    let mut ranked: Vec<_> = res.into_iter().collect();
    ranked.sort_by(|x, y| y.1.partial_cmp(&x.1).unwrap());

    println!(
        "{} chars, {} simbolos, modo {}, w={}, t0={}, {} restarts x {} iters, {} threads, {:.2}s",
        cipher.len(), syms.len(), a[2], w, t0, restarts, iters, nth, el
    );
    if let Some(t) = &truth {
        let tp: Vec<u8> = t.iter().map(|b| b - b'A').collect();
        println!("VERDADE {:.3}", prob.score_pt(&tp));
    }
    let top: usize = std::env::var("ZTOP").ok().and_then(|v| v.parse().ok()).unwrap_or(15);
    for (pt, sc) in ranked.iter().take(top) {
        let s = String::from_utf8_lossy(pt);
        match &truth {
            Some(t) => {
                let acc = pt.iter().zip(t).filter(|(x, y)| x == y).count() as f64 / t.len() as f64;
                println!("{:12.3}  {:5.1}%  {}", sc, acc * 100.0, s);
            }
            None => {
                let shown = if prob.mode == Mode::Dict {
                    let st = prob.seg_full(&pt.iter().map(|b| b - b'A').collect::<Vec<u8>>()).1;
                    let mut o = String::new();
                    for (i, ch) in s.chars().enumerate() {
                        if i > 0 && st.contains(&i) { o.push(' '); }
                        o.push(ch);
                    }
                    o
                } else { s.to_string() };
                println!("{:12.3}  {}", sc, shown)
            }
        }
    }
}
