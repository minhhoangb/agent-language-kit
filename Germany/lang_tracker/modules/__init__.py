"""Điều phối module, không chia sẻ công thức chấm điểm."""


def handlers():
    from .grammar import Grammar
    from .writing import Writing
    from .vocabulary import Vocabulary
    from .reading import Reading
    from .listening import Listening
    from .speaking import Speaking
    return {'ERR':Grammar, 'PASS':Grammar, 'EXERCISE':Grammar,'WRITE':Writing,'ISSUE':Writing,
            'VOCAB':Vocabulary,'VTEST':Vocabulary,'READ':Reading,'LISTEN':Listening,'SPEAK':Speaking}


def refresh(con, cfg, today):
    from .grammar import Grammar
    from .writing import Writing
    from .vocabulary import Vocabulary
    Grammar(con,cfg,today).refresh()
    Writing(con,cfg,today).refresh()
    Vocabulary(con,cfg,today).refresh()


def classes():
    h=handlers()
    return {skill: h[tag] for skill,tag in [('grammar','ERR'),('writing','WRITE'),('vocabulary','VOCAB'),
                                         ('reading','READ'),('listening','LISTEN'),('speaking','SPEAK')]}
