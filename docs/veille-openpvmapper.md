# Veille mensuelle DeepPVMapper et OpenPVMapper

Demande de Florent du 25/12/2026. Une tâche programmée compare ces références le 3 de chaque mois. Elle signale et propose :
elle ne met rien à jour sans l'accord de Florent.

| Quoi | Où regarder | Référence au 25/12/2026 |
|---|---|---|
| **Base OpenPVMapper**, la seule utilisée par l'outil | https://huggingface.co/api/datasets/gabrielkasmi/openpvmapper (`sha`, `lastModified`) | version 2027.01, `7e4a1636d1c46f6726dde1c677ff475637e66644`, 15/12/2026 |
| Logiciel DeepPVMapper | https://api.github.com/repos/gabrielkasmi/deeppvmapper/releases/latest | v2.1.0, 12/12/2026 |

Rythme constaté : le logiciel bouge souvent, la **base** a eu deux versions en 2026 (août et décembre). La plupart des mois, il n'y
aura donc rien à refaire.

## Quand la base change

1. Lire ce qui change : colonnes, périmètre, licence. La version 2027.01 a changé les identifiants et la licence (ODbL).
2. Garder l'ancien fichier `donnees/brut/panneaux_01.json` : l'outil relit ce cache et ne voit pas seul une nouvelle version.
3. Comparer sur la zone : emplacements nouveaux ou disparus, centrales « à localiser » qui trouvent un toit, rangs qui bougent.
4. Montrer l'écart à Florent. Les corrections faites à la main restent prioritaires.
5. Après son accord : refaire les données, lancer les tests, noter la nouvelle référence ici.
