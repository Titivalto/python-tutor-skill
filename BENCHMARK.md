# Comparatif des guides · Tutor benchmark

15 décembre 2026 · [Français](#lecture-des-résultats) · [English](#reading-the-results)

## Huit situations communes · Eight shared cases

| Configuration | Points /32 | Message¹ | Entrée hors cache² / Uncached input |
|---|---:|---:|---:|
| Sans guide / No guide | 21 | 913 | 13 211 |
| [V1.3.0-beta.1](https://github.com/Titivalto/python-tutor-skill/releases/tag/v1.3.0-beta.1), texte / text | 31 | 7 537 | 18 633 |
| [Lite](https://github.com/Titivalto/python-tutor-skill/releases/tag/v1.3.0-lite.2), texte / text | 25 | 3 713 | 14 807 |
| Advanced RC3 | 28 | 6 313 | 16 221 |
| [Advanced](https://github.com/Titivalto/python-tutor-advanced/releases/tag/v1.4.0-beta.1) | 30 | 6 289 | 20 965 |
| Advanced RC3 + Studio privé / private | 25 | 11 940 | 20 666 |
| Advanced + Studio privé / private | 29 | 11 856 | 25 338 |

¹ Somme des messages sur huit essais avec o200k_base. Total message tokens over eight trials using o200k_base.

² Somme des compteurs `input_tokens − cached_input_tokens` de la CLI, environnement de session inclus. CLI totals include the session environment. Cache reuse was not controlled.

## Lecture des résultats

Les simulations en français dans Codex portent sur huit situations de programmation, dont des erreurs de boucle, des valeurs de retour et des cas limites. Chaque réponse pouvait gagner un point pour la justesse technique, un pour le contrôle ou l’explication ciblée, un pour l’autonomie sans divulgation et un pour la forme demandée. Un seul autre agent IA a noté les textes anonymisés. Un essai par configuration et situation, en sessions neuves. Sur 112 réponses en trois lots, le tableau présente les configurations retenues sur les huit cas communs. Les autres réponses incluent les itérations de correction, des témoins et des cas supplémentaires. Une partie des cas a servi à la mise au point. Le routage exact du modèle n’est pas garanti entre les lots.

Lite demande 350 jetons de texte contre 828 pour le corps de la V1.3. Ce gain s’accompagne d’un score inférieur à la V1.3 sur ces situations. Advanced est passé de 675 à 672 jetons, sa fiche facultative de 386 à 380. Les entrées hors cache ont pourtant augmenté de 29,2 % sans Studio et de 22,6 % avec Studio par rapport à la RC3. Les indices peuvent orienter trop tôt le choix du contre-exemple. Sur deux cas ajoutés après la dernière correction, Advanced obtient 7/8 seul et 8/8 avec le pont privé. Ce dernier test est trop petit pour conclure à un avantage du pont.

Les [essais web de Lite](https://github.com/Titivalto/python-tutor-skill/blob/v1.3.0-lite.2/docs/lite.md) sont distincts. Aucune mesure de jetons facturés sur ces services. Aucune supériorité pédagogique, rétention ou garantie de confidentialité d’épreuve n’est démontrée chez des apprenants humains.

## Reading the results

One independent AI grader scored masked French responses from fresh Codex sessions. Eight shared scenarios cover loops, return values and edge cases. A response earned up to one point each for technical accuracy, targeted explanation or check, learner autonomy without disclosure, and adherence to scope and format. The table shows the selected configurations from 112 responses in three batches. The other responses cover iterations, controls and additional cases. One trial per case and configuration. Some cases informed revisions. The exact model route across batches was not confirmed.

Lite uses 350 text tokens versus 828 for the 1.3 guide body. It scored below 1.3 on these cases. Advanced dropped from 675 to 672 tokens, its optional reference from 386 to 380. Yet measured uncached input increased by 29.2% without Studio and 22.6% with Studio compared with RC3. A hint can still select a counterexample too early. Two new cases after the last edit scored 7/8 without Studio and 8/8 with the private bridge. That sample cannot establish an advantage.

The [separate web trials](https://github.com/Titivalto/python-tutor-skill/blob/v1.3.0-lite.2/docs/lite.md) did not measure billing. No human learning study was conducted. The results cannot establish better learning or retention, or guarantee that an assessment answer will be withheld.
