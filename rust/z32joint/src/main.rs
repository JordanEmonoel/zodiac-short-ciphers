//! Modelo CONJUNTO para o Z32 sob a hipotese do mapa — versao 2 (PRE-REGISTRADA antes de ver os resultados).
//!
//! Cada frase candidata p recebe a verossimilhanca exata L(p) = P(padrao de repeticoes do Z32 | p, cifrador), com o
//! cifrador do Zodiaco: chave homofonica (n. de homofonos por letra = chave do Z408, do Z340, D'Hondt 54 ou 63; peso
//! igual), rodizio c e "preguica" s com o prior MEDIDO no Z408/Z340 (encipherer_fit.py; mistura 50/50), erro e = 0,02.
//! Pesos de frase (prior), tres versoes fixadas antes: uniforme por derivacao; quadrigramas; Qwen2.5-1.5B.
//!
//! Validacoes:
//!  A) no modelo (teste de bug/calibracao): frase da gramatica cifrada pelo modelo; bits ganhos, posicao da verdade,
//!     uniformidade do posto (calibracao por simulacao) e cobertura das listas de 50% / 90% de probabilidade.
//!  B) fora do modelo: janelas reais de 32 do Z408 / Z340 (ordem ESCRITA = ordem em que ele cifrou) contra trechos de
//!     ingles com as mesmas repeticoes; chave E comportamento da propria cifra excluidos (Z408 avaliado com o c do Z340
//!     e vice-versa). Bits ganhos, verdade no top 10%, cobertura da lista de 90%.
//! Modos:
//!   z32joint cands <saida.tsv>
//!   z32joint run <corpus> <keycounts> <pairs> <cands.tsv> <pesos.tsv> <prior_mix> <prior_408> <prior_340> <sims_A> <reservatorio>
use std::collections::HashMap;
use std::env;
use std::fs;
use std::sync::Arc;

const Z32: &[u8] = b"C9J|#Ok[AMf8?ORTGX6FDVj%HCELzPW9";
const E_ERR: f64 = 0.02;
const DEC: f64 = 16.9;
// escala real do papel medida com regua em 01/12/2026: ~7,0-7,2 mi/pol (o mapa imprime "approx 6.4"); ZMI sobrescreve
fn mi_per_in() -> f64 { env::var("ZMI").ok().and_then(|s| s.parse().ok()).unwrap_or(7.1) }
const D0: (f64, f64) = (37.8816, -121.9142);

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
fn pairs_of(iso: &[u8]) -> Vec<(usize, usize)> {
    let mut v = Vec::new();
    for i in 0..iso.len() { for j in i + 1..iso.len() { if iso[i] == iso[j] { v.push((i, j)); } } }
    v
}
fn loose(p: &[u8], pr: &[(usize, usize)]) -> bool { pr.iter().all(|&(a, b)| p[a] == p[b]) }

// ------------------------------------------------------------------ gramatica ampliada (igual a versao 1)
const UN: [&str; 21] = ["ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE", "TEN", "ELEVEN", "TWELVE",
    "THIRTEEN", "FOURTEEN", "FIFTEEN", "SIXTEEN", "SEVENTEEN", "EIGHTEEN", "NINETEEN", "TWENTY"];
fn fracs() -> Vec<(String, f64)> {
    let mut v: Vec<(String, f64)> = vec![("".into(), 0.0), ("ANDAHALF".into(), 0.5), ("ANDONEHALF".into(), 0.5), ("ANDAQUARTER".into(), 0.25),
        ("ANDONEQUARTER".into(), 0.25), ("ANDTHREEQUARTERS".into(), 0.75), ("ANDANEIGHTH".into(), 0.125), ("ANDONEEIGHTH".into(), 0.125)];
    for k in [3usize, 5, 7] { v.push((format!("AND{}EIGHTHS", UN[k]), k as f64 / 8.0)); }
    for d in 1..10 { v.push((format!("POINT{}", UN[d]), d as f64 / 10.0)); }
    v
}
fn numbers(maxn: usize, frac_upto: usize) -> Vec<(String, f64)> {
    let mut out: Vec<(String, f64)> = vec![("AHALF".into(), 0.5), ("ONEHALF".into(), 0.5), ("HALF".into(), 0.5), ("AQUARTER".into(), 0.25),
        ("THREEQUARTERS".into(), 0.75), ("THREEEIGHTHS".into(), 0.375), ("FIVEEIGHTHS".into(), 0.625), ("SEVENEIGHTHS".into(), 0.875),
        ("ONEEIGHTH".into(), 0.125)];
    for n in 0..=maxn { for (s, v) in fracs() {
        if n == 0 && !s.is_empty() { continue; }
        if n > frac_upto && !s.is_empty() { continue; }
        out.push((format!("{}{}", UN[n], s), n as f64 + v));
    } }
    out
}
const PRE: [&str; 42] = ["", "THE", "BOMB", "THEBOMB", "THEBOMBIS", "BOMBIS", "ITIS", "IT", "IS", "AT", "GO", "DIG", "DIGAT", "SET",
    "SETAT", "FIND", "FINDIT", "LOOK", "LOOKAT", "FROMDIABLO", "FROMMTDIABLO", "FROMMOUNTDIABLO", "MTDIABLO",
    "DIABLO", "ITSAT", "ITISAT", "BURIEDAT", "BURIED", "PLANTED", "HIDDEN", "HIDDENAT", "LOCATEDAT", "GOTO",
    "GOOUT", "WALK", "MEASURE", "COUNT", "GOALONG", "BOMBAT", "THEBOMBAT", "ITSBURIED", "ITSBURIEDAT"];
const JOIN: [&str; 7] = ["", "AND", "THEN", "PLUS", "AT", "BY", "ALONG"];
const SUF: [&str; 26] = ["", "ALONG", "OUT", "OUTWARD", "AWAY", "FROMDIABLO", "FROMMTDIABLO", "FROMCENTER", "FROMTHECENTER", "FROMZERO",
    "ALONGRADIAN", "ALONGTHERADIAN", "ALONGTHERADIANS", "ONTHEMAP", "ONMAP", "DIGTHERE", "DIGHERE", "THERE", "HERE",
    "OUTWARDS", "ALONGIT", "ALONGTHATLINE", "ALONGTHELINE", "FROMTHEPEAK", "FROMTHETOP", "FROMMTN"];
const MID2: [&str; 10] = ["", "ALONG", "ON", "AT", "OUT", "ALONGTHE", "OUTALONG", "OUTON", "BY", "AND"];

fn dir_pieces() -> Vec<(Vec<u8>, f64, u8)> {
    let mut v = Vec::new();
    for (s, x) in numbers(12, 6) {
        if x > 12.0 { continue; }
        for u in ["RADIANS", "RADIAN", "RAD", "RADS"] {
            v.push((format!("{s}{u}").into_bytes(), x, 0));
            v.push((format!("{u}{s}").into_bytes(), x, 0));
        }
        if x >= 1.0 && x.fract() == 0.0 { v.push((format!("{s}OCLOCK").into_bytes(), x, 1)); }
    }
    v
}
fn dist_pieces() -> Vec<(Vec<u8>, f64)> {
    let mut v = Vec::new();
    for (s, x) in numbers(20, 20) {
        if !(x > 0.0 && x <= 20.0) { continue; }
        for u in ["INCHES", "INCH", "IN", "INS"] {
            v.push((format!("{s}{u}").into_bytes(), x));
            v.push((format!("{u}{s}").into_bytes(), x));
        }
    }
    v
}
fn gen<F: FnMut(&[u8], f64, u8, f64)>(mut cb: F) {
    let dp = dir_pieces();
    let ip = dist_pieces();
    let mut d_by: HashMap<usize, Vec<usize>> = HashMap::new();
    for (i, d) in dp.iter().enumerate() { d_by.entry(d.0.len()).or_default().push(i); }
    let mut i_by: HashMap<usize, Vec<usize>> = HashMap::new();
    for (i, d) in ip.iter().enumerate() { i_by.entry(d.0.len()).or_default().push(i); }
    let mut lens: Vec<usize> = d_by.keys().cloned().collect();
    lens.sort();
    let mut buf: Vec<u8> = Vec::with_capacity(40);
    for p in PRE { for x in SUF {
        for (order, mids) in [(0u8, &JOIN[..]), (1u8, &MID2[..])] { for j in mids.iter() {
            let base = p.len() + x.len() + j.len();
            if base >= 32 { continue; }
            let rest = 32 - base;
            for &ld in lens.iter() {
                if ld >= rest { continue; }
                let Some(il) = i_by.get(&(rest - ld)) else { continue };
                for &di in d_by[&ld].iter() { for &ii in il {
                    let (ds, dv, dk) = (&dp[di].0, dp[di].1, dp[di].2);
                    let (is_, iv) = (&ip[ii].0, ip[ii].1);
                    buf.clear();
                    buf.extend_from_slice(p.as_bytes());
                    if order == 0 { buf.extend_from_slice(ds); buf.extend_from_slice(j.as_bytes()); buf.extend_from_slice(is_); }
                    else { buf.extend_from_slice(is_); buf.extend_from_slice(j.as_bytes()); buf.extend_from_slice(ds); }
                    buf.extend_from_slice(x.as_bytes());
                    cb(&buf, dv, dk, iv);
                } }
            }
        } }
    } }
}

// ------------------------------------------------------------------ verossimilhanca exata
#[derive(Clone)]
struct Theta { h: [usize; 26], c: f64, s: f64, w: f64 }

fn letter_prob(h: usize, c: f64, s: f64, g: &[u8], multi: &[bool]) -> f64 {
    fn rec(k: usize, q: usize, mask: u32, asg: &mut [i8; 32], h: usize, c: f64, s: f64, g: &[u8], multi: &[bool],
           memo: &mut HashMap<(usize, usize, u32, [i8; 32]), f64>) -> f64 {
        if k == g.len() { return 1.0; }
        let key = (k, q, mask, *asg);
        if let Some(&v) = memo.get(&key) { return v; }
        let mut tot = 0.0;
        for q2 in 0..h {
            let t = if k == 0 { if q2 == 0 { 1.0 } else { 0.0 } } else {
                s * (q2 == q) as u8 as f64 + (1.0 - s) * c * (q2 == (q + 1) % h) as u8 as f64 + (1.0 - s) * (1.0 - c) / h as f64
            };
            if t == 0.0 { continue; }
            let gi = g[k] as usize;
            if !multi[gi] { tot += t * E_ERR * rec(k + 1, q2, mask, asg, h, c, s, g, multi, memo); }
            let ok_assigned = asg[gi] >= 0 && asg[gi] as usize == q2;
            let ok_new = asg[gi] < 0 && (mask >> q2) & 1 == 0;
            if ok_assigned { tot += t * (1.0 - E_ERR) * rec(k + 1, q2, mask, asg, h, c, s, g, multi, memo); }
            else if ok_new {
                asg[gi] = q2 as i8;
                tot += t * (1.0 - E_ERR) * rec(k + 1, q2, mask | (1 << q2), asg, h, c, s, g, multi, memo);
                asg[gi] = -1;
            }
        }
        memo.insert(key, tot);
        tot
    }
    let mut memo = HashMap::new();
    let mut asg = [-1i8; 32];
    rec(0, 0, 0, &mut asg, h, c, s, g, multi, &mut memo)
}

struct Model { thetas: Vec<Theta>, logw: Vec<f64>, cache: HashMap<Vec<u8>, f64> }
impl Model {
    fn new(thetas: Vec<Theta>) -> Model {
        let z: f64 = thetas.iter().map(|t| t.w).sum();
        let logw = thetas.iter().map(|t| (t.w / z).ln()).collect();
        Model { thetas, logw, cache: HashMap::new() }
    }
    fn loglik(&mut self, p: &[u8], iso: &[u8]) -> f64 {
        let mut pats: Vec<(usize, Vec<u8>, Vec<bool>)> = Vec::new();
        for l in 0..26u8 {
            let occ: Vec<usize> = (0..p.len()).filter(|&i| p[i] - b'A' == l).collect();
            if occ.is_empty() { continue; }
            let ids: Vec<u16> = occ.iter().map(|&i| iso[i] as u16).collect();
            let cg = canon(&ids);
            let ng = *cg.iter().max().unwrap() as usize + 1;
            let mut cnt = vec![0usize; ng];
            for &x in cg.iter() { cnt[x as usize] += 1; }
            pats.push((l as usize, cg, cnt.iter().map(|&n| n > 1).collect()));
        }
        let mut acc: Vec<f64> = Vec::with_capacity(self.thetas.len());
        for ti in 0..self.thetas.len() {
            let mut lg = self.logw[ti];
            for (l, g, multi) in pats.iter() {
                let th = &self.thetas[ti];
                let h = th.h[*l].max(1).min(15);
                let mut key = vec![(ti >> 8) as u8, ti as u8, h as u8];
                key.extend_from_slice(g);
                let v = match self.cache.get(&key) { Some(&v) => v, None => {
                    let v = letter_prob(h, th.c, th.s, g, multi).max(1e-300).ln();
                    self.cache.insert(key, v);
                    v
                } };
                lg += v;
            }
            acc.push(lg);
        }
        let m = acc.iter().cloned().fold(f64::NEG_INFINITY, f64::max);
        m + acc.iter().map(|x| (x - m).exp()).sum::<f64>().ln()
    }
}

fn dhondt(k: usize, freq: &[f64; 26]) -> [usize; 26] {
    let mut h = [1usize; 26];
    for _ in 26..k {
        let b = (0..26).max_by(|&a, &b| (freq[a] / h[a] as f64).partial_cmp(&(freq[b] / h[b] as f64)).unwrap()).unwrap();
        h[b] += 1;
    }
    h
}
fn read_prior(path: &str) -> Vec<(f64, f64, f64)> {
    fs::read_to_string(path).unwrap().lines().filter(|l| !l.starts_with('#') && !l.trim().is_empty())
        .map(|l| { let t: Vec<f64> = l.split_whitespace().map(|x| x.parse().unwrap()).collect(); (t[0], t[1], t[2]) }).collect()
}
fn thetas(keys: &[[usize; 26]], prior: &[(f64, f64, f64)]) -> Vec<Theta> {
    let mut v = Vec::new();
    for k in keys { for &(c, s, w) in prior { v.push(Theta { h: *k, c, s, w: w / keys.len() as f64 }); } }
    v
}
fn encipher(p: &[u8], h: &[usize; 26], c: f64, r: &mut Rng) -> Vec<u16> {
    let mut base = [0usize; 26];
    let mut tot = 0;
    for l in 0..26 { base[l] = tot; tot += h[l].max(1); }
    let mut st: [i32; 26] = [-1; 26];
    p.iter().map(|&ch| {
        let l = (ch - b'A') as usize;
        let hl = h[l].max(1);
        let q = if st[l] < 0 { r.below(hl) } else if r.f() < c { (st[l] as usize + 1) % hl } else { r.below(hl) };
        st[l] = q as i32;
        if r.f() < E_ERR { r.below(tot) as u16 } else { (base[l] + q) as u16 }
    }).collect()
}
/// posterior normalizado a partir de log-verossimilhanca + log-prior
fn post_of(ll: &[f64], lp: &[f64]) -> Vec<f64> {
    let t: Vec<f64> = ll.iter().zip(lp).map(|(a, b)| a + b).collect();
    let m = t.iter().cloned().fold(f64::NEG_INFINITY, f64::max);
    let u: Vec<f64> = t.iter().map(|x| (x - m).exp()).collect();
    let z: f64 = u.iter().sum();
    u.iter().map(|x| x / z).collect()
}
fn eff_n(p: &[f64]) -> f64 { (-p.iter().filter(|&&x| x > 0.0).map(|x| x * x.log2()).sum::<f64>()).exp2() }
/// tamanho do menor conjunto de maior probabilidade com massa >= q, e se contem o indice t
fn hpd(p: &[f64], q: f64, t: Option<usize>) -> (usize, bool) {
    let mut idx: Vec<usize> = (0..p.len()).collect();
    idx.sort_by(|&a, &b| p[b].partial_cmp(&p[a]).unwrap());
    let mut acc = 0.0;
    let mut n = 0;
    let mut has = false;
    for &i in idx.iter() {
        if acc >= q { break; }
        acc += p[i];
        n += 1;
        if Some(i) == t { has = true; }
    }
    (n, has)
}
fn where_(dir: f64, kind: u8, inch: f64) -> (f64, f64) {
    let deg = if kind == 1 { dir * 30.0 } else { dir.to_degrees() };
    let brg = (deg + DEC).to_radians();
    let d = inch * mi_per_in() / 69.0;
    (D0.0 + d * brg.cos(), D0.1 + d * brg.sin() / D0.0.to_radians().cos())
}

fn main() {
    let a: Vec<String> = env::args().collect();
    let z32iso = canon(&Z32.iter().map(|&x| x as u16).collect::<Vec<_>>());
    let z32pr = pairs_of(&z32iso);
    if a[1] == "cands" {
        let mut cand: HashMap<Vec<u8>, Vec<(f64, u8, f64)>> = HashMap::new();
        let mut total = 0u64;
        gen(|s, dv, dk, iv| { total += 1; if loose(s, &z32pr) { cand.entry(s.to_vec()).or_default().push((dv, dk, iv)); } });
        let mut keys: Vec<&Vec<u8>> = cand.keys().collect();
        keys.sort();
        let mut out = String::new();
        for k in keys {
            let m: Vec<String> = cand[k].iter().map(|(d, kk, i)| format!("{d},{kk},{i}")).collect();
            out.push_str(&format!("{}\t{}\n", String::from_utf8_lossy(k), m.join(";")));
        }
        fs::write(&a[2], out).unwrap();
        println!("derivacoes {total}; candidatas {} -> {}", cand.len(), a[2]);
        return;
    }
    // ---------------------------------------------------------------- run
    let corpus: Vec<u8> = fs::read(&a[2]).unwrap().into_iter().filter(|c| c.is_ascii_uppercase()).collect();
    let kc: Vec<(usize, usize)> = fs::read_to_string(&a[3]).unwrap().lines().map(|l| { let t: Vec<&str> = l.split_whitespace().collect(); (t[1].parse().unwrap(), t[2].parse().unwrap()) }).collect();
    let zp: Vec<Vec<u8>> = fs::read_to_string(&a[4]).unwrap().lines().map(|l| l.as_bytes().to_vec()).collect();
    // candidatas e significados
    let mut cands: Vec<(Vec<u8>, Vec<(f64, u8, f64)>)> = Vec::new();
    for l in fs::read_to_string(&a[5]).unwrap().lines() {
        let (s, m) = l.split_once('\t').unwrap();
        let ms = m.split(';').map(|x| { let t: Vec<&str> = x.split(',').collect(); (t[0].parse().unwrap(), t[1].parse().unwrap(), t[2].parse().unwrap()) }).collect();
        cands.push((s.as_bytes().to_vec(), ms));
    }
    let mut lw: HashMap<Vec<u8>, (f64, f64)> = HashMap::new();
    for l in fs::read_to_string(&a[6]).unwrap().lines().skip(1) {
        let t: Vec<&str> = l.split('\t').collect();
        lw.insert(t[0].as_bytes().to_vec(), (t[1].parse().unwrap(), t[2].parse().unwrap()));
    }
    let (pmix, p408, p340) = (read_prior(&a[7]), read_prior(&a[8]), read_prior(&a[9]));
    let sims_a: usize = a[10].parse().unwrap();
    let res_n: usize = a[11].parse().unwrap();
    let mut freq = [0f64; 26];
    for &c in corpus.iter() { freq[(c - b'A') as usize] += 1.0; }
    let mut k408 = [1usize; 26];
    let mut k340 = [1usize; 26];
    for l in 0..26 { k408[l] = kc[l].0.max(1); k340[l] = kc[l].1.max(1); }
    let (dh54, dh63) = (dhondt(54, &freq), dhondt(63, &freq));
    let all_keys = [k408, k340, dh54, dh63];
    let mut r = Rng(20261201);

    // ZSKIP=1 pula as validacoes A e B (so pontua o Z32)
    if env::var("ZSKIP").is_err() {
    // ---------------- B: fora do modelo
    println!("=== B) janelas reais do Zodiaco (ordem escrita; chave e comportamento da propria cifra excluidos) ===");
    for (ci, cname) in ["Z408", "Z340"].iter().enumerate() {
        let mut model = if ci == 0 { Model::new(thetas(&[k340, dh54, dh63], &p340)) } else { Model::new(thetas(&[k408, dh54, dh63], &p408)) };
        let (cc, pp) = (&zp[2 * ci], &zp[2 * ci + 1]);
        let (mut bits, mut nwin, mut skipped, mut top10, mut skip_err, mut cov90, mut sz90) = (Vec::new(), 0, 0, 0, 0, 0, Vec::new());
        let mut start = 0;
        while start + 32 <= cc.len() {
            let cw: Vec<u16> = cc[start..start + 32].iter().map(|&x| x as u16).collect();
            let pw = &pp[start..start + 32];
            let iso = canon(&cw);
            let pr = pairs_of(&iso);
            if !loose(pw, &pr) { skip_err += 1; start += 4; continue; }
            let mut decoys: Vec<&[u8]> = Vec::new();
            let mut i = r.below(corpus.len() - 40);
            let mut scanned = 0;
            while decoys.len() < 500 && scanned < corpus.len() {
                let w = &corpus[i..i + 32];
                if loose(w, &pr) && w != pw { decoys.push(w); }
                i += 1; if i + 32 >= corpus.len() { i = 0; }
                scanned += 1;
            }
            if decoys.len() < 5 { skipped += 1; start += 4; continue; }
            let mut ll = vec![model.loglik(pw, &iso)];
            ll.extend(decoys.iter().map(|d| model.loglik(d, &iso)));
            let post = post_of(&ll, &vec![0.0; ll.len()]);
            bits.push((post[0] * ll.len() as f64).log2());
            if ((ll.iter().skip(1).filter(|&&x| x > ll[0]).count()) as f64) < 0.1 * ll.len() as f64 { top10 += 1; }
            let (n90, has) = hpd(&post, 0.9, Some(0));
            if has { cov90 += 1; }
            sz90.push(n90 as f64 / ll.len() as f64);
            nwin += 1;
            start += 4;
        }
        let mb = bits.iter().sum::<f64>() / bits.len().max(1) as f64;
        let mut sb = bits.clone(); sb.sort_by(|a, b| a.partial_cmp(b).unwrap());
        let msz = sz90.iter().sum::<f64>() / sz90.len().max(1) as f64;
        println!("{cname}: {nwin} janelas (puladas: {skip_err} erro do Zodiaco, {skipped} poucos trechos de ingles); bits ganhos media {mb:.2}, mediana {:.2}; \
                  verdade no top 10%: {:.0}% (acaso 10%); lista de 90%: cobre {:.0}% usando {:.0}% das candidatas",
                 sb.get(sb.len() / 2).cloned().unwrap_or(0.0), 100.0 * top10 as f64 / nwin.max(1) as f64, 100.0 * cov90 as f64 / nwin.max(1) as f64, 100.0 * msz);
    }

    // ---------------- A: no modelo (multithread), prior uniforme por derivacao
    let mut reservoir: Vec<[u8; 32]> = Vec::with_capacity(res_n);
    let mut total = 0u64;
    gen(|s, _, _, _| {
        total += 1;
        let mut arr = [0u8; 32];
        arr.copy_from_slice(s);
        if reservoir.len() < res_n { reservoir.push(arr); } else { let j = (r.next() % total) as usize; if j < res_n { reservoir[j] = arr; } }
    });
    println!("\n=== A) no modelo: {sims_a} simulacoes, reservatorio {} de {total} derivacoes ===", reservoir.len());
    let reservoir = Arc::new(reservoir);
    let nth = 12;
    let th_all = thetas(&all_keys, &pmix);
    let mut hs = Vec::new();
    for t in 0..nth {
        let (reservoir, th_all) = (reservoir.clone(), th_all.clone());
        hs.push(std::thread::spawn(move || {
            let mut r = Rng(777 + t as u64 * 1_000_003);
            let mut model = Model::new(th_all.clone());
            let mut out: Vec<(f64, f64, f64, usize, bool, bool, usize, usize, usize)> = Vec::new(); // bits, u(SBC), eff, rank, cov50, cov90, n50, n90, ncand
            let mut miss = 0;
            for _ in 0..sims_a / nth {
                let tr = reservoir[r.below(reservoir.len())];
                // parametros verdadeiros sorteados do MESMO prior usado na inferencia
                let mut u = r.f();
                let mut th = &th_all[0];
                let z: f64 = th_all.iter().map(|x| x.w).sum();
                for x in th_all.iter() { u -= x.w / z; if u <= 0.0 { th = x; break; } }
                let ct = encipher(&tr, &th.h, th.c, &mut r);
                let iso = canon(&ct);
                let pr = pairs_of(&iso);
                let mut cs: HashMap<[u8; 32], f64> = HashMap::new();
                for s in reservoir.iter() { if loose(s, &pr) { *cs.entry(*s).or_insert(0.0) += 1.0; } }
                if !cs.contains_key(&tr) { miss += 1; continue; }
                let keys: Vec<[u8; 32]> = cs.keys().cloned().collect();
                let lp: Vec<f64> = keys.iter().map(|k| cs[k].ln()).collect();
                let ll: Vec<f64> = keys.iter().map(|k| model.loglik(k, &iso)).collect();
                let post = post_of(&ll, &lp);
                let pri = post_of(&vec![0.0; ll.len()], &lp);
                let ti = keys.iter().position(|k| *k == tr).unwrap();
                let above: f64 = post.iter().filter(|&&x| x > post[ti]).sum();
                let usbc = above + r.f() * post[ti];
                let rank = post.iter().filter(|&&x| x > post[ti]).count();
                let (n50, c50) = hpd(&post, 0.5, Some(ti));
                let (n90, c90) = hpd(&post, 0.9, Some(ti));
                out.push(((post[ti] / pri[ti]).log2(), usbc, eff_n(&post), rank, c50, c90, n50, n90, keys.len()));
            }
            (out, miss)
        }));
    }
    let mut res = Vec::new();
    let mut miss = 0;
    for h in hs { let (o, m) = h.join().unwrap(); res.extend(o); miss += m; }
    let n = res.len() as f64;
    let mean = |f: &dyn Fn(&(f64, f64, f64, usize, bool, bool, usize, usize, usize)) -> f64| res.iter().map(|x| f(x)).sum::<f64>() / n;
    let mut us: Vec<f64> = res.iter().map(|x| x.1).collect();
    us.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let ks = us.iter().enumerate().map(|(i, &u)| ((i as f64 + 1.0) / n - u).abs().max((u - i as f64 / n).abs())).fold(0.0, f64::max);
    let mut nc: Vec<f64> = res.iter().map(|x| x.8 as f64).collect();
    nc.sort_by(|a, b| a.partial_cmp(b).unwrap());
    println!("validas {} (verdade perdida por erro de cifragem: {miss}); candidatas mediana {:.0}", res.len(), nc[nc.len() / 2]);
    println!("bits ganhos sobre o prior: media {:.2}; verdade em 1o {:.1}%; top 10 {:.1}%",
             mean(&|x| x.0), 100.0 * mean(&|x| (x.3 == 0) as u8 as f64), 100.0 * mean(&|x| (x.3 < 10) as u8 as f64));
    println!("calibracao: cobertura da lista de 50% = {:.1}%, de 90% = {:.1}% (devem dar ~50% e ~90%); \
              posto uniforme? distancia KS {:.3} (limite 5% ~ {:.3})",
             100.0 * mean(&|x| x.4 as u8 as f64), 100.0 * mean(&|x| x.5 as u8 as f64), ks, 1.36 / n.sqrt());

    }
    // ---------------- Z32 real, tres pesos de frase
    let mut model = Model::new(thetas(&all_keys, &pmix));
    let ll: Vec<f64> = cands.iter().map(|(s, _)| model.loglik(s, &z32iso)).collect();
    let nder: Vec<f64> = cands.iter().map(|(_, m)| m.len() as f64).collect();
    let priors: Vec<(&str, Vec<f64>)> = vec![
        ("uniforme", nder.iter().map(|x| x.ln()).collect()),
        ("quadrigramas", cands.iter().map(|(s, _)| lw.get(s).map(|x| x.0).unwrap_or(f64::NEG_INFINITY)).collect()),
        ("qwen", cands.iter().map(|(s, _)| lw.get(s).map(|x| x.1).unwrap_or(f64::NEG_INFINITY)).collect()),
    ];
    println!("\n=== Z32 real: {} frases candidatas ===", cands.len());
    let mut tops: Vec<Vec<(i64, u8, i64)>> = Vec::new();
    for (pn, lp) in priors.iter() {
        let pri = post_of(&vec![0.0; ll.len()], lp);
        let post = post_of(&ll, lp);
        // por significado
        let mut bym: HashMap<(i64, u8, i64), (f64, f64)> = HashMap::new();
        for (i, (_, ms)) in cands.iter().enumerate() {
            for &(dv, dk, iv) in ms.iter() {
                let e = bym.entry(((dv * 1000.0).round() as i64, dk, (iv * 1000.0).round() as i64)).or_insert((0.0, 0.0));
                e.0 += post[i] / ms.len() as f64;
                e.1 += pri[i] / ms.len() as f64;
            }
        }
        // ZDUMP=arquivo: grava posterior e prior de cada significado (para testar alvos externos)
        if let Ok(fd) = env::var("ZDUMP") {
            let mut s = String::from("dir\tkind\tinch\tposterior\tprior\n");
            for (k, v) in bym.iter() { s += &format!("{}\t{}\t{}\t{:e}\t{:e}\n", k.0 as f64 / 1000.0, k.1, k.2 as f64 / 1000.0, v.0, v.1); }
            std::fs::write(format!("{fd}.{pn}.tsv"), s).unwrap();
        }
        let mp: Vec<f64> = bym.values().map(|x| x.0).collect();
        let mq: Vec<f64> = bym.values().map(|x| x.1).collect();
        let (n90f, _) = hpd(&post, 0.9, None);
        let (n90m, _) = hpd(&mp, 0.9, None);
        println!("\n--- peso de frase: {pn} ---");
        println!("frases efetivas: prior {:.0} -> posterior {:.0} ({:.2} bits); lista de 90%: {n90f} frases", eff_n(&pri), eff_n(&post), (eff_n(&pri) / eff_n(&post)).log2());
        println!("significados {} ; efetivos: prior {:.0} -> posterior {:.0} ({:.2} bits); lista de 90%: {n90m} significados",
                 bym.len(), eff_n(&mq), eff_n(&mp), (eff_n(&mq) / eff_n(&mp)).log2());
        let mut idx: Vec<usize> = (0..post.len()).collect();
        idx.sort_by(|&x, &y| post[y].partial_cmp(&post[x]).unwrap());
        println!(" top frases (posterior | prior):");
        for &i in idx.iter().take(8) { println!("   {:6.3}% | {:6.3}%  {}", 100.0 * post[i], 100.0 * pri[i], String::from_utf8_lossy(&cands[i].0)); }
        let mut ms: Vec<(&(i64, u8, i64), &(f64, f64))> = bym.iter().collect();
        ms.sort_by(|a, b| b.1 .0.partial_cmp(&a.1 .0).unwrap());
        println!(" top significados (posterior | prior) -> lat, lon:");
        for (k, v) in ms.iter().take(10) {
            let (dv, dk, iv) = (k.0 as f64 / 1000.0, k.1, k.2 as f64 / 1000.0);
            if dk == 9 { println!("   {:6.3}% | {:6.3}%  (frases livres sem direcao/distancia legiveis)", 100.0 * v.0, 100.0 * v.1); continue; }
            let (la, lo) = where_(dv, dk, iv);
            let clock = if dk == 0 && dv.fract() == 0.0 && dv >= 1.0 { let (a2, b2) = where_(dv, 1, iv); format!(" | como relogio {a2:.3}, {b2:.3}") } else { String::new() };
            println!("   {:6.3}% | {:6.3}%  {:6.3} {}  {:6.3} pol ({:5.1} mi) -> {la:.3}, {lo:.3}{clock}",
                     100.0 * v.0, 100.0 * v.1, dv, if dk == 1 { "h  " } else { "rad" }, iv, iv * mi_per_in());
        }
        tops.push(ms.iter().take(20).map(|(k, _)| **k).collect());
    }
    let ov = |a: &Vec<(i64, u8, i64)>, b: &Vec<(i64, u8, i64)>| a.iter().filter(|x| b.contains(x)).count();
    println!("\nestabilidade: top 20 significados em comum: uniforme x quadrigramas {}/20, uniforme x qwen {}/20, quadrigramas x qwen {}/20",
             ov(&tops[0], &tops[1]), ov(&tops[0], &tops[2]), ov(&tops[1], &tops[2]));
}
