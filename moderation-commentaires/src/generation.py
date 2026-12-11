"""Exemples SYNTHÉTIQUES en français, générés à partir de gabarits.

Pourquoi : le corpus public utilisé (MLMA) ne contient ni publicité/spam, ni commentaires
« ordinaires » (avis, questions, remerciements). Chaque ligne garde l'identifiant de son gabarit
pour qu'un même gabarit ne soit jamais à la fois en apprentissage et en test.
"""
import random
import re

SLOTS = {
    "produit": ["iPhone", "téléphone", "casque", "sac", "parfum", "ordinateur", "montre", "maillot"],
    "somme": ["50€", "200€", "500€", "1000€", "3000 euros", "150 000 FCFA", "2000 DH"],
    "pct": ["30%", "50%", "70%", "90%"],
    "lien": ["http://bit.ly/x9k2", "www.promo-flash.xyz", "https://gagnez-vite.net/go", "monsite-deals.com"],
    "tel": ["+33 6 12 34 56 78", "07 89 45 12 36", "+212 6 61 23 45 67", "+221 77 123 45 67"],
    "pseudo": ["@crypto_king", "@promo.officiel", "@gain_rapide", "@boutique_vip"],
    "sujet": ["la vidéo", "l'article", "le tutoriel", "le cours", "la présentation", "le reportage", "le podcast"],
    "adj": ["intéressant", "clair", "utile", "bien expliqué", "complet", "original", "agréable à suivre"],
    "theme": ["Python", "la cuisine", "l'économie", "le football", "l'histoire", "la santé", "l'IA", "le climat"],
    "jour": ["lundi", "mardi", "vendredi", "samedi", "la semaine prochaine", "demain"],
    "cible": ["toi", "l'auteur", "ce gars", "cette fille", "ce type"],
    "idiot": ["idiot", "imbécile", "abruti", "crétin", "débile", "bouffon", "taré", "guignol"],
    "nul": ["nul", "minable", "pathétique", "lamentable", "ridicule", "pitoyable"],
    "merde": ["de la merde", "une bouse", "un torchon", "une daube", "une honte"],
}

PUB = [
    "Gagnez {somme} par jour depuis chez vous, infos ici {lien}",
    "PROMO {pct} sur tous les {produit} !! Commandez vite {lien}",
    "Je vends {produit} neuf pas cher, contactez-moi sur WhatsApp {tel}",
    "Félicitations, vous avez été tiré au sort ! Réclamez votre {produit} gratuit {lien}",
    "Abonnez-vous à ma chaîne, je rends l'abonnement à tout le monde",
    "Sub4sub ? abonne toi à moi et je m'abonne à toi",
    "Investissez dans la crypto avec {pseudo}, il m'a fait gagner {somme} en une semaine",
    "Prêt d'argent rapide sans justificatif, écrivez à finance.express@gmail.com",
    "Perdez 10 kilos en 2 semaines sans régime, voir {lien}",
    "Clique sur mon profil pour des photos exclusives",
    "Besoin d'un marabout puissant ? Retour d'affection garanti, appelez le {tel}",
    "Livraison gratuite aujourd'hui seulement sur notre boutique {lien}",
    "Followers et likes pas chers, 1000 abonnés pour {somme}, DM {pseudo}",
    "Merci pour {sujet} ! Au fait allez voir ma boutique {lien}",
    "J'ai trouvé une méthode pour toucher {somme} par mois, envoyez INFO en privé",
    "Votre compte va être suspendu, confirmez vos identifiants sur {lien}",
    "Offre limitée : {produit} à moins {pct}, stock presque épuisé",
    "Partagez ce message à 10 personnes sinon vous aurez 7 ans de malchance",
    "Qui veut des {produit} de marque à petit prix ? MP moi",
    "Code promo VIP20 pour {pct} de réduction, profitez-en",
    "Recrutement urgent travail à domicile, {somme} par semaine, sans diplôme",
    "Regardez ma nouvelle vidéo sur ma chaîne svp ça m'aiderait beaucoup",
    "Formation trading offerte, places limitées, inscription {lien}",
    "Maillots et chaussures originaux disponibles, commandez au {tel}",
    "Moi aussi j'étais fauché avant de découvrir {pseudo}, foncez",
    "Casino en ligne : 100 tours gratuits à l'inscription {lien}",
    "Suivez {pseudo} pour des bons plans tous les jours",
    "Nous réparons tous vos {produit}, devis gratuit au {tel}",
    "URGENT dernière chance de gagner {somme}, répondez OUI",
    "Super contenu ! Passe voir mon profil, tu vas adorer",
    "Argent facile garanti, doublez votre mise en 24h {lien}",
    "Visa et travail à l'étranger assurés, contactez notre agence {tel}",
]

NORMAL = [
    "Merci beaucoup pour {sujet}, c'était vraiment {adj}.",
    "J'ai trouvé {sujet} très {adj}, bravo à toute l'équipe",
    "Est-ce que vous pourriez faire la même chose sur {theme} ?",
    "Je ne suis pas d'accord avec la conclusion, mais {sujet} reste {adj}",
    "Franchement {sujet} m'a déçu, je m'attendais à plus de détails",
    "Quelqu'un sait quand sort la suite ?",
    "J'ai commandé le {produit} {jour}, il est arrivé en bon état",
    "Le {produit} fonctionne bien mais la batterie est un peu faible",
    "À {jour} pour la prochaine séance !",
    "Où est-ce que je peux trouver les sources sur {theme} ?",
    "Vous pouvez consulter la documentation officielle ici {lien}, ça m'a aidé",
    "J'ai payé {somme} pour mon {produit} et je le regrette un peu",
    "Il y a une petite erreur vers la minute 3, sinon c'est {adj}",
    "Très bon point, je n'avais jamais vu {theme} sous cet angle",
    "Perso je préfère l'ancienne version, mais chacun ses goûts",
    "Courage pour la suite, continuez comme ça",
    "Je débute en {theme}, vous conseillez quoi pour commencer ?",
    "Le son est un peu bas sur cette vidéo, pensez-y pour la prochaine",
    "mdr le passage à la fin m'a tué",
    "svp qqn peut m'expliquer la deuxième partie j'ai pas compris",
    "Bonne fête à tous et à toutes !",
    "Je m'abonne, {sujet} était {adj}",
    "Ma commande n'est toujours pas arrivée, qui dois-je contacter ?",
    "La promotion annoncée en magasin n'était plus valable {jour}, dommage",
    "Je ne comprends pas pourquoi les gens s'énervent, débattons calmement",
    "Ce film est vraiment nul, je me suis ennuyé du début à la fin",
    "Quel match de fou hier soir, l'arbitrage était très discutable",
    "tkt c'est facile une fois que tu as installé le logiciel",
    "Condoléances à la famille, c'est une triste nouvelle",
    "J'ai testé la recette {jour}, toute la famille a adoré",
    "Vos explications sur {theme} sont meilleures que celles de mon prof",
    "Pouvez-vous mettre les diapos à disposition ?",
    # messages courts du quotidien
    'Salut à tous',
    "Bonjour à toute l'équipe",
    'Coucou, comment ça va ?',
    'Super {sujet}',
    'Génial, merci',
    'Top !',
    'Bravo à vous',
    'Très bon travail',
    "J'adore",
    'Excellent contenu',
    'Merci pour le partage',
    'Bonne continuation',
    'Trop bien',
    "Je suis d'accord",
    'Pas mal du tout',
    'Bonsoir tout le monde',
    'Belle découverte',
    "C'est noté, merci",
    'Hâte de voir la suite',
    'ok merci beaucoup',
]

INSULTE = [
    "T'es vraiment un {idiot}",
    "Quel {idiot} celui qui a fait {sujet}",
    "Ferme ta gueule {idiot}",
    "{cible} t'es {nul}, arrête tout",
    "C'est {merde} ton truc, espèce d'{idiot}",
    "Va te faire voir sale {idiot}",
    "Personne t'aime, tu es {nul}",
    "Mais quel {idiot} {cible}, c'est pas possible",
    "Dégage d'ici {idiot}",
    "Bande d'incapables, vous êtes {nul}",
    "Retourne à l'école avant de parler, {idiot}",
    "Ton {sujet} c'est {merde}",
    "Ta tronche me dégoûte",
    "connard va",
    "ptn mais t con ou quoi",
    "vous êtes tous des {idiot}s ici",
    "Franchement {cible} mériterait qu'on lui ferme son clapet, quel {idiot}",
    "tg personne ta demandé",
    "Espèce de grosse merde",
    "Il faut être complètement {idiot} pour penser ça",
]


def generer(n_par_gabarit: int = 12, graine: int = 42):
    rng = random.Random(graine)
    lignes, vus = [], set()
    for classe, gabarits, prefixe in [("publicite_spam", PUB, "P"), ("normal", NORMAL, "N"), ("insulte", INSULTE, "I")]:
        for i, gabarit in enumerate(gabarits):
            for _ in range(n_par_gabarit):
                texte = re.sub(r"\{(\w+)\}", lambda m: rng.choice(SLOTS[m.group(1)]), gabarit)
                if rng.random() < 0.3:
                    texte = texte.lower()
                if rng.random() < 0.2:
                    texte = texte.rstrip(".!?") + rng.choice([" !!", " ...", " 😂", " 👍" if classe != "insulte" else " 🤡"])
                if texte.lower() not in vus:
                    vus.add(texte.lower())
                    lignes.append({"texte": texte, "classe": classe, "source": "synthetique", "groupe": f"{prefixe}{i}"})
    return lignes
