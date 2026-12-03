# Spanish error codes
Each entry is CODE | area | description. Use only listed codes; never invent codes.
Group grammar/punctuation/cohesion/style by code; vocab/collocation/preposition/spelling by wrong phrase.

## Gender, articles, agreement, plurals
G-ART-GENDER      | grammar     | Wrong noun gender/article (el problema, la mano)
G-ART-MISSING     | grammar     | Missing article
G-ART-WRONG       | grammar     | Extra/wrong article (el/un, lo)
G-AGREE-GENDER    | grammar     | Adjective/article gender disagrees with noun
G-AGREE-NUMBER    | grammar     | Singular/plural disagreement
G-PLURAL          | grammar     | Wrong plural form (-s/-es, z->c)
G-PRONOUN-SUBJ    | grammar     | Redundant/missing subject pronoun; Spanish often omits yo/tú
G-PRONOUN-OBJ     | grammar     | Wrong object pronoun or placement (lo/la/le, me/te/se)
G-POSSESSIVE      | grammar     | Wrong possessive (mi/mío, su)
G-COMPARATIVE     | grammar     | Wrong comparative/superlative

## Ser/estar and verbs
G-SER-ESTAR       | grammar     | Confusing ser and estar
G-HABER-TENER     | grammar     | Confusing haber/tener/hay (hay, tengo que, hay que)
G-GUSTAR          | grammar     | Wrong gustar-type construction (me gusta/me gustan, reversed subject)
G-VERB-CONJ       | grammar     | Wrong person/number conjugation of regular verbs
G-VERB-IRREG      | grammar     | Wrong irregular verb form (ir, ser, tener, hacer)
G-STEM-CHANGE     | grammar     | Wrong stem change (e>ie, o>ue, e>i) or irregular yo form
G-PRET-IMPERF     | grammar     | Confusing pretérito and imperfecto
G-PERFECT         | grammar     | Wrong pretérito perfecto (he comido) or irregular participle
G-FUTURE-COND     | grammar     | Wrong future/conditional form
G-SUBJ-PRESENT    | grammar     | Missing/wrong present subjunctive (quiero que, es importante que)
G-SUBJ-PAST       | grammar     | Wrong past subjunctive or si conditional
G-IMPERATIVE      | grammar     | Wrong affirmative/negative imperative
G-REFLEXIVE       | grammar     | Wrong reflexive verb or pronoun placement (levantarse)
G-INF-GERUND      | grammar     | Confusing infinitive/gerund or wrong estar + gerundio
G-PERSONAL-A      | grammar     | Missing personal a before a human direct object
G-PASSIVE         | grammar     | Wrong passive or impersonal/passive se
G-RELATIVE        | grammar     | Wrong relative clause (que, quien, cuyo)
G-NEGATION        | grammar     | Wrong negation (no, nunca/nadie, negative concord)
G-WORD-ORDER      | grammar     | Wrong word order (adjective placement, subject/verb inversion)
G-QUESTION        | grammar     | Wrong question structure, interrogative word or inversion
G-CONJ            | grammar     | Wrong conjunction/sentence joining, run-on or fragment
G-SUBJECT-MISSING | grammar     | Missing subject or main verb

## Prepositions and vocabulary
P-POR-PARA        | preposition | Confusing por and para
P-PREP            | preposition | Other wrong preposition (en/a, de/desde, a/hacia)
P-PREP-VERB       | preposition | Wrong fixed verb preposition (soñar con, pensar en, depender de)
V-COLLOC          | collocation | Wrong collocation (hacer una pregunta, tomar una decisión)
V-WRONGWORD       | vocab       | Wrong word/meaning
V-FALSEFRIEND     | vocab       | Literal Vietnamese translation or false friend (embarazada, actualmente, librería)
V-WORDFORM        | vocab       | Wrong part of speech/word form (éxito/exitoso)
V-REGISTER        | style       | Inappropriate register, e.g. informal job application
V-TU-USTED        | style       | Wrong tú/usted or variety-inappropriate vosotros/ustedes

## Spelling, punctuation, cohesion
S-ACCENT          | spelling    | Missing/wrong á é í ó ú, ñ, ü or contrastive accent (sí/si, él/el)
S-TYPO            | spelling    | Typographical error
S-SPELLING        | spelling    | Misspelled word (b/v, c/s/z, silent h)
PU-INVERTED       | punctuation | Missing opening question/exclamation mark ¿ ¡
PU-COMMA          | punctuation | Comma error
PU-CAPITAL        | punctuation | Wrong capitalization: weekdays/months/languages/nationalities are lowercase
PU-OTHER          | punctuation | Other punctuation error
C-LINKER          | cohesion    | Missing/wrong connector (sin embargo, por lo tanto, además)
