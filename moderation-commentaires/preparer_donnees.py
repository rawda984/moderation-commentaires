"""Construit data/dataset_anonymise.csv à partir de MLMA (tweets français) et des exemples synthétiques."""
import pandas as pd
from src.anonymisation import anonymiser
from src.features import charger_nlp
from src.generation import generer

nlp = charger_nlp()
brut = pd.read_csv("data/raw/mlma_fr.csv")
insultants = {"offensive", "abusive", "hateful", "disrespectful"}


def etiqueter(sentiment):
    # Règles d'annotation (voir REGLES_ANNOTATION.md) : on écarte les cas ambigus
    if sentiment == "normal":
        return "normal"
    parts = set(sentiment.split("_"))
    return "insulte" if parts <= insultants else None


brut["classe"] = brut.sentiment.map(etiqueter)
ecartes = int(brut.classe.isna().sum())
mlma = brut.dropna(subset=["classe"]).rename(columns={"tweet": "texte"})
# Équilibrage : au plus 1,3 insulte par message normal
n_ins = int((mlma.classe == "normal").sum() * 1.3)
mlma = pd.concat([mlma[mlma.classe == "normal"], mlma[mlma.classe == "insulte"].sample(n_ins, random_state=42)])
mlma = mlma[["texte", "classe"]].assign(source="mlma")
mlma["groupe"] = [f"T{i}" for i in range(len(mlma))]

df = pd.concat([mlma, pd.DataFrame(generer())], ignore_index=True)
df["texte"] = [anonymiser(t, nlp) for t in df.texte]
df = df.drop_duplicates("texte").reset_index(drop=True)
df.to_csv("data/dataset_anonymise.csv", index=False)
print(f"{len(df)} lignes ; {ecartes} tweets ambigus écartés")
print(df.groupby(["source", "classe"]).size())
