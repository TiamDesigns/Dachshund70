import re
def parse(s):
    tok=re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+')
    st=[[]]
    for m in tok.finditer(s):
        t=m.group(0)
        if t=='(':st.append([])
        elif t==')':x=st.pop();st[-1].append(x)
        else:st[-1].append(re.sub(r'\\(.)', r'\1', t[1:-1]) if t.startswith('"') else t)
    return st[0][0]
def find(n,key):
    return [c for c in n if isinstance(c,list) and c and c[0]==key]
