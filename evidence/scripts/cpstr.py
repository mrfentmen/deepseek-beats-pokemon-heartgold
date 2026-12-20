import struct, sys, re
def cp_strings(path):
    d = open(path,'rb').read()
    count = struct.unpack('>H', d[8:10])[0]
    i = 10; out=[]; idx=1
    while idx < count:
        tag = d[i]; i+=1
        if tag == 1:
            l = struct.unpack('>H', d[i:i+2])[0]; i+=2
            out.append(d[i:i+l].decode('utf-8','replace')); i+=l
        elif tag in (3,4): i+=4
        elif tag in (5,6): i+=8; idx+=1
        elif tag in (7,8,16,19,20): i+=2
        elif tag in (9,10,11,12,17,18): i+=4
        elif tag == 15: i+=3
        else: raise Exception("tag %d at %d"%(tag,i))
        idx+=1
    return out
pat = re.compile(sys.argv[2], re.I) if len(sys.argv)>2 else None
for s in cp_strings(sys.argv[1]):
    if pat is None or pat.search(s):
        print(s)
