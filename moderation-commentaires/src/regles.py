"""Filet de sécurité : signaux qui imposent une vérification humaine, quel que soit l'avis du modèle."""
import re

SIGNAUX = {
    "lien": r"<URL>",
    "e-mail ou téléphone": r"<EMAIL>|<TEL>|<IBAN>",
    "appel à l'action commercial": r"abonne[ -]?(toi|z)|lien en bio|contacte[zr]?[ -](moi|nous|le|la)|whatsapp|telegram|code promo",
}


def signaux(texte_anonymise: str) -> list:
    return [nom for nom, motif in SIGNAUX.items() if re.search(motif, texte_anonymise, re.I)]
