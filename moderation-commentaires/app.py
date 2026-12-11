"""Prototype de filtrage de commentaires avec validation humaine."""
import json
import re
import sqlite3
from datetime import datetime

import joblib
import pandas as pd
import requests
import streamlit as st

from src.anonymisation import anonymiser
from src.features import CLASSES, NOMS, charger_nlp, nettoyer
from src.regles import signaux

st.set_page_config(page_title="Filtre de commentaires", layout="wide")
BASE = "moderation.db"
COULEURS = {"normal": "#15803D", "publicite_spam": "#B45309", "insulte": "#B91C1C"}
EXEMPLES = ["Merci pour cet article, très clair", "Gagnez 500€ par jour, cliquez ici www.argent.xyz",
            "Tu es vraiment un abruti", "G@gnez de l'arg3nt vite, lien en bio", "Votre service est catastrophique, trois semaines sans réponse"]


def badge(classe, confiance=None):
    """Pastille colorée (HTML statique : aucun texte d'utilisateur n'y entre)."""
    txt = NOMS[classe] + (f" · {confiance:.0%}" if confiance is not None else "")
    return (f'<span style="background:{COULEURS[classe]}1A;color:{COULEURS[classe]};border:1px solid {COULEURS[classe]}55;'
            f'padding:2px 10px;border-radius:999px;font-size:0.85rem;font-weight:600">{txt}</span>')


st.markdown("""<style>
.block-container{padding-top:2rem;max-width:1100px}
.hero{border-bottom:1px solid #D5DDE2;padding:0 0 1.1rem 0;margin-bottom:1.3rem}
.hero .kicker{margin:0 0 .35rem 0;font-size:.78rem;letter-spacing:.14em;font-weight:600;color:#0F766E}
.hero h1{color:#0F172A;font-size:2rem;font-weight:650;margin:0 0 .25rem 0;padding:0}
.hero .sub{margin:0;color:#475569}
button[role="tab"]{font-weight:500}
div[data-testid="stMetric"]{background:#F1F5F9;border-radius:10px;padding:.8rem 1rem}
</style>""", unsafe_allow_html=True)


def _lire_infos():
    """Lit infos.json en UTF-8, ou en cp1252 si le fichier a été écrit par Windows."""
    brut = open("models/infos.json", "rb").read()
    try:
        return brut.decode("utf-8")
    except UnicodeDecodeError:
        return brut.decode("cp1252")


@st.cache_resource
def charger():
    return joblib.load("models/modele.joblib"), charger_nlp(), json.loads(open("models/infos.json", "rb").read().decode("utf-8", errors="ignore") if False else _lire_infos())


modele, nlp, infos = charger()


def sql(requete, args=()):
    with sqlite3.connect(BASE) as cx:
        cx.row_factory = sqlite3.Row
        return [dict(r) for r in cx.execute(requete, args).fetchall()]


sql("""CREATE TABLE IF NOT EXISTS commentaires(
    id INTEGER PRIMARY KEY, date TEXT, texte TEXT, predit TEXT, confiance REAL,
    statut TEXT, classe_humaine TEXT, origine TEXT)""")


def classer(textes):
    """Anonymise puis classe une liste de textes."""
    anon = [anonymiser(t, nlp) for t in textes]
    probas = modele.predict_proba([nettoyer(t) for t in anon])
    return [(a, dict(zip(modele.classes_, p))) for a, p in zip(anon, probas)]


def enregistrer(texte, probas, seuil, origine):
    classe = max(probas, key=probas.get)
    statut = "publié" if classe == "normal" and probas[classe] >= seuil and not signaux(texte) else "en attente"
    sql("INSERT INTO commentaires(date,texte,predit,confiance,statut,origine) VALUES(?,?,?,?,?,?)",
        (datetime.now().isoformat(timespec="seconds"), texte, classe, float(probas[classe]), statut, origine))
    return classe, statut


def commentaires_youtube(lien, cle, maximum):
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", lien)
    if not m:
        raise ValueError("Lien YouTube non reconnu.")
    r = requests.get("https://www.googleapis.com/youtube/v3/commentThreads", timeout=20, params={
        "part": "snippet", "videoId": m.group(1), "maxResults": maximum, "textFormat": "plainText",
        "order": "time", "key": cle})
    if not r.ok:
        # Ne pas afficher l'URL : elle contient la clé
        raise ValueError(f"YouTube a refusé la demande (code {r.status_code}). Vérifiez la clé et la vidéo.")
    return [i["snippet"]["topLevelComment"]["snippet"]["textDisplay"] for i in r.json().get("items", [])]


def secret(nom):
    try:
        return st.secrets.get(nom, "")
    except Exception:
        return ""


st.markdown('<div class="hero"><p class="kicker">MODÉRATION DE COMMENTAIRES</p><h1>Filtrage de commentaires</h1>'
            '<p class="sub">Détection de spam et d\'insultes en français, avec validation humaine avant toute décision.</p></div>',
            unsafe_allow_html=True)
with st.sidebar:
    seuil = st.slider("Seuil de publication automatique", 0.5, 0.95, float(infos["seuil"]), 0.05,
                      help="Un commentaire est publié seul s'il est « normal » avec au moins cette probabilité.")
    st.caption(f"Modèle : {infos['modele']}\n\nF1 macro : test {infos['f1_test']} · cas difficiles {infos['f1_defi']}")
    st.caption("Les données personnelles (liens, e-mails, téléphones, pseudos, noms détectés) sont masquées avant enregistrement.")

fil, moderation, test, imports, stats = st.tabs(
    ["Publication", "Modération", "Tester", "Importer", "Tableau de bord"])

with fil:
    st.subheader("Article : « Apprendre à programmer en 2026 »")
    st.write("Donnez votre avis. Chaque commentaire est analysé avant d'apparaître.")
    with st.form("nouveau", clear_on_submit=True):
        texte = st.text_area("Votre commentaire", max_chars=1000)
        envoyer = st.form_submit_button("Publier", type="primary")
    if envoyer and texte.strip():
        (anon, probas), = classer([texte])
        _, statut = enregistrer(anon, probas, seuil, "site")
        if statut == "publié":
            st.success("Commentaire publié.")
        else:
            st.warning("Commentaire en attente de vérification par un modérateur.")
    publies = sql("SELECT * FROM commentaires WHERE statut='publié' AND origine='site' ORDER BY id DESC LIMIT 30")
    st.markdown(f"**Commentaires publiés ({len(publies)})**")
    for c in publies:
        with st.container(border=True):
            st.text(c["texte"])
            st.caption(c["date"].replace("T", " "))

with moderation:
    mot_de_passe = secret("MOD_PASSWORD")
    if mot_de_passe and st.text_input("Mot de passe modérateur", type="password") != mot_de_passe:
        st.info("Entrez le mot de passe pour accéder à la file.")
    else:
        attente = sql("SELECT * FROM commentaires WHERE statut='en attente' ORDER BY id DESC")
        st.markdown(f"**{len(attente)} commentaire(s) à vérifier**")
        for c in attente[:25]:
            with st.container(border=True):
                st.text(c["texte"])
                st.markdown("Proposition du modèle : " + badge(c["predit"], c["confiance"]) + f" &nbsp; origine : {c['origine']}",
                            unsafe_allow_html=True)
                col1, col2, col3 = st.columns([2, 1, 1])
                choix = col1.selectbox("Classe correcte", CLASSES, index=CLASSES.index(c["predit"]),
                                       format_func=NOMS.get, key=f"cl{c['id']}")
                if col2.button("Valider la classe", key=f"ok{c['id']}", type="primary"):
                    sql("UPDATE commentaires SET classe_humaine=?, statut=? WHERE id=?",
                        (choix, "publié" if choix == "normal" else "rejeté", c["id"]))
                    st.rerun()
                if col3.button("Ignorer", key=f"no{c['id']}"):
                    sql("UPDATE commentaires SET statut='ignoré' WHERE id=?", (c["id"],))
                    st.rerun()
        annotes = pd.DataFrame(sql("SELECT texte, classe_humaine AS classe, predit, date FROM commentaires WHERE classe_humaine IS NOT NULL"))
        if len(annotes):
            st.download_button("Télécharger les corrections (pour réentraîner)",
                               annotes.to_csv(index=False).encode("utf-8"), "corrections.csv", "text/csv")

with test:
    st.caption("Exemples rapides :")
    cols = st.columns(len(EXEMPLES))
    for i, ex in enumerate(EXEMPLES):
        if cols[i].button(ex[:28] + ("…" if len(ex) > 28 else ""), key=f"ex{i}", width="stretch"):
            st.session_state["texte_test"] = ex
    t = st.text_area("Texte à analyser (non enregistré)", key="texte_test", value="Gagnez 500€ par jour, cliquez ici www.exemple.xyz")
    if t.strip():
        (anon, probas), = classer([t])
        classe = max(probas, key=probas.get)
        st.markdown("### Résultat : " + badge(classe, probas[classe]), unsafe_allow_html=True)
        for c in CLASSES:
            st.progress(float(probas[c]), text=f"{NOMS[c]} : {probas[c]:.0%}")
        if signaux(anon):
            st.warning("Vérification humaine imposée par les règles : " + ", ".join(signaux(anon)))
        st.caption("Texte après anonymisation")
        st.code(anon, language=None, wrap_lines=True)

with imports:
    source = st.radio("Source", ["Fichier CSV", "Commentaires YouTube"], horizontal=True)
    textes, origine = [], ""
    if source == "Fichier CSV":
        f = st.file_uploader("CSV avec une colonne « texte »", type="csv")
        if f and st.button("Analyser le fichier"):
            d = pd.read_csv(f)
            if "texte" in d:
                textes, origine = d.texte.dropna().astype(str).head(500).tolist(), "csv"
            else:
                st.error("Colonne « texte » introuvable.")
    else:
        st.caption("Utilise l'API officielle YouTube Data v3 (clé Google Cloud, quota gratuit). Lecture seule.")
        lien = st.text_input("Lien de la vidéo")
        cle = secret("YOUTUBE_API_KEY") or st.text_input("Clé API YouTube", type="password")
        n = st.slider("Nombre de commentaires", 10, 100, 30)
        if st.button("Récupérer et analyser") and lien and cle:
            try:
                textes, origine = commentaires_youtube(lien, cle, n), "youtube"
                if not textes:
                    st.info("Aucun commentaire sur cette vidéo.")
            except (ValueError, requests.RequestException) as e:
                st.error(str(e) if isinstance(e, ValueError) else "Impossible de joindre YouTube.")
    if textes:
        lignes = []
        for anon, probas in classer(textes):
            classe, statut = enregistrer(anon, probas, seuil, origine)
            lignes.append({"texte": anon, "classe": NOMS[classe], "confiance": round(float(probas[classe]), 2), "statut": statut})
        res = pd.DataFrame(lignes)
        st.success(f"{len(res)} commentaires analysés ; {(res.statut == 'en attente').sum()} envoyés en modération.")
        st.dataframe(res, width="stretch", hide_index=True)
        st.download_button("Télécharger les résultats", res.to_csv(index=False).encode("utf-8"), "resultats.csv", "text/csv")

with stats:
    d = pd.DataFrame(sql("SELECT * FROM commentaires"))
    if d.empty:
        st.info("Aucun commentaire pour le moment.")
    else:
        a, b, c = st.columns(3)
        a.metric("Commentaires analysés", len(d))
        b.metric("En attente", int((d.statut == "en attente").sum()))
        revus = d[d.classe_humaine.notna()]
        c.metric("Accord modèle / modérateur", f"{(revus.predit == revus.classe_humaine).mean():.0%}" if len(revus) else "—")
        st.bar_chart(d.predit.map(NOMS).value_counts())
        if len(revus):
            fp = int(((revus.classe_humaine == "normal") & (revus.predit != "normal")).sum())
            fn = int(((revus.classe_humaine != "normal") & (revus.predit == "normal")).sum())
            st.write(f"Parmi les commentaires revus : **{fp}** faux positif(s), **{fn}** faux négatif(s).")
