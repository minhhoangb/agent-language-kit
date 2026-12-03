"""Tài liệu mẫu được cài một lần, người dùng có thể tự sửa."""
from pathlib import Path
from .utils import atomic_write

ERROR_CODES = '''G-ART-MISSING | grammar | Missing a/an/the
G-ART-WRONG | grammar | Incorrect article
G-PLURAL | grammar | Missing or extra plural s/es
G-UNCOUNT | grammar | Incorrect uncountable noun usage
G-SVA | grammar | Subject-verb disagreement (he go)
G-TENSE-PRESENT | grammar | Incorrect present simple/continuous
G-TENSE-PAST | grammar | Missing or incorrect past tense
G-TENSE-PERFECT | grammar | Incorrect present perfect
G-TENSE-FUTURE | grammar | Incorrect future expression
G-BE-EXTRA | grammar | Unnecessary be (I am agree)
G-BE-MISSING | grammar | Missing be
G-WORD-ORDER | grammar | Incorrect word order
G-QUESTION | grammar | Incorrect question structure
G-NEGATION | grammar | Incorrect negation
G-PRONOUN | grammar | Incorrect pronoun (he/him, his/her)
G-POSSESSIVE | grammar | Incorrect possession ('s, of)
G-COMPARATIVE | grammar | Incorrect comparative/superlative
G-CONDITIONAL | grammar | Incorrect conditional
G-PASSIVE | grammar | Incorrect passive voice
G-GERUND-INF | grammar | Incorrect gerund/infinitive
G-MODAL | grammar | Incorrect modal verb
G-RELATIVE | grammar | Incorrect relative clause
G-CONJ | grammar | Incorrect conjunction, run-on, or fragment
G-SUBJECT-MISSING | grammar | Missing subject
P-PREP | preposition | Incorrect preposition (depend of → on)
V-COLLOC | collocation | Incorrect collocation (do/make a decision)
V-WRONGWORD | vocab | Wrong word or meaning
V-FALSEFRIEND | vocab | Literal translation from Vietnamese
V-WORDFORM | vocab | Incorrect word form (success/successful)
V-REGISTER | style | Inappropriate register (informal job application)
S-TYPO | spelling | Typing error
S-SPELLING | spelling | Misspelling from uncertain spelling
PU-COMMA | punctuation | Comma error
PU-CAPITAL | punctuation | Capitalization error
PU-OTHER | punctuation | Other punctuation error
C-LINKER | cohesion | Missing or incorrect linker
'''


def install_resources(root):
    path = Path(root) / 'reference/error_codes.md'
    if not path.exists():
        atomic_write(path, ERROR_CODES)
    assets = Path(__file__).parent / 'assets'
    for source in assets.rglob('*.md'):
        target = Path(root) / source.relative_to(assets)
        if not target.exists():
            atomic_write(target, source.read_text(encoding='utf-8'))
