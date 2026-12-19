import re
from pron import aplicar
from markup import M
def say_of(t):return aplicar(re.sub(r'(\S+?)\{([^}]*)\}([.,:;?!]*)',lambda m:m.group(2)+m.group(3),t).replace('_',' '))
EMO=r'\[(surpreso|curioso|calmo|tenso|animado|serio|sério|orgulhoso|misterioso|feliz|triste)\]\s*'
def disp_of(t):t=re.sub(EMO,'',t,flags=re.I);return re.sub(r'(\S+?)\{([^}]*)\}([.,:;?!]*)',lambda m:m.group(1)+m.group(3),t).replace('_',' ')
CHUNKS=[(s,disp_of(t),say_of(t)) for s,t in M]
