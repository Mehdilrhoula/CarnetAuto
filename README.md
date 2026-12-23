# CarnetAuto — Préparer une visite au garage

Le trajet fictif avance deux opérations. Regrouper le filtre habitacle demande 49 € de plus au moment de la visite.

**Python 3.12 · PySide6 · 13 tests sous Linux** · [Démonstration vidéo](docs/demo.mp4)

![Préparer une visite au garage](visite.png)

## Architecture et arbitrages

La pente médiane de Theil–Sen estime le kilométrage journalier. Le calcul retient le premier seuil atteint, en temps ou en distance, et simule les provisions nécessaires.

[`app.py`](app.py) · [`garage.py`](garage.py) · [`local_writer.py`](local_writer.py) · [`reserve.py`](reserve.py) · [`workshop.py`](workshop.py)

Un seul véhicule. Les intervalles viennent de l’utilisateur et les coûts des dernières interventions. Aucun diagnostic mécanique.

## Guide pratique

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

## Budget entretien

Saisir une réserve et un versement mensuel dans « Budget entretien ». Chaque échéance utilise le dernier coût saisi et tient compte du trajet sélectionné. Les opérations échues ou prévues ce mois-ci déterminent le complément immédiat. Pour chaque mois suivant, le calcul divise le besoin cumulé restant par le nombre de versements possibles et retient le maximum arrondi au centime supérieur. Les versements précèdent les dépenses le premier du mois.

La simulation temporaire exclut les répétitions d’entretien, pannes, hausses de prix et frais inconnus. Le tableau affiche votre scénario avant tout complément conseillé.

![Exemple de provision](reserve.png)

## Préparer une visite

La date proposée reprend celle du trajet simulé. Le garage doit confirmer les intervalles réels. Choisir la date envisagée et un horizon de zéro à quatre-vingt-dix jours. Inclure les opérations proches permet d’estimer la dépense avancée, sans modifier l’historique ni promettre une économie. Une échéance antérieure à la visite déclenche une alerte.

Ollama peut reformuler une demande générique sur 127.0.0.1:11434 avec qwen2.5:1.5b. Le programme ne transmet ni relevés ni coûts. Relire le brouillon. Aucun contact avec un garage. Connecteur testé sur serveur simulé.

![Préparer la visite](visite.png)
