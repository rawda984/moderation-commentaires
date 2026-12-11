# Détection de contenus indésirables dans des commentaires

Classe des commentaires en français (`normal`, `publicite_spam`, `insulte`) avec validation humaine.

## Contenu
| Fichier | Rôle |
|---|---|
| `notebook.ipynb` | Données, modèles, évaluation, faux positifs / faux négatifs (déjà exécuté) |
| `app.py` | Application web : publication, modération, test, import CSV / YouTube, tableau de bord |
| `data/dataset_anonymise.csv` | Jeu de données anonymisé |
| `data/dataset_synthetique.csv` | Partie générée de la base (avant anonymisation) |
| `data/test_defi.csv`, `data/erreurs.csv` | Cas difficiles et erreurs du modèle |
| `REGLES_ANNOTATION.md` | Typologie et règles |

## Lancer en local (Python 3.12 ou 3.13)
```bash
pip install -r requirements.txt
streamlit run app.py
```
Notebook : `pip install -r requirements-notebook.txt`. Refaire les données : `python preparer_donnees.py`, puis le notebook : `python -m src.construire_notebook` le reconstruit (sans l'exécuter).

## Déploiement (Streamlit Community Cloud)
1. Mettre ce dossier dans un dépôt GitHub.
2. Sur share.streamlit.io : *Create app*, choisir le dépôt, fichier `app.py`, puis dans *Advanced settings* Python 3.12 ou 3.13.
3. Secrets (facultatif) : `MOD_PASSWORD = "..."` et `YOUTUBE_API_KEY = "..."`.

La base SQLite est temporaire : elle est effacée au redémarrage. Pour un usage durable, brancher une base externe (par exemple Supabase / PostgreSQL).

Rapport : `rapport.pdf`.

## Données et licence
- Tweets français : MLMA Hate Speech (Ousidhoum et al., EMNLP 2019), licence MIT, voir `data/raw/LICENSE_MLMA`.
- Spam et commentaires ordinaires : exemples **synthétiques** (`src/generation.py`).

Le corpus contient des propos injurieux et haineux, conservés à des fins de détection.
