"""Préparation du texte et embeddings (utilisé par le notebook ET par l'application)."""
import re
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

CLASSES = ["normal", "publicite_spam", "insulte"]
NOMS = {"normal": "Normal", "publicite_spam": "Publicité / spam", "insulte": "Insulte"}
_BALISES = {"<URL>": " balise_lien ", "<EMAIL>": " balise_email ", "<TEL>": " balise_tel ",
            "<USER>": " ", "<NOM>": " ", "<IBAN>": " balise_iban "}


def nettoyer(texte: str) -> str:
    for balise, mot in _BALISES.items():
        texte = texte.replace(balise, mot)
    texte = re.sub(r"(.)\1{2,}", r"\1\1", texte.lower())   # "suuuuper" -> "suuper"
    return re.sub(r"\s+", " ", texte).strip()


_NLP = None


def charger_nlp():
    global _NLP
    if _NLP is None:
        import spacy
        try:
            _NLP = spacy.load("fr_core_news_md")
        except OSError:
            # Modèle absent de CET interpréteur (cas fréquent avec Jupyter/Anaconda) : on l'installe
            import subprocess, sys
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q",
                "https://github.com/explosion/spacy-models/releases/download/fr_core_news_md-3.8.0/fr_core_news_md-3.8.0-py3-none-any.whl"])
            import importlib
            importlib.invalidate_caches()
            _NLP = spacy.load("fr_core_news_md")
    return _NLP


class EmbeddingsSpacy(BaseEstimator, TransformerMixin):
    """Moyenne des vecteurs de mots français pré-entraînés (300 dimensions)."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        nlp = charger_nlp()
        return np.vstack([nlp.make_doc(t).vector for t in X])

    def __sklearn_is_fitted__(self):
        return True
