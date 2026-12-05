"""Copy a board's settings (layers, setup, design rules) into an empty board file, without any items.
(Removing items through KiCad's Python leaves stale SWIG wrappers, so start from an empty file instead.)
usage: python empty_board.py <in.kicad_pcb> <out.kicad_pcb>"""
import sys
t = open(sys.argv[1]).read()
KEEP = ('version', 'generator', 'generator_version', 'general', 'paper', 'title_block', 'layers', 'setup')
out = []; i = t.index('(', 1); depth = 0; start = None
while i < len(t):
    c = t[i]
    if c == '"':
        i += 1
        while t[i] != '"': i += 2 if t[i] == '\\' else 1
    elif c == '(':
        if depth == 0: start = i
        depth += 1
    elif c == ')':
        if depth == 0: break
        depth -= 1
        if depth == 0:
            blk = t[start:i + 1]
            if blk[1:].split(None, 1)[0].rstrip(')') in KEEP: out.append(blk)
    i += 1
open(sys.argv[2], 'w').write('(kicad_pcb\n\t' + '\n\t'.join(out) + '\n)\n')
