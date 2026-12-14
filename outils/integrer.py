#!/usr/bin/env python3
"""Intègre des enregistrements DANS la page, pour qu'elle marche hors ligne d'un seul fichier.
   python3 integrer.py ../studio-voix.html sortie.html fichier1.m4a fichier2.wav ..."""
import sys, os, base64, json, mimetypes
src, out, audios = sys.argv[1], sys.argv[2], sys.argv[3:]
html = open(src, encoding='utf-8').read()
items = []
for a in audios:
    mime = mimetypes.guess_type(a)[0] or 'audio/mp4'
    items.append({'name': os.path.basename(a), 'src': f'data:{mime};base64,' + base64.b64encode(open(a, 'rb').read()).decode()})
html = html.replace('const EMBED=[];', 'const EMBED=' + json.dumps(items) + ';', 1)
open(out, 'w', encoding='utf-8').write(html)
print(f'{len(items)} enregistrements intégrés dans {out} ({os.path.getsize(out)//1024} Ko)')
