# CarnetAuto

Avant un départ, comparez les échéances d’entretien avec et sans kilomètres supplémentaires.

## Démarrage avec Python 3.12

Depuis ce dossier sous Linux, exécuter les commandes suivantes.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py --demo
.venv/bin/python -m unittest
```

La démo en mémoire simule 40 km/jour et 1 300 km supplémentaires dans dix jours. La vidange et la permutation des pneus sont avancées. Réinitialiser la distance pour comparer. Les trois opérations à 90 jours totalisent 258 €.

Sans `--demo`, saisir les entretiens passés puis le compteur actuel. Les données SQLite locales concernent un seul véhicule. Renseigner les intervalles du constructeur. Aucun import de facture.

## Interprétation

La pente médiane de Theil–Sen sur les 30 derniers relevés estime le rythme habituel. La première limite atteinte entre mois et kilomètres prévaut. La simulation ajoute la distance entière au jour sélectionné. Les coûts à 90 jours reprennent le dernier montant saisi par opération, y compris les retards. Vérifier le compteur et demander un devis actualisé. Aucune évaluation de la sécurité mécanique.

Inspiration [LubeLogger #1526](https://github.com/hargata/lubelog/issues/1526).

![Simulation](demo.png)
