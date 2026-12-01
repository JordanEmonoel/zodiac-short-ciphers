import numpy as np
# (nome, x px, y px, lat, lon, confianca)  -- posicoes no mapa lidas a olho em recortes ampliados
P = [("Monte Diablo (pico)", 716.3, 321.8, 37.8816, -121.9142, "alta"),
     ("Golden Gate, ponta sul", 173.0, 375.5, 37.8065, -122.4748, "media"),
     ("Golden Gate, ponta norte", 162.5, 333.8, 37.8300, -122.4800, "media"),
     ("Ponte Richmond-San Rafael, meio", 208.5, 208.0, 37.9355, -122.4475, "media"),
     ("Ponte Carquinez", 431.7, 78.3, 38.0612, -122.2253, "media"),
     ("Ilha Yerba Buena (Bay Bridge)", 277.5, 366.3, 37.8100, -122.3640, "media"),
     ("Ponte Dumbarton, meio", 470.0, 773.0, 37.5070, -122.1160, "baixa"),
     ("Ponte San Mateo, meio", 418.0, 637.0, 37.5950, -122.2050, "baixa")]
lat0, lon0 = 37.8816, -121.9142
c = np.cos(np.radians(lat0))
E = np.array([(p[4] - lon0) * 69.17 * c for p in P]); N = np.array([(p[3] - lat0) * 69.0 for p in P])
X = np.array([p[1] for p in P]); Y = np.array([p[2] for p in P])
def fit(idx):
    A = np.vstack([E[idx], N[idx], np.ones(len(idx))]).T
    ax, *_ = np.linalg.lstsq(A, X[idx], rcond=None); ay, *_ = np.linalg.lstsq(A, Y[idx], rcond=None)
    return ax, ay
def summary(ax, ay):
    north = np.array([ax[1], ay[1]]); east = np.array([ax[0], ay[0]])
    ang_n = np.degrees(np.arctan2(north[0], -north[1]))     # norte verdadeiro, graus horario a partir do "para cima" da imagem
    ang_e = np.degrees(np.arctan2(east[1], east[0]))         # leste, graus horario a partir de "para a direita"
    ppm = np.sqrt(abs(ax[0] * ay[1] - ax[1] * ay[0]))
    return ang_n, ang_e, ppm, np.linalg.norm(north), np.linalg.norm(east)
idx = list(range(len(P)))
ax, ay = fit(idx)
ang_n, ang_e, ppm, pn, pe = summary(ax, ay)
res = np.hypot(np.vstack([E, N, np.ones(len(P))]).T @ ax - X, np.vstack([E, N, np.ones(len(P))]).T @ ay - Y)
print(f"todos os {len(P)} pontos: norte verdadeiro girado {ang_n:+.2f} graus (horario) na imagem; leste {ang_e:+.2f}; "
      f"{ppm:.2f} px/milha (N {pn:.2f}, L {pe:.2f}); residuo medio {res.mean():.1f} px, max {res.max():.1f} px")
for p, r in zip(P, res): print(f"   {p[0]:34s} residuo {r:5.1f} px  ({r/ppm:.2f} mi)")
# deixa-um-de-fora e so os de confianca media/alta
angs, ppms = [], []
for k in idx:
    a2 = fit([i for i in idx if i != k]); s = summary(*a2); angs.append(s[0]); ppms.append(s[2])
print(f"deixa-um-de-fora: norte {min(angs):+.2f} a {max(angs):+.2f} graus; px/milha {min(ppms):.2f} a {max(ppms):.2f}")
s = summary(*fit([i for i in idx if P[i][5] != "baixa"]))
print(f"so confianca media/alta: norte {s[0]:+.2f} graus; {s[2]:.2f} px/milha")
cx, cy, R, Rsd, av, avsd, ah, ahsd, ccx, ccy = np.load("mapwork/meas.npy")
print()
print(f"braco 0 (vertical) da cruz: {av:+.2f} +- {avsd:.2f} graus horario na imagem -> em relacao ao norte verdadeiro {av - ang_n:+.2f} graus "
      f"(faixa deixa-um-de-fora {av - max(angs):+.2f} a {av - min(angs):+.2f})")
print(f"braco 3 (horizontal): {ah:+.2f} graus -> em relacao ao leste verdadeiro {ah - ang_e:+.2f} graus")
for nm, val in (("raio do circulo (linha central)", R), ("raio externo (+ meia espessura 2.5 px)", R + 2.5), ("raio interno", R - 2.5)):
    mi = val / ppm
    print(f"{nm}: {val:.1f} px = {mi:.2f} milhas no chao = {mi/6.4:.3f} polegada de papel (a 6,4 mi/pol)  [px/milha {min(ppms):.2f}-{max(ppms):.2f}]")
# bracos
arms = {"0 (cima, ate a ponta da seta)": 322.8 - 245, "6 (baixo)": 428 - 322.8, "9 (esquerda)": 716.8 - 638, "3 (direita)": 785 - 716.8}
for k, v in arms.items(): print(f"braco {k}: {v:.0f} px = {v/ppm:.2f} mi = {v/ppm/6.4:.3f} pol")
# centro x pico
off = np.hypot(cx - 716.3, cy - 321.8) / ppm
print(f"centro da cruz vs pico impresso: {off:.2f} mi; centro do circulo vs pico: {np.hypot(ccx-716.3, ccy-321.8)/ppm:.2f} mi")

# ---- escala impressa (barra 0..8 milhas, medida em pixels: 44.5 -> 200.0)
bar_ppm = (200.0 - 44.5) / 8
print(f"\nbarra de escala impressa: {bar_ppm:.2f} px por milha-do-mapa; geografia real: {ppm:.2f} px/milha -> a barra exagera {100*(bar_ppm/ppm-1):+.1f}%")
ppi = bar_ppm * 6.4   # se 'uma polegada = 6,4 milhas' vale para a barra
print(f"se a barra tem o tamanho certo no papel: {ppi:.1f} px por polegada de papel -> escala real = 1 pol : {ppi/ppm:.2f} milhas (impresso: 6,4)")
print(f"conferencia: Monte Diablo -> Golden Gate sul = {np.hypot(716.3-173, 321.8-375.5)/ppm:.1f} mi pela geografia, {np.hypot(716.3-173, 321.8-375.5)/bar_ppm:.1f} mi pela barra (real ~31.1)")
print(f"raio do circulo em polegadas de papel (pela barra): {R/ppi:.3f} (interno {(R-2.5)/ppi:.3f}, externo {(R+2.5)/ppi:.3f})")
for k, v in arms.items(): print(f"braco {k}: {v/ppi:.2f} pol de papel")
# onde cai '4 radianos e 5 polegadas' medido NO PAPEL deste mapa
D0 = (37.8816, -121.9142)
def go(brg_true, miles):
    b = np.radians(brg_true); r = miles / 69.0
    return D0[0] + r * np.cos(b), D0[1] + r * np.sin(b) / np.cos(np.radians(D0[0]))
for nm, brg, mi in (("6,4 mi/pol, norte verdadeiro (como os sites fazem)", np.degrees(4) + 16.9, 5 * 6.4),
                    ("escala real do papel, norte verdadeiro", np.degrees(4) + 16.9, 5 * ppi / ppm),
                    ("escala real do papel, 'norte' = topo do papel", np.degrees(4) + 16.9 - ang_n, 5 * ppi / ppm)):
    la, lo = go(brg, mi)
    print(f"4 rad / 5 pol [{nm}]: {mi:.1f} mi, rumo {brg:.1f} -> {la:.4f}, {lo:.4f}")
