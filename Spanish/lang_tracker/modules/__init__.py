"""Sáu kỹ năng, sáu cách theo dõi độc lập."""
from .grammar import Grammar
from .writing import Writing
from .vocabulary import Vocabulary
from .reading import Reading
from .listening import Listening
from .speaking import Speaking

MODULES={module.skill:module for module in (Grammar,Writing,Vocabulary,Reading,Listening,Speaking)}
