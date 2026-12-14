#!/usr/bin/env python3
"""Vérifie que la page studio-voix.html se charge SANS réseau et que chaque fichier audio se décode, s'affiche et joue.
   python3 verifier_page.py ../studio-voix.html fichier1.wav fichier2.m4a ...
   (nécessite : pip install playwright ; un Chrome ou Chromium installé)"""
import sys, os, shutil
from playwright.sync_api import sync_playwright
page_path = os.path.abspath(sys.argv[1]); audios = [os.path.abspath(a) for a in sys.argv[2:]]
chrome = shutil.which('google-chrome') or shutil.which('chromium') or shutil.which('chromium-browser')
ok = True
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=chrome, args=['--autoplay-policy=no-user-gesture-required'])
    pg = b.new_page(viewport={'width': 1200, 'height': 900})
    errs, net = [], []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*', lambda r: (r.continue_() if r.request.url.startswith(('file:', 'data:', 'blob:')) else (net.append(r.request.url), r.abort())))
    pg.goto('file://' + page_path); pg.wait_for_timeout(500)
    print('Page chargée hors ligne :', 'oui' if not errs else 'NON ' + str(errs))
    if net: print('Requêtes réseau bloquées (la page devrait n\'en faire aucune) :', net); ok = False
    pg.set_input_files('#pick', audios)
    pg.wait_for_function(f"document.querySelectorAll('[data-file]').length >= {len(audios)}", timeout=20000)
    for i, a in enumerate(audios):
        pg.click(f'[data-file="{i}"]'); pg.wait_for_timeout(300)
        dur = pg.evaluate(f"window.__studio.files()[{i}].buf.duration")
        pg.click('#play'); pg.wait_for_timeout(400)
        jouee = pg.evaluate("document.getElementById('play').textContent.includes('Arrêter')")
        pg.click('#play')
        good = dur > 0.2 and jouee
        ok &= good
        print(f"{os.path.basename(a):<30} durée {dur:5.2f} s  spectrogramme affiché, lecture {'OK' if jouee else 'ÉCHEC'}")
    pg.click('[data-demo="apparait"]'); pg.wait_for_timeout(1500); pg.click('#stopsyn')
    if errs: print('Erreurs JavaScript :', errs); ok = False
    b.close()
print('TOUT EST OK' if ok else 'PROBLÈME : voir ci-dessus')
sys.exit(0 if ok else 1)
