# Typologie et règles d'annotation

| Classe | Définition | Exemples |
|---|---|---|
| `normal` | Avis, question, remerciement, critique du contenu, même vive ou familière | « Pas convaincu par vos arguments » |
| `publicite_spam` | Promotion non sollicitée, arnaque, demande d'abonnement, chaîne à partager | « Abonne-toi à ma chaîne » |
| `insulte` | Terme injurieux, mépris ou menace visant une personne ou un groupe | « Quel abruti » |

## Règles de décision
1. On juge l'intention du message, pas la présence d'un mot : une critique dure d'un produit reste `normal`.
2. Une insulte **citée** pour la dénoncer reste `normal`.
3. Un lien utile et en rapport avec la discussion reste `normal` ; un lien commercial ou sans rapport est `publicite_spam`.
4. Compliment suivi d'une promotion : `publicite_spam`.
5. Insulte et publicité dans le même message : `insulte` (le plus grave l'emporte).
6. Cas douteux : ne pas annoter, demander un second avis.

## Correspondance avec le corpus MLMA
| Étiquette MLMA | Classe |
|---|---|
| `normal` seul | `normal` |
| `offensive`, `abusive`, `hateful`, `disrespectful` (et leurs combinaisons) | `insulte` |
| `fearful`, ou toute combinaison contenant `normal` ou `fearful` | écartée (ambiguë) |

Ces règles guident la file de modération. Les étiquettes MLMA viennent de leurs auteurs et n'ont pas été ré-annotées.

## Anonymisation
Liens, e-mails, IBAN, téléphones et pseudos sont remplacés par des balises (expressions régulières) ; les noms de personnes par `<NOM>` (spaCy). La détection des noms est imparfaite : relire avant de publier de nouvelles données.
