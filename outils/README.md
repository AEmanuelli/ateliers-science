# Outils pour les ateliers sur le son

- `../studio-voix.html` : page hors ligne (spectrogramme du micro en direct, enregistrements, démo de synthèse source-filtre). Rien n'est enregistré.
- `../studio-voix-demo.html` : la même page, avec 8 voyelles de synthèse déjà intégrées.
- `voyelles.py` : mesure F0, F1, F2, F3 (Praat via parselmouth) et fabrique un test de sortie de 4 spectrogrammes avec son corrigé.
  - `pip install praat-parselmouth soundfile matplotlib scipy`
  - `python3 voyelles.py mesure i_grave.m4a a_grave.m4a ...` (nom de fichier qui commence par la voyelle : i_, e_, a_, o_, ou_)
  - `python3 voyelles.py test dossier_sortie a_grave.m4a ou_grave.m4a a_aigu.m4a i_grave.m4a`
- `verifier_page.py` : vérifie que la page marche sans réseau et que chaque fichier audio s'affiche et joue (`pip install playwright`).
- `integrer.py` : intègre des enregistrements dans la page, pour n'emporter qu'un fichier.
- `test_synthese/` : test de sortie fabriqué avec des voix de synthèse, et son corrigé.
