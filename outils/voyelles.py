#!/usr/bin/env python3
"""Outils pour l'atelier « Les empreintes de la voix ».

  python3 voyelles.py synth  DOSSIER          fabrique des voyelles de synthèse (wav)
  python3 voyelles.py mesure FICHIER...       mesure F0, F1, F2, F3 et dit si la voyelle annoncée est reconnue
  python3 voyelles.py test   SORTIE F1 F2 F3 F4   fabrique les 4 spectrogrammes du test de sortie + le corrigé
  Option : --homme ou --femme (sinon, deviné d'après la note la plus grave de la série)

La voyelle annoncée est lue dans le nom du fichier : i_, e_ (é), a_, o_, ou_ au début du nom.
Mesures faites avec Praat (bibliothèque parselmouth), méthode de Burg.
"""
import sys, os, json, math, random
import numpy as np

# Valeurs de référence (Hz). Femmes : Georgeton et al. 2012, 40 locutrices françaises, voyelles isolées.
REF_F = {'i': (275, 2585), 'e': (405, 2553), 'a': (830, 1438), 'o': (415, 842), 'ou': (291, 779)}
# Hommes : approximation = valeurs féminines x 0,85 (conduit vocal plus long). À remplacer par des mesures si besoin.
REF_M = {k: (round(f1 * .85), round(f2 * .85)) for k, (f1, f2) in REF_F.items()}
NOMS = {'i': '« i »', 'e': '« é »', 'a': '« a »', 'o': '« o »', 'ou': '« ou »'}

def bark(f):
    return 26.81 * f / (1960 + f) - 0.53

def voyelle_annoncee(path):
    n = os.path.basename(path).lower()
    for k in ['ou', 'i', 'e', 'é', 'a', 'o']:
        if n.startswith(k + '_') or n.startswith(k + '-') or n.startswith(k + '.'):
            return 'e' if k == 'é' else k
    return None

# ---------- synthèse ----------
def synth_vowel(F, f0, dur=1.6, sr=44100, chuchote=False, seed=0):
    from scipy.signal import lfilter
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    if chuchote:
        src = rng.normal(0, 1, n) * 0.3
    else:
        t = np.arange(n) / sr
        vib = 1 + 0.006 * np.sin(2 * np.pi * 5.2 * t)
        jit = 1 + 0.003 * rng.normal(0, 1, n).cumsum() / np.sqrt(np.arange(1, n + 1))
        phase = np.cumsum(f0 * vib * jit / sr) % 1.0
        # impulsion glottique de Rosenberg : ouverture 40 %, fermeture 16 %
        tp, tn = 0.40, 0.16
        g = np.where(phase < tp, 0.5 * (1 - np.cos(np.pi * phase / tp)),
                     np.where(phase < tp + tn, np.cos(np.pi * (phase - tp) / (2 * tn)), 0.0))
        src = np.diff(g, prepend=0)  # dérivée de l'onde glottique (avec le rayonnement aux lèvres)
        src += rng.normal(0, 0.002, n)
    y = src
    for fc, bw in zip(F, [80, 100, 140, 180, 220]):  # résonateurs en cascade (Klatt)
        c = -math.exp(-2 * math.pi * bw / sr); b = 2 * math.exp(-math.pi * bw / sr) * math.cos(2 * math.pi * fc / sr); a = 1 - b - c
        y = lfilter([a], [1, -b, -c], y)
    env = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.05 * sr))
    y = y * env
    return (y / np.max(np.abs(y)) * 0.8).astype(np.float32), sr

SYN = {'i': [260, 2200, 2950, 3800, 4500], 'e': [360, 2050, 2700, 3700, 4500], 'a': [700, 1220, 2500, 3600, 4500],
       'o': [380, 760, 2450, 3500, 4500], 'ou': [270, 700, 2300, 3400, 4500]}

def cmd_synth(out):
    import soundfile as sf
    os.makedirs(out, exist_ok=True)
    k = 0
    for v, F in SYN.items():
        for nom, f0 in [('grave', 130), ('aigu', 220)]:
            y, sr = synth_vowel(F, f0, seed=k); k += 1
            sf.write(os.path.join(out, f'{v}_{nom}_synthese.wav'), y, sr)
    for v in ['i', 'ou']:
        y, sr = synth_vowel(SYN[v], 0, chuchote=True, seed=k); k += 1
        sf.write(os.path.join(out, f'{v}_chuchote_synthese.wav'), y, sr)
    print('Voyelles de synthèse écrites dans', out)

# ---------- mesure ----------
def f0_de(path):
    import parselmouth
    snd = parselmouth.Sound(path).convert_to_mono(); d = snd.get_total_duration()
    f = snd.extract_part(d * 0.25, d * 0.75).to_pitch().selected_array['frequency']; f = f[f > 0]
    return float(np.median(f)) if len(f) else 0.0

def voix_femme(paths):
    """Une seule voix par série : on juge sur la note la plus grave."""
    if '--femme' in sys.argv: return True
    if '--homme' in sys.argv: return False
    f0s = [f for f in (f0_de(p) for p in paths) if f > 0]
    return bool(f0s) and min(f0s) > 165

def mesure(path, femme):
    import parselmouth
    snd = parselmouth.Sound(path).convert_to_mono()
    d = snd.get_total_duration()
    mid = snd.extract_part(d * 0.25, d * 0.75)
    pitch = mid.to_pitch()
    f0s = pitch.selected_array['frequency']; f0s = f0s[f0s > 0]
    f0 = float(np.median(f0s)) if len(f0s) else 0.0
    # Réglage du plafond choisi automatiquement : celui qui donne les formants les plus stables
    # dans la partie centrale (méthode inspirée d'Escudero et al. 2009).
    plafonds = [(5, 5500), (4, 5000), (5, 6000), (4, 5500)] if femme else [(5, 5000), (4, 4500), (5, 5500), (4, 4000)]
    best = None
    for n, ceil in plafonds:
        fm = mid.to_formant_burg(time_step=0.01, max_number_of_formants=n, maximum_formant=ceil)
        ts = [fm.get_time_from_frame_number(i + 1) for i in range(fm.get_number_of_frames())]
        F, cv = [], 0.0
        for k in (1, 2, 3):
            vals = [fm.get_value_at_time(k, t) for t in ts]
            vals = np.array([v for v in vals if v == v])
            F.append(float(np.median(vals)) if len(vals) else float('nan'))
            if k < 3 and len(vals): cv += float(np.std(vals) / np.mean(vals))
        if best is None or cv < best[0]:
            best = (cv, F, f'{n} formants sous {ceil} Hz')
    F = best[1]
    return {'fichier': os.path.basename(path), 'f0': round(f0), 'F1': round(F[0]), 'F2': round(F[1]), 'F3': round(F[2]),
            'reference': 'femmes' if femme else 'hommes (approx.)', 'reglage': best[2]}

def classe(m, choix=None):
    ref = REF_F if m['reference'] == 'femmes' else REF_M
    if choix: ref = {k: v for k, v in ref.items() if k in choix}
    p = (bark(m['F1']), bark(m['F2']))
    d = sorted((math.dist(p, (bark(a), bark(b))), k) for k, (a, b) in ref.items())
    return d[0][1], d[0][0], d[1][1], d[1][0]

def cmd_mesure(paths, choix=None):
    ok_all = True
    rows = []
    femme = voix_femme(paths)
    for p in paths:
        m = mesure(p, femme)
        ann = voyelle_annoncee(p)
        if 'chuchote' in m['fichier'].lower():
            m['f0'] = 0
        best, d1, second, d2 = classe(m, choix)
        marge = d2 / max(d1, 1e-6)
        ok = (ann is None) or (best == ann)
        verdict = ('OK' if ok else 'NON') + (' (marge faible)' if marge < 1.5 else '')
        if 'chuchote' in m['fichier'].lower():
            verdict += ' (chuchoté : F1 souvent plus haut, ne pas l\'utiliser au test)'
        elif not ok: ok_all = False
        rows.append((m, ann, best, second, marge, verdict))
        print(f"{m['fichier']:<28} f0 {m['f0']:>4} Hz  F1 {m['F1']:>5}  F2 {m['F2']:>5}  F3 {m['F3']:>5}  "
              f"annoncée {NOMS.get(ann,'?'):<7} mesurée {NOMS[best]:<7} (puis {NOMS[second]}, marge x{marge:.1f})  {verdict}")
    print('Référence :', 'Georgeton et al. 2012 (femmes), x0,85 pour les voix d\'hommes. Marge = distance à la 2e voyelle / distance à la 1re, en Bark.')
    return ok_all, rows

# ---------- test de sortie ----------
def spectro_png(path, out, titre):
    import parselmouth, matplotlib
    matplotlib.use('Agg'); import matplotlib.pyplot as plt
    snd = parselmouth.Sound(path).convert_to_mono()
    snd = snd.extract_part(0, min(1.2, snd.get_total_duration()))
    snd.pre_emphasize()
    sp = snd.to_spectrogram(window_length=0.005, maximum_frequency=5000)
    X, Y = sp.x_grid(), sp.y_grid()
    db = 10 * np.log10(sp.values + 1e-20)
    fig, ax = plt.subplots(figsize=(3.2, 4.2), dpi=150)
    ax.pcolormesh(X, Y, db, vmin=db.max() - 50, cmap='Greys', shading='auto')
    ax.set_ylim(0, 5000); ax.set_yticks(range(0, 5001, 1000)); ax.set_yticklabels([f'{f} Hz' for f in range(0, 5001, 1000)], fontsize=8)
    ax.set_xticks([]); ax.set_title(titre, fontsize=16, fontweight='bold')
    fig.tight_layout(); fig.savefig(out); plt.close(fig)

def cmd_test(out, paths):
    os.makedirs(out, exist_ok=True)
    print('Choix proposés aux élèves : « i », « a », « ou »')
    ok, rows = cmd_mesure(paths, choix=('i', 'a', 'ou'))
    lettres = 'ABCD'
    corrige = []
    for L, p, r in zip(lettres, paths, rows):
        spectro_png(p, os.path.join(out, f'test_{L}.png'), L)
        corrige.append(f"{L} : {NOMS.get(r[1], '?')}  ({os.path.basename(p)} ; mesurée {NOMS[r[2]]}, marge x{r[4]:.1f})")
    # planche unique
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import matplotlib.image as mpimg
    fig, axs = plt.subplots(1, 4, figsize=(13, 4.6), dpi=150)
    for ax, L in zip(axs, lettres):
        ax.imshow(mpimg.imread(os.path.join(out, f'test_{L}.png'))); ax.axis('off')
    fig.suptitle('Test de sortie : à quelle voyelle correspond chaque spectrogramme ?  « i », « a » ou « ou »', fontsize=14)
    fig.tight_layout(); fig.savefig(os.path.join(out, 'test_de_sortie.png')); plt.close(fig)
    with open(os.path.join(out, 'corrige.txt'), 'w') as f:
        f.write('\n'.join(corrige) + '\n')
    print('\n'.join(corrige))
    print('TEST SANS AMBIGUÏTÉ' if ok and all(r[4] >= 1.5 for r in rows) else 'ATTENTION : au moins un spectrogramme est ambigu, voir ci-dessus')

if __name__ == '__main__':
    if len(sys.argv) < 3: print(__doc__); sys.exit(1)
    c = sys.argv[1]
    if c == 'synth': cmd_synth(sys.argv[2])
    args = [a for a in sys.argv[2:] if not a.startswith('--')]
    if c == 'mesure': cmd_mesure(args)
    elif c == 'test': cmd_test(args[0], args[1:5])
    else: print(__doc__)
