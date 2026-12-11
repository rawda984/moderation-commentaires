"""Anonymisation : liens, e-mails, téléphones, IBAN, pseudos et noms de personnes."""
import re

_REGLES = [
    (re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+"), "<EMAIL>"),
    (re.compile(r"(https?://\S+|www\.\S+|\b[\w-]+\.(com|fr|net|org|ly|io|xyz|me|ma|sn|ci|cm|be|ch|ca)\b(/\S*)?|@url)", re.I), "<URL>"),
    (re.compile(r"\b[A-Z]{2}\d{2}(\s?[A-Z0-9]{4}){3,7}(\s?[A-Z0-9]{1,3})?\b"), "<IBAN>"),
    (re.compile(r"(?<!\w)(\+|00)?\d([\s.-]?\d){8,13}(?!\w)"), "<TEL>"),
    (re.compile(r"(?<!\w)@\w+"), "<USER>"),
]


def anonymiser(texte: str, nlp=None) -> str:
    """Remplace les données personnelles par des balises. `nlp` (spaCy) masque aussi les noms."""
    texte = str(texte)
    for motif, balise in _REGLES:
        texte = motif.sub(balise, texte)
    if nlp is not None:
        for ent in reversed(nlp(texte).ents):
            # On n'accepte que les noms à majuscule pour limiter les faux positifs de la NER
            if ent.label_ == "PER" and ent.text[:1].isupper() and "<" not in ent.text and len(ent.text) > 2:
                texte = texte[:ent.start_char] + "<NOM>" + texte[ent.end_char:]
    return texte
