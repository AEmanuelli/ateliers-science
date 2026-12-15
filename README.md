# Ateliers scientifiques pour collégiens

Des ateliers d'une heure, déjà testés, pour donner le goût des sciences : pont en guimauves, démontage d'un iPhone, le son, le blind test des bouteilles, la fréquence cardiaque, la communication des dauphins, petites expériences, et la voix.

Pour chaque atelier, le site donne le déroulé minute par minute et le matériel à cocher la veille.

Le site tient en un seul fichier, `index.html`, publié avec GitHub Pages.

L'atelier voix a aussi son diaporama, `diapo-voix.html` : une page autonome (polices et image intégrées) qui marche sans Internet, avec les notes de l'animateur et un export PDF. Pour le reconstruire après avoir modifié les diapos dans `outils/diapo-voix/` :

```
python3 outils/diaporama.py outils/diapo-voix diapo-voix.html
```
