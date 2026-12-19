
import re
TOK=re.compile(r'(\S+?)\{([^}]*)\}([.,:;?!]*)|(\S+)')
def parse(s):
    s=re.sub(r'\[(surpreso|curioso|calmo|tenso|animado|serio|sério|orgulhoso|misterioso|feliz|triste)\]\s*','',s,flags=re.I)
    out=[]
    for m in TOK.finditer(s):
        if m.group(1) is not None: out.append((m.group(1).replace('_',' ')+m.group(3),m.group(2).split()))
        else: out.append((m.group(4).replace('_',' '),re.sub(r'[.,:;?!]+$','',m.group(4)).replace('_',' ').split()))
    return out
