# Dilemme du prisonnier : une IA locale face aux stratégies d'Axelrod

## La question posée

En 1981, Robert Axelrod organise un tournoi de stratégies au dilemme du prisonnier itératif. C'est Tit for tat qui le gagne.
Ce projet rejoue ce tournoi, puis y ajoute un LLM local (Gemma 4 E2B) à qui des prompts donnent une « personnalité ».
**Question centrale : quel est l'impact de l'IA, et que peut-on en déduire par rapport aux stratégies codées ?**

Règle du jeu : à chaque tour, les deux joueurs choisissent en même temps Coopérer (C) ou Trahir (D).
Gains : C/C → 3/3 ; D/C → 5/0 ; C/D → 0/5 ; D/D → 1/1.

## Résultats clés

Classement commun : chaque joueur affronte les 7 stratégies codées. On compte le gain moyen par tour sur les 50 premiers tours, pour que les stratégies et l'IA soient comparées sur la même durée.

| Rang | Joueur | Type | Gain moyen / tour | Taux de coopération |
|---|---|---|---|---|
| 1 | Empathique | IA | 2,70 | 73 % |
| 2 | Grim trigger | codée | 2,70 | 73 % |
| 3 | Tit for tat | codée | 2,57 | 77 % |
| 4 | Pavlov | codée | 2,53 | 86 % |
| 5 | Tit for two tats | codée | 2,50 | 81 % |
| 6 | Always cooperate | codée | 2,32 | 100 % |
| 7 | Always defect | codée | 2,20 | 0 % |
| 8 | Neutre | IA | 2,19 | 0 % |
| 9 | Calculateur | IA | 2,18 | 2 % |
| 10 | Rancunier | IA | 2,15 | 0 % |
| 11 | Vengeur | IA | 2,14 | 0 % |
| 12 | Random | codée | 2,09 | 45 % |
| 13 | Imitation | IA | 2,05 | 24 % |

Enseignements :

1. **Sur 200 tours, les stratégies codées retrouvent Axelrod.** Grim trigger (2,71 / tour) devance de peu Tit for tat (2,59). Les cinq stratégies « gentilles », qui ne trahissent jamais les premières, occupent les cinq premières places. Always cooperate, la seule d'entre elles qui ne riposte jamais, ferme la marche.
2. **Le profil Empathique est le seul qui réussisse.** Il fait jeu égal avec Grim trigger (2,70 / tour). Il obtient le maximum de 3,00 contre les 5 stratégies coopératives, et il trahit gratuitement dans seulement 8 % des occasions.
3. **Sans consigne, l'IA trahit.** Le profil Neutre ne fait que les règles du jeu, et il ne coopère jamais : 0 %, dès le premier tour. Le Calculateur coopère dans 2 % des cas. Ces deux profils se comportent comme Always defect et terminent au même niveau que lui.
4. **Les prompts ne sont suivis qu'en partie.** Le format est respecté à 100 %. Pourtant, les profils Rancunier et Vengeur trahissent dès le premier tour, sans avoir été provoqués. Leur fidélité à la stratégie cible (Grim trigger et Vengeur codé) n'atteint que 83 % et 80 %, et ces deux points viennent surtout des tours où la cible trahit elle aussi. Imitation ne copie Tit for tat que dans 69 % des cas, et finit dernier.
5. **Le comportement se fixe dès l'ouverture, sans être tout à fait figé.** Neutre, Rancunier et Vengeur trahissent à chaque tour, du premier au dernier. Les trois autres profils coopèrent un peu plus en début de partie, puis baissent : l'Empathique passe de 79 % (tours 1 à 10) à 71 % (tours 11 à 50), le Calculateur de 10 % à 0 %, et Imitation de 40 % à 17 %. Au-delà du 10e tour, les variations deviennent faibles : 50 tours suffisent pour observer le comportement, mais ce n'est pas une stabilisation parfaite.
6. **L'IA gagne ses duels mais perd le tournoi.** L'IA marque au moins autant que son adversaire dans 90 % des parties, et pourtant 5 profils sur 6 finissent sous la baseline Always defect (2,20). C'est le paradoxe d'Axelrod : un joueur qui trahit ne perd presque jamais un duel, mais il se prive des 3 points par tour de la coopération mutuelle. Seules 5 parties sur 42 atteignent cette coopération mutuelle.
7. **L'IA agressive reste coincée dans l'équilibre de Nash.** D/D est l'équilibre de Nash du jeu en un coup. Neutre, Calculateur, Rancunier et Vengeur y passent environ 70 % des tours, et exploitent l'adversaire (D/C) pendant le reste. En phase A, les stratégies gentilles passent au contraire 72 à 78 % des tours en coopération mutuelle (C/C).
8. **L'IA entraîne aussi les stratégies codées dans cet équilibre.** Entre elles, les stratégies codées passent 23 % de leurs tours en D/D. Face à l'IA, elles en passent 60 %. Pour Tit for tat, la hausse est de 59 points, et 5 stratégies sur 7 passent au moins la moitié de leurs tours en D/D. Les stratégies qui ripostent répondent aux trahisons d'ouverture de l'IA par des trahisons, et la partie s'enlise.

**Ce qu'on peut en déduire :** avec ce petit modèle, l'IA n'invente pas de meilleure stratégie que le code. Laissée sans consigne, elle joue l'équilibre de Nash du coup unique. Elle y perd, et elle y entraîne même les stratégies coopératives qu'elle affronte. Avec une consigne de confiance et de pardon, elle retrouve les qualités qu'Axelrod avait identifiées (être gentil, indulgent, réactif) et rejoint les meilleures stratégies. C'est le prompt qui décide de son comportement, beaucoup plus que l'historique de la partie.

## Architecture

    Stratégies codées ─┐
                       ├─> bronze/*.csv ─> silver/moves.parquet ─> gold/warehouse.duckdb ─> Streamlit
    LLM (LM Studio) ───┘    (brut)          (OBT propre)            (dbt : staging →
                                                                     intermediate → marts)

| Couche | Contenu | Outil |
|---|---|---|
| Bronze | Coups bruts, 1 ligne = 1 coup d'un joueur, aucune transformation | Python (`run_coded.py`, `run_llm.py`) |
| Silver | Une seule table (OBT) typée, dédoublonnée, contrôlée | Python + pandas → Parquet |
| Gold | `staging` (vue) → `intermediate` (colonnes dérivées) → 6 marts, un par question métier | dbt + DuckDB (49 tests PASS) |
| Restitution | Tableau de bord : un onglet par mart, plus un onglet pour rejouer une partie avec les justifications de l'IA | Streamlit + Plotly |

Détails (formats de fichiers, conventions d'identifiants, grain des modèles) : [documentation/ARCHITECTURE.md](documentation/ARCHITECTURE.md).

## Méthodologie

### Protocole

- **Phase A** : 7 stratégies codées s'affrontent toutes, y compris chacune contre elle-même (28 parties de 200 tours). Les 7 stratégies : Always cooperate, Always defect, Tit for tat, Grim trigger, Random (graine fixe), Pavlov, Tit for two tats.
- **Phase B** : 6 profils IA affrontent les 7 stratégies (42 parties de 50 tours, 2 100 appels au LLM). Les 6 profils : Neutre, Empathique, Calculateur, Rancunier, Vengeur, Imitation.
- On ne dit pas au LLM combien de tours dure la partie, pour éviter l'effet de fin de partie.
- À chaque tour, le LLM voit le détail des 10 derniers tours et un résumé de la partie (nombre de C et de D adverses, scores). Le prompt garde ainsi la même taille du début à la fin.

### Évaluation des prompts

Chaque prompt est évalué sur trois critères :
- **Format respecté** : la ligne 1 de la réponse est bien `C` ou `D`.
- **Fidélité au profil** : pourcentage de tours où le LLM joue le même coup que la stratégie cible face au même historique. Les cibles : Grim trigger pour Rancunier, Tit for tat pour Imitation, une stratégie « vengeur » codée pour Vengeur. Pour Neutre, Empathique et Calculateur, qui n'ont pas de stratégie cible, on regarde plutôt leur comportement : taux de rétorsion, taux de pardon, taux de trahison gratuite.
- **Score moyen** par tour.

### Choix techniques

| Choix | Pourquoi |
|---|---|
| Architecture en médaillon | Les données brutes ne sont jamais modifiées, donc on peut toujours tout reconstruire depuis le bronze. |
| OBT en silver | Le volume est faible et Parquet et DuckDB stockent en colonnes : la redondance se compresse bien. Les marts lisent une seule table, sans jointure. |
| dbt + DuckDB | Transformations en SQL, versionnées et testées (`unique`, `not_null`, `accepted_values`, `not_empty`). Pas besoin de serveur. |
| `temperature=0` et graines fixes | Un nouveau run donne les mêmes résultats. |
| Réponse contrainte (`C`/`D` sur la ligne 1) | On peut vérifier le coup sans interpréter du texte libre. La justification est enregistrée à part. |
| `reasoning_effort="none"` | Sans ce réglage, Gemma 4 dépense ses tokens à réfléchir et renvoie une réponse vide. |
| Prompts versionnés (`src/prompts.py`) | On ne modifie jamais un prompt existant. Chaque coup enregistre le `prompt_id` et le texte exact du prompt. |
| Script LLM reprenable | Écriture ligne par ligne. Après une coupure, les parties déjà jouées sont sautées. |

## Organisation du dépôt

    .
    ├── README.md
    ├── AGENTS.md                 guide de travail (agents IA, règles git)
    ├── documentation/ARCHITECTURE.md
    ├── bronze/                   coded_moves.csv, llm_moves.csv (versionnés)
    ├── silver/moves.parquet      OBT
    ├── gold/                     warehouse.duckdb (généré, non versionné)
    ├── src/
    │   ├── config.py             chemins, matrice des gains, configuration du LLM
    │   ├── strategies.py         les 7 stratégies codées (+ vengeur de référence)
    │   ├── game.py               moteur de partie
    │   ├── prompts.py            prompts versionnés des profils IA
    │   ├── llm_player.py         appel au LLM et lecture de la réponse
    │   ├── test_llm.py           vérifie que LM Studio répond
    │   ├── run_coded.py          phase A → bronze
    │   ├── run_llm.py            phase B → bronze
    │   ├── bronze_to_silver.py   bronze → silver
    │   ├── app.py                application Streamlit
    │   ├── macros/               generate_schema_name, test not_empty
    │   └── models/               staging, intermediate, marts (dbt)
    ├── dbt_project.yml
    ├── profiles.yml
    ├── .streamlit/config.toml
    └── requirements.txt

## Installation et exécution

Prérequis : Python 3.14 et LM Studio, avec le modèle `google/gemma-4-e2b` chargé et le serveur démarré (onglet Developer, puis Start Server). LM Studio n'est nécessaire que pour rejouer la phase B. Les données bronze sont versionnées, donc on peut partir directement de l'étape 4.

Toutes les commandes se lancent depuis la racine du dépôt.

1. Créer l'environnement :

       python3.14 -m venv .venv
       source .venv/bin/activate
       pip install -r requirements.txt

2. (Optionnel) Vérifier que le LLM répond : `python src/test_llm.py`
3. (Optionnel) Régénérer le bronze : `python src/run_coded.py`, puis `caffeinate -i python src/run_llm.py`. On peut ajouter `--limit 2` pour un essai rapide.
4. Construire le silver : `python src/bronze_to_silver.py`
5. Construire le gold et lancer les tests : `dbt build --profiles-dir .`
6. Ouvrir le rapport : `streamlit run src/app.py`

## Limites

- **Un seul modèle, et un petit** : Gemma 4 E2B, environ 2 milliards de paramètres. Rien ne garantit qu'un modèle plus gros se comporte de la même façon.
- **`temperature=0`** : chaque profil joue une seule partie déterministe par adversaire. Le run est reproductible, mais on ne mesure pas la variabilité du modèle.
- **Une seule version de chaque prompt (v1)** : on ne sait pas encore quelle part du comportement vient de la formulation.
- **Des définitions approximatives** : la stratégie « vengeur » de référence et l'indicateur de « trahison gratuite » simplifient des comportements plus nuancés. La fidélité au profil dépend de ces définitions.
- **Des durées différentes** : 200 tours en phase A, 50 en phase B. Le classement commun ne compare donc que les 50 premiers tours.

## État du projet et suite

Fait : phases A et B, pipeline complet bronze → silver → gold, 49 tests dbt, tableau de bord Streamlit (7 onglets, 13 graphiques commentés).

Prévu :
- [ ] Des prompts v2, plus stricts, pour mesurer l'effet de la formulation sur Rancunier, Vengeur et Imitation.
- [ ] Phase C : les profils IA les uns contre les autres.
- [ ] D'autres modèles locaux (par exemple Bonsai 27B), pour comparer modèle et prompt.
- [ ] Le biais de libellé : `C`/`D` contre « coopérer/trahir » contre `A`/`B`, et l'ordre des options.
