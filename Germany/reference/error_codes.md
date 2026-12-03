# German error codes
Format: CODE | area | description. Use only listed codes; users may add codes manually.
Count grammar/punctuation/cohesion/style by code; other areas by wrong phrase.

## Gender, articles, plurals
G-ART-GENDER      | grammar     | Wrong noun gender (der/die/das)
G-ART-MISSING     | grammar     | Missing article
G-ART-WRONG       | grammar     | Wrong definite/indefinite article
G-PLURAL          | grammar     | Wrong noun plural
G-WEAK-NOUN       | grammar     | Wrong weak noun declension (der Junge/den Jungen)

## Case and inflection
G-CASE-ACC        | grammar     | Wrong Akkusativ (der/den, ein/einen)
G-CASE-DAT        | grammar     | Wrong Dativ (dem/der/den + n, ihm/ihr)
G-CASE-GEN        | grammar     | Wrong Genitiv
G-CASE-PREP       | grammar     | Wrong case after preposition (mit + Dat, für + Akk)
G-CASE-TWOWAY     | grammar     | Two-way preposition: Wo? (Dat) versus Wohin? (Akk)
G-CASE-VERB       | grammar     | Wrong verb-governed case (helfen + Dat, fragen + Akk)
G-ADJ-ENDING      | grammar     | Wrong adjective ending
G-PRONOUN         | grammar     | Wrong pronoun (er/ihn/ihm, sie/ihr, sich)
G-POSSESSIVE      | grammar     | Wrong possessive form (mein/meine/meinen)
G-COMPARATIVE     | grammar     | Wrong comparative/superlative

## Word order
G-WORD-ORDER-V2   | grammar     | Finite verb not second in main clause
G-WORD-ORDER-SUB  | grammar     | Finite verb not final in subordinate clause
G-WORD-ORDER-INV  | grammar     | Missing inversion after fronting
G-WORD-ORDER-TMP  | grammar     | Wrong time-manner-place or object order
G-WORD-ORDER-NEG  | grammar     | Wrong position of nicht
G-QUESTION        | grammar     | Wrong question structure
G-NEGATION        | grammar     | Confusion between nicht and kein

## Verbs
G-VERB-CONJ       | grammar     | Wrong person/number conjugation
G-VERB-IRREG      | grammar     | Wrong strong/irregular form (fahren/fährt)
G-VERB-SEPARABLE  | grammar     | Wrong separable verb, infinitive or participle
G-REFLEXIVE       | grammar     | Wrong reflexive construction
G-TENSE           | grammar     | Wrong tense (Präsens/Perfekt/Präteritum/Futur)
G-PERFEKT-AUX     | grammar     | Wrong haben/sein auxiliary in Perfekt
G-PERFEKT-PART    | grammar     | Wrong Partizip II
G-MODAL           | grammar     | Wrong modal or associated infinitive placement
G-INF-ZU          | grammar     | Missing or unnecessary infinitive zu
G-KONJUNKTIV      | grammar     | Wrong Konjunktiv II/I
G-PASSIVE         | grammar     | Wrong passive (werden + Partizip II)
G-IMPERATIVE      | grammar     | Wrong imperative
G-RELATIVE        | grammar     | Wrong relative pronoun/case/clause word order
G-CONJ            | grammar     | Wrong conjunction, run-on or fragment
G-SUBJECT-MISSING | grammar     | Missing subject

## Prepositions and vocabulary
P-PREP-FIXED      | preposition | Wrong fixed verb/adjective preposition
P-PREP-WRONG      | preposition | Wrong place/time preposition
V-COLLOC          | collocation | Wrong collocation (eine Entscheidung treffen)
V-WRONGWORD       | vocab       | Wrong word or meaning
V-FALSEFRIEND     | vocab       | Literal translation or false friend (bekommen/become)
V-WORDFORM        | vocab       | Wrong word class/form (Erfolg/erfolgreich)
V-COMPOUND        | vocab       | Wrong compound order/linking/gender
V-REGISTER        | style       | Inappropriate formality/register
V-DU-SIE          | style       | Wrong du/Sie/ihr choice

## Spelling, punctuation, cohesion
S-TYPO            | spelling    | Typing slip
S-SPELLING        | spelling    | Incorrect remembered spelling
S-UMLAUT          | spelling    | Missing/wrong ä ö ü ß
PU-NOUNCAP        | punctuation | Noun not capitalized
PU-CAPITAL        | punctuation | Other capitalization (sentence start, polite Sie/Ihr)
PU-COMMA          | punctuation | Wrong comma (subordinate/relative/dass clause)
PU-OTHER          | punctuation | Other punctuation
C-LINKER          | cohesion    | Missing/wrong linking device
