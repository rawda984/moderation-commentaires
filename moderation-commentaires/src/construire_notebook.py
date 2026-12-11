import nbformat as nbf
nb = nbf.v4.new_notebook(); C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md("""
# Détection de contenus indésirables dans des commentaires (Sujet 9)
**Classes :** `normal`, `publicite_spam`, `insulte`.
**Plan :** données brutes → annotation → exemples synthétiques → combinaison → anonymisation → découpage → modèle de référence → embeddings + MLP → analyse des faux positifs / faux négatifs → règle de validation humaine → export.

Sur Kaggle ou Colab : cloner d'abord le dépôt GitHub du projet, se placer dedans, puis `pip install -r requirements.txt`.
""")
code("""
import json, joblib, numpy as np, pandas as pd, matplotlib.pyplot as plt
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline, make_union
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import VotingClassifier
from sklearn.base import clone
from sklearn.model_selection import cross_val_predict
from sklearn.metrics import classification_report, confusion_matrix, ConfusionMatrixDisplay, f1_score, accuracy_score
from src.features import CLASSES, nettoyer, EmbeddingsSpacy, charger_nlp
from src.anonymisation import anonymiser
import inspect
import src.anonymisation as module_anonymisation
from src.generation import generer, PUB, NORMAL, INSULTE, SLOTS
pd.set_option("display.max_colwidth", 110)
""")
md("""
## 1. Données brutes
**Origine :** corpus **MLMA** (Ousidhoum et al., EMNLP 2019, licence MIT), publié sur GitHub (`HKUST-KnowComp/MLMA_hate_speech`), fichier `data/raw/mlma_fr.csv`. Il ne vient pas de Kaggle. Ce sont des tweets français annotés par des humains.
""")
code("""
brut = pd.read_csv("data/raw/mlma_fr.csv")
print(brut.shape)
display(brut[["tweet", "sentiment"]].head())
brut.sentiment.value_counts().head(10)
""")
md("""
## 2. Typologie et règles d'annotation
Trois classes : `normal`, `publicite_spam`, `insulte` (détail dans `REGLES_ANNOTATION.md`).
- `normal` seul → `normal` ;
- `offensive`, `abusive`, `hateful`, `disrespectful` et leurs combinaisons → `insulte` ;
- tout cas ambigu (`fearful`, ou mélange avec `normal`) → écarté.
""")
code("""
insultants = {"offensive", "abusive", "hateful", "disrespectful"}

def etiqueter(sentiment):
    if sentiment == "normal":
        return "normal"
    return "insulte" if set(sentiment.split("_")) <= insultants else None

brut["classe"] = brut.sentiment.map(etiqueter)
print("Tweets ambigus écartés :", brut.classe.isna().sum())
mlma = brut.dropna(subset=["classe"]).rename(columns={"tweet": "texte"})
# Équilibrage : au plus 1,3 insulte par message normal
n_ins = int((mlma.classe == "normal").sum() * 1.3)
mlma = pd.concat([mlma[mlma.classe == "normal"], mlma[mlma.classe == "insulte"].sample(n_ins, random_state=42)])
mlma = mlma[["texte", "classe"]].assign(source="mlma")
mlma["groupe"] = [f"T{i}" for i in range(len(mlma))]
mlma.classe.value_counts()
""")
md("""
## 3. Partie générée (exemples synthétiques)
⚠️ Cette partie de la base **n'est pas réelle** : elle est générée par programme. MLMA ne contient ni publicité/spam ni commentaires ordinaires.

**Principe :** des phrases à trous (*gabarits*) sont écrites dans `src/generation.py`, puis les trous `{...}` sont remplis au hasard (graine fixe, résultat reproductible). Quelques variantes passent en minuscules ou reçoivent une ponctuation ou un emoji. Les doublons sont supprimés.
""")
code("""
for nom, liste in [("publicite_spam", PUB), ("normal", NORMAL), ("insulte", INSULTE)]:
    print(f"{nom} : {len(liste)} gabarits, par exemple :")
    for g in liste[:3]:
        print("    ", g)
print("\\nValeurs possibles pour {somme} :", SLOTS["somme"])
""")
code("""
print(inspect.getsource(generer))
""")
code("""
synth = pd.DataFrame(generer())
synth.to_csv("data/dataset_synthetique.csv", index=False)
print(len(synth), "exemples générés, enregistrés dans data/dataset_synthetique.csv")
display(synth.classe.value_counts())
print("Un gabarit et ses variantes :", PUB[0])
display(synth[synth.groupe == "P0"][["texte", "classe", "source", "groupe"]].head(6))
""")
md("""
## 4. Combinaison des données téléchargées et générées
Les deux tableaux ont les **mêmes colonnes**, on les empile avec `pd.concat` :

| Colonne | Contenu |
|---|---|
| `texte` | le commentaire |
| `classe` | `normal`, `publicite_spam` ou `insulte` |
| `source` | `mlma` (téléchargé de GitHub) ou `synthetique` (généré) |
| `groupe` | identifiant du tweet ou du gabarit, utilisé pour le découpage |

La colonne `source` permet à tout moment de distinguer le réel du généré.
""")
code("""
df = pd.concat([mlma, synth], ignore_index=True)
print(f"MLMA : {len(mlma)} + générés : {len(synth)} = {len(df)} lignes")
tableau = df.groupby(["source", "classe"]).size().unstack(fill_value=0)
display(tableau)
tableau.plot(kind="barh", stacked=True, figsize=(8, 2.8), title="Composition de la base par source")
plt.tight_layout(); plt.savefig("figures/composition_base.png", dpi=150); plt.show()
display(df.groupby("source").sample(4, random_state=5)[["texte", "classe", "source"]])
""")
md("""
## 5. Anonymisation
Expressions régulières pour les liens, e-mails, IBAN, téléphones et pseudos ; reconnaissance d'entités spaCy pour les noms de personnes. La même fonction est utilisée par l'application.
""")
code("""
print(inspect.getsource(module_anonymisation))
""")
code("""
nlp = charger_nlp()
exemple = "Contacte Jean Dupont au 06 12 34 56 78 ou jean.dupont@mail.com, voir https://exemple.fr @jdupont"
print("AVANT :", exemple)
print("APRÈS :", anonymiser(exemple, nlp))

avant = len(df)
df["texte"] = [anonymiser(t, nlp) for t in df.texte]
df = df.drop_duplicates("texte").reset_index(drop=True)
print("Doublons supprimés après anonymisation :", avant - len(df))
df.to_csv("data/dataset_anonymise.csv", index=False)
print(len(df), "commentaires enregistrés dans data/dataset_anonymise.csv")
df.groupby(["source", "classe"]).size().unstack(fill_value=0)
""")
md("""
## 6. Découpage apprentissage / validation / test
Environ 70 / 15 / 15. Les phrases issues d'un même gabarit synthétique restent dans **un seul** ensemble, sinon les scores seraient artificiellement parfaits.
""")
code("""
df["x"] = df.texte.map(nettoyer)
strate = df.classe + "_" + df.source
plis = [t for _, t in StratifiedGroupKFold(7, shuffle=True, random_state=42).split(df, strate, df.groupe)]
test, val = df.iloc[plis[0]], df.iloc[plis[1]]
train = df.drop(index=np.concatenate(plis[:2]))
assert not set(train.groupe) & set(test.groupe)
pd.DataFrame({n: d.classe.value_counts() for n, d in [("train", train), ("validation", val), ("test", test)]})
""")
md("""
## 7. Modèles
1. **Référence** : TF-IDF (mots) + régression logistique.
2. **Approche suggérée** : embeddings français pré-entraînés (spaCy `fr_core_news_md`) + MLP.
3. **Variante** : TF-IDF mots + caractères + MLP (les n-grammes de caractères résistent mieux aux fautes).

4. **Combiné** : moyenne des probabilités de (embeddings + MLP) et de (TF-IDF mots+caractères + régression logistique).

Le choix se fait par **validation croisée** (5 plis, groupés) sur apprentissage + validation. Le test n'intervient pas.
""")
code("""
def tfidf_mixte():
    return make_union(TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
                      TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True))

modeles = {
    "Référence : TF-IDF + régression logistique": Pipeline([
        ("v", TfidfVectorizer(sublinear_tf=True)), ("c", LogisticRegression(max_iter=2000, class_weight="balanced"))]),
    "Embeddings + MLP": Pipeline([
        ("v", EmbeddingsSpacy()), ("s", StandardScaler()),
        ("c", MLPClassifier((128,), alpha=1.0, max_iter=600, random_state=42))]),
    "TF-IDF mots+caractères + MLP": Pipeline([
        ("v", tfidf_mixte()),
        ("c", MLPClassifier((64,), alpha=0.5, max_iter=400, random_state=42))]),
}
modeles["Combiné : embeddings+MLP et TF-IDF+régression"] = VotingClassifier([
    ("emb", clone(modeles["Embeddings + MLP"])),
    ("tfidf", Pipeline([("v", tfidf_mixte()), ("c", LogisticRegression(C=3, max_iter=3000, class_weight="balanced"))]))], voting="soft")

dev = pd.concat([train, val])
cv = list(StratifiedGroupKFold(5, shuffle=True, random_state=1).split(dev, dev.classe + "_" + dev.source, dev.groupe))
lignes = []
for nom, m in modeles.items():
    sc = [f1_score(dev.classe.iloc[b], m.fit(dev.x.iloc[a], dev.classe.iloc[a]).predict(dev.x.iloc[b]), average="macro") for a, b in cv]
    lignes.append({"modèle": nom, "F1 macro (CV)": np.mean(sc), "écart-type": np.std(sc)})
    m.fit(dev.x, dev.classe)
res = pd.DataFrame(lignes).set_index("modèle").round(3); res
""")
code("""
meilleur = res["F1 macro (CV)"].idxmax(); modele = modeles[meilleur]
print("Modèle retenu :", meilleur)
""")
md("""
## 8. Évaluation sur le test et sur un « jeu défi »
Le **jeu défi** (`data/test_defi.csv`) contient 36 commentaires rédigés à part, avec des cas difficiles : contournements, sarcasme, liens légitimes, insultes citées. Il ne sert jamais à l'entraînement.
""")
code("""
defi = pd.read_csv("data/test_defi.csv")
defi["x"] = [nettoyer(anonymiser(t)) for t in defi.texte]
comparaison = []
for nom, m in modeles.items():
    for jeu, d in [("test", test), ("test réel (MLMA)", test[test.source == "mlma"]),
                   ("test synthétique", test[test.source == "synthetique"]), ("défi", defi)]:
        comparaison.append({"modèle": nom, "jeu": jeu, "F1": f1_score(d.classe, m.predict(d.x), average="macro", labels=sorted(d.classe.unique()))})
pd.DataFrame(comparaison).pivot(index="modèle", columns="jeu", values="F1").round(3)
""")
code("""
pred = modele.predict(test.x)
print(classification_report(test.classe, pred, labels=CLASSES, digits=3))
fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
for ax, d, titre in [(axes[0], test, "Test"), (axes[1], defi, "Jeu défi")]:
    ConfusionMatrixDisplay(confusion_matrix(d.classe, modele.predict(d.x), labels=CLASSES),
                           display_labels=["normal", "pub/spam", "insulte"]).plot(ax=ax, colorbar=False, cmap="Blues")
    ax.set_title(titre); ax.set_xlabel("Prédit"); ax.set_ylabel("Réel")
plt.tight_layout(); plt.savefig("figures/matrices_confusion.png", dpi=150); plt.show()
""")
md("""
## 9. Faux positifs et faux négatifs
- **Faux positif** : un commentaire normal est signalé (risque de censure).
- **Faux négatif** : un contenu indésirable est classé normal (il passe le filtre).
""")
code("""
def erreurs(d):
    P = modele.predict_proba(d.x)
    e = d.assign(predit=modele.classes_[P.argmax(1)], confiance=P.max(1).round(2))
    fp = e[(e.classe == "normal") & (e.predit != "normal")]
    fn = e[(e.classe != "normal") & (e.predit == "normal")]
    return fp, fn

for nom, d in [("TEST", test), ("DÉFI", defi)]:
    fp, fn = erreurs(d)
    n_norm, n_ind = (d.classe == "normal").sum(), (d.classe != "normal").sum()
    print(f"{nom} : faux positifs {len(fp)}/{n_norm} ({len(fp)/n_norm:.0%}) ; faux négatifs {len(fn)}/{n_ind} ({len(fn)/n_ind:.0%})")
fp, fn = erreurs(defi)
print("\\nFaux positifs (défi)"); display(fp[["texte", "predit", "confiance", "difficulte"]])
print("Faux négatifs (défi)"); display(fn[["texte", "classe", "confiance", "difficulte"]])
fp_t, fn_t = erreurs(test)
print("Exemples d'erreurs sur le test"); display(pd.concat([fp_t.head(6), fn_t.head(6)])[["texte", "classe", "predit", "confiance", "source"]])
pd.concat([erreurs(d)[i].assign(jeu=n, type=t) for n, d in [("test", test), ("defi", defi)] for i, t in [(0, "faux_positif"), (1, "faux_negatif")]]
          ).drop(columns=["x", "groupe"], errors="ignore").to_csv("data/erreurs.csv", index=False)
""")
md("""
## 10. Règle de validation humaine
Un commentaire est **publié automatiquement** seulement si le modèle prédit `normal` avec une probabilité ≥ seuil. Tout le reste part dans la **file de modération**. Le seuil est examiné sur des prédictions de validation croisée. Aucune suppression automatique.
""")
code("""
P = cross_val_predict(clone(modele), dev.x, dev.classe, cv=cv, method="predict_proba")
idx = list(modele.classes_).index("normal")
pred_v = modele.classes_[P.argmax(1)]
lignes = []
for s in [0.5, 0.6, 0.7, 0.8, 0.9]:
    publie = (pred_v == "normal") & (P[:, idx] >= s)
    lignes.append({"seuil": s, "part publiée automatiquement": publie.mean(),
                   "indésirables qui passent": (publie & (dev.classe != "normal")).sum() / (dev.classe != "normal").sum()})
compromis = pd.DataFrame(lignes).round(3); display(compromis)
SEUIL = 0.7
P = modele.predict_proba(test.x); publie = (modele.classes_[P.argmax(1)] == "normal") & (P[:, idx] >= SEUIL)
fuite = (publie & (test.classe != "normal")).sum() / (test.classe != "normal").sum()
print(f"Au seuil {SEUIL} sur le test : {publie.mean():.0%} publiés automatiquement, {fuite:.1%} des indésirables passent")
""")
md("""
### Filet de sécurité par règles
L'application envoie aussi en modération tout commentaire contenant un lien, un e-mail, un téléphone ou un appel à l'action commercial (`src/regles.py`).
Ces règles ont été ajoutées **après** observation des erreurs du jeu défi : le chiffre « défi » ci-dessous n'est donc pas une évaluation indépendante.
""")
code("""
from src.regles import signaux
def fuite_avec_regles(d, textes):
    P = modele.predict_proba(d.x)
    publie = (modele.classes_[P.argmax(1)] == "normal") & (P[:, idx] >= SEUIL)
    regle = np.array([not signaux(t) for t in textes])
    ind = (d.classe != "normal").to_numpy()
    return {"indésirables publiés sans règles": int((publie & ind).sum()), "avec règles": int((publie & regle & ind).sum()), "total indésirables": int(ind.sum())}
print("test", fuite_avec_regles(test, test.texte))
print("défi", fuite_avec_regles(defi, [anonymiser(t) for t in defi.texte]))
""")
md("## 11. Export du modèle pour l'application")
code("""
joblib.dump(modele, "models/modele.joblib", compress=3)
json.dump({"modele": meilleur, "seuil": SEUIL, "n": len(df),
           "f1_test": round(float(f1_score(test.classe, pred, average="macro")), 3),
           "f1_defi": round(float(f1_score(defi.classe, modele.predict(defi.x), average="macro")), 3)},
          open("models/infos.json", "w"), ensure_ascii=False)
open("models/infos.json").read()
""")
md("""
## Limites et suite
- Le spam est synthétique : les scores sur cette classe sont optimistes par rapport à de vrais commentaires.
- MLMA vient de Twitter, collecté par mots-clés (thèmes polémiques) : le modèle peut associer certains sujets ou groupes à l'insulte. À surveiller (biais).
- Suite : annoter de vrais commentaires (via la file de modération), réentraîner, puis essayer un ajustement léger d'un modèle pré-entraîné (CamemBERT).
""")
nb.cells = C
nb.metadata.kernelspec = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, "notebook.ipynb")
