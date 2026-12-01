//! dos: densidade de estados (Wang-Landau) do espaco de chaves de uma cifra homofonica.
//!
//! Pergunta: quantas chaves (= textos claros distintos, pois todo simbolo aparece na cifra)
//! tem pontuacao de n-gramas >= E? Com E = pontuacao tipica de um texto verdadeiro,
//! N(>=E) e o numero de "solucoes tao inglesas quanto a verdade".
//!
//! Modelos: <arq>.bin = tabela f32 26^n (log10, nosso quadgrams.bin);
//!          <arq>.txt = formato texto do AZdecrypt ("ABCDE 50", valores maiores = mais frequente).
//!
//! dos exact <modelo> <cifra> <binw>                       enumeracao completa (so cifras pequenas)
//! dos wl    <modelo> <cifra> <binw> [seed] [lnf_final]    Wang-Landau 1/t
//! dos truth <modelo> <corpus.txt> <L> <amostras> [seed]   pontuacao de janelas reais de L letras
//! dos score <modelo> <texto>
use std::collections::HashMap;

const A: usize = 26;

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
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

struct Model {
    n: usize,
    t: Vec<f32>,
}

fn load_model(path: &str) -> Model {
    if path.ends_with(".bin") {
        let b = std::fs::read(path).expect("nao li modelo");
        let t: Vec<f32> = b.chunks_exact(4).map(|c| f32::from_le_bytes([c[0], c[1], c[2], c[3]])).collect();
        let n = (1..=6).find(|&k| A.pow(k as u32) == t.len()).expect("tamanho de tabela invalido");
        Model { n, t }
    } else {
        let s = std::fs::read(path).expect("nao li modelo");
        // tokens: n letras maiusculas, espacos, numero
        let mut entries: Vec<(Vec<u8>, f32)> = Vec::new();
        let mut i = 0;
        while i < s.len() {
            if s[i].is_ascii_uppercase() {
                let j0 = i;
                while i < s.len() && s[i].is_ascii_uppercase() {
                    i += 1;
                }
                let word = s[j0..i].to_vec();
                while i < s.len() && s[i] == b' ' {
                    i += 1;
                }
                let k0 = i;
                while i < s.len() && s[i].is_ascii_digit() {
                    i += 1;
                }
                if k0 < i {
                    let v: f32 = std::str::from_utf8(&s[k0..i]).unwrap().parse().unwrap();
                    entries.push((word, v));
                }
            } else {
                i += 1;
            }
        }
        let n = entries[0].0.len();
        let mut t = vec![0f32; A.pow(n as u32)];
        for (w, v) in entries {
            if w.len() != n {
                continue;
            }
            let mut idx = 0;
            for &c in &w {
                idx = idx * A + (c - b'A') as usize;
            }
            t[idx] = v;
        }
        Model { n, t }
    }
}

struct Problem {
    ct: Vec<usize>,
    nsym: usize,
    affected: Vec<Vec<usize>>,
    nw: usize,
}

impl Problem {
    fn new(cipher: &[u8], n: usize) -> Self {
        let mut syms: Vec<u8> = cipher.to_vec();
        syms.sort();
        syms.dedup();
        let idx: HashMap<u8, usize> = syms.iter().enumerate().map(|(i, &s)| (s, i)).collect();
        let ct: Vec<usize> = cipher.iter().map(|c| idx[c]).collect();
        let nw = ct.len() + 1 - n;
        let mut affected = vec![Vec::new(); syms.len()];
        for w in 0..nw {
            for k in 0..n {
                affected[ct[w + k]].push(w);
            }
        }
        for v in affected.iter_mut() {
            v.sort();
            v.dedup();
        }
        Problem { ct, nsym: syms.len(), affected, nw }
    }
    #[inline]
    fn win(&self, m: &Model, key: &[u8], w: usize) -> f64 {
        let mut idx = 0;
        for k in 0..m.n {
            idx = idx * A + key[self.ct[w + k]] as usize;
        }
        m.t[idx] as f64
    }
    fn energy(&self, m: &Model, key: &[u8]) -> f64 {
        (0..self.nw).map(|w| self.win(m, key, w)).sum()
    }
    /// muda key[s] para c e devolve o delta de energia
    fn change(&self, m: &Model, key: &mut [u8], s: usize, c: u8) -> f64 {
        let old: f64 = self.affected[s].iter().map(|&w| self.win(m, key, w)).sum();
        key[s] = c;
        let new: f64 = self.affected[s].iter().map(|&w| self.win(m, key, w)).sum();
        new - old
    }
}

fn text_energy(m: &Model, pt: &[u8]) -> f64 {
    (0..=pt.len() - m.n)
        .map(|j| {
            let mut idx = 0;
            for k in 0..m.n {
                idx = idx * A + (pt[j + k] - b'A') as usize;
            }
            m.t[idx] as f64
        })
        .sum()
}

fn arg_text(s: &str) -> Vec<u8> {
    let raw = if let Some(p) = s.strip_prefix('@') { std::fs::read_to_string(p).expect("nao li arquivo") } else { s.to_string() };
    raw.trim().bytes().filter(|b| !b.is_ascii_whitespace()).collect()
}

fn logsumexp(v: &[f64]) -> f64 {
    let mx = v.iter().cloned().filter(|x| x.is_finite()).fold(f64::NEG_INFINITY, f64::max);
    mx + v.iter().filter(|x| x.is_finite()).map(|x| (x - mx).exp()).sum::<f64>().ln()
}

/// imprime, por bin, log10 N(bin) e log10 N(>= borda inferior)
fn report(emin: f64, binw: f64, ln_n: &[f64]) {
    let l10 = std::f64::consts::LN_10;
    println!("{:>10} {:>12} {:>12}", "E_min_bin", "log10N(bin)", "log10N(>=E)");
    for b in 0..ln_n.len() {
        if !ln_n[b].is_finite() {
            continue;
        }
        let tail = logsumexp(&ln_n[b..]);
        println!("{:10.2} {:12.3} {:12.3}", emin + b as f64 * binw, ln_n[b] / l10, tail / l10);
    }
}

fn exact(m: &Model, p: &Problem, binw: f64) {
    assert!(p.nsym <= 6, "muitos simbolos para enumerar");
    let total = A.pow(p.nsym as u32);
    let mut es = Vec::with_capacity(total);
    let mut key = vec![0u8; p.nsym];
    for code in 0..total {
        let mut c = code;
        for s in 0..p.nsym {
            key[s] = (c % A) as u8;
            c /= A;
        }
        es.push(p.energy(m, &key));
    }
    let emin = es.iter().cloned().fold(f64::INFINITY, f64::min);
    let emax = es.iter().cloned().fold(f64::NEG_INFINITY, f64::max);
    let nb = ((emax - emin) / binw) as usize + 1;
    let mut h = vec![0f64; nb];
    for e in es {
        h[((e - emin) / binw) as usize] += 1.0;
    }
    let ln_n: Vec<f64> = h.iter().map(|&x| if x > 0.0 { x.ln() } else { f64::NEG_INFINITY }).collect();
    println!("# exato: {} chaves, E em [{:.2}, {:.2}]", total, emin, emax);
    report(emin, binw, &ln_n);
}

fn wl(m: &Model, p: &Problem, binw: f64, seed: u64, lnf_final: f64) {
    let mut rng = Rng(seed.wrapping_mul(0x9E3779B97F4A7C15) | 1);
    let ns = p.nsym;
    let rand_key = |rng: &mut Rng| -> Vec<u8> { (0..ns).map(|_| rng.below(A) as u8).collect() };

    // 1) amostragem uniforme: corte inferior e fracao do espaco acima dele
    let nsamp = 200_000;
    let mut es: Vec<f64> = (0..nsamp).map(|_| { let k = rand_key(&mut rng); p.energy(m, &k) }).collect();
    es.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let ecut = es[nsamp / 100]; // percentil 1
    let p_in = es.iter().filter(|&&e| e >= ecut).count() as f64 / nsamp as f64;

    // 2) recozimento para achar o topo
    let mut ebest = f64::NEG_INFINITY;
    for _ in 0..20 {
        let mut key = rand_key(&mut rng);
        let mut e = p.energy(m, &key);
        let iters = 400_000;
        let scale = (es[nsamp / 2] - es[nsamp / 10]).abs().max(1.0) / p.nw as f64 * 4.0;
        for it in 0..iters {
            let t = scale * (1.0 - it as f64 / iters as f64) + 1e-3;
            let s = rng.below(ns);
            let old = key[s];
            let d = p.change(m, &mut key, s, rng.below(A) as u8);
            if d >= 0.0 || rng.unit() < (d / t).exp() {
                e += d;
            } else {
                key[s] = old;
            }
            if e > ebest {
                ebest = e;
            }
        }
    }
    let emin = ecut;
    let emax = ebest + 0.25 * (ebest - ecut); // margem para estados acima do melhor achado
    let nb = ((emax - emin) / binw) as usize + 1;
    eprintln!("# nsym={} janelas={} corte={:.2} (p_in={:.4}) melhor_SA={:.2} bins={}", ns, p.nw, ecut, p_in, ebest, nb);

    // 3) Wang-Landau com troca para 1/t (Belardinelli-Pereyra)
    let mut lng = vec![0f64; nb];
    let mut h = vec![0u64; nb];
    let mut seen = vec![false; nb];
    let mut key = loop {
        let k = rand_key(&mut rng);
        if p.energy(m, &k) >= emin { break k; }
    };
    let mut e = p.energy(m, &key);
    let bin = |e: f64| ((e - emin) / binw) as usize;
    let mut b = bin(e);
    let mut lnf = 1.0f64;
    let mut one_over_t = false;
    let mut step: u64 = 0;
    let check = 20_000 * nb as u64;
    let mut nseen_last = 0usize;
    let mut nseen = 0usize;
    loop {
        step += 1;
        let s = rng.below(ns);
        let old = key[s];
        let c = rng.below(A) as u8;
        let d = p.change(m, &mut key, s, c);
        let en = e + d;
        if en < emin || en >= emax {
            key[s] = old;
        } else {
            let bn = bin(en);
            if lng[b] - lng[bn] >= 0.0 || rng.unit() < (lng[b] - lng[bn]).exp() {
                e = en;
                b = bn;
            } else {
                key[s] = old;
            }
        }
        lng[b] += lnf;
        h[b] += 1;
        if !seen[b] {
            seen[b] = true;
            nseen += 1;
        }
        if one_over_t {
            lnf = nseen as f64 / step as f64;
            if lnf < lnf_final {
                break;
            }
        } else if step % check == 0 {
            let vis: Vec<u64> = (0..nb).filter(|&i| seen[i]).map(|i| h[i]).collect();
            let mean = vis.iter().sum::<u64>() as f64 / vis.len() as f64;
            let mn = *vis.iter().min().unwrap() as f64;
            if mn > 0.8 * mean && nseen == nseen_last {
                lnf /= 2.0;
                h.iter_mut().for_each(|x| *x = 0);
                eprintln!("#   passo {:>12}  lnf={:.2e}  bins visitados={}", step, lnf, nseen);
                if lnf < nseen as f64 / step as f64 {
                    one_over_t = true;
                    eprintln!("#   -> regime 1/t");
                }
            }
            nseen_last = nseen;
        }
    }
    // normaliza: soma dos estados no intervalo = p_in * 26^nsym
    for i in 0..nb {
        if !seen[i] {
            lng[i] = f64::NEG_INFINITY;
        }
    }
    let z = logsumexp(&lng);
    let ln_total = p_in.ln() + ns as f64 * (A as f64).ln();
    let ln_n: Vec<f64> = lng.iter().map(|&x| x - z + ln_total).collect();
    println!("# WL: {} passos, nsym={}, log10 total chaves = {:.2}, melhor SA = {:.2}", step, ns, ns as f64 * (A as f64).log10(), ebest);
    report(emin, binw, &ln_n);
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let m = load_model(&a[2]);
    eprintln!("# modelo: {}-gramas", m.n);
    match a[1].as_str() {
        "exact" => {
            let p = Problem::new(&arg_text(&a[3]), m.n);
            exact(&m, &p, a[4].parse().unwrap());
        }
        "wl" => {
            let p = Problem::new(&arg_text(&a[3]), m.n);
            let seed = a.get(5).map(|x| x.parse().unwrap()).unwrap_or(1);
            let lf = a.get(6).map(|x| x.parse().unwrap()).unwrap_or(1e-6);
            wl(&m, &p, a[4].parse().unwrap(), seed, lf);
        }
        "score" => println!("{:.3}", text_energy(&m, &arg_text(&a[3]))),
        "truth" => {
            let t = std::fs::read_to_string(&a[3]).expect("corpus");
            let (s, e) = (t.find("*** START").unwrap_or(0), t.find("*** END").unwrap_or(t.len()));
            let letters: Vec<u8> = t[s..e].bytes().filter(|b| b.is_ascii_alphabetic()).map(|b| b.to_ascii_uppercase()).collect();
            let l: usize = a[4].parse().unwrap();
            let k: usize = a[5].parse().unwrap();
            let mut rng = Rng(a.get(6).map(|x| x.parse().unwrap()).unwrap_or(7u64) | 1);
            let mut v: Vec<f64> = (0..k).map(|_| { let i = rng.below(letters.len() - l); text_energy(&m, &letters[i..i + l]) }).collect();
            v.sort_by(|a, b| a.partial_cmp(b).unwrap());
            let q = |f: f64| v[((k - 1) as f64 * f) as usize];
            println!("p10 {:.2} p50 {:.2} p90 {:.2} max {:.2}", q(0.1), q(0.5), q(0.9), v[k - 1]);
        }
        _ => panic!("modo desconhecido"),
    }
}
