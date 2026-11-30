import pathlib, json, os, tempfile, uuid, hashlib, subprocess

def path(root,name):
    n=pathlib.Path(name)
    if n.is_absolute() or not n.parts or any(x in ('..','.') or x.startswith('.') or ':' in x for x in n.parts): raise ValueError('Unsafe path: '+name)
    p=root/n
    if not p.resolve().is_relative_to(root.resolve()) or any(x.is_symlink() for x in [p,*p.parents] if x!=root.parent): raise ValueError('Unsafe path')
    return p

def read(p): return p.read_bytes() if p.exists() else None

def write(p,b):
    if b is None: p.unlink(missing_ok=True); return
    p.parent.mkdir(parents=True,exist_ok=True)
    fd,t=tempfile.mkstemp(dir=p.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(b)
        os.replace(t,p)
    finally:
        if os.path.exists(t):os.unlink(t)

def parse(root,raw):
    obj=json.loads(raw); changes=[]; seen=set()
    if not isinstance(obj,list) or not 1<=len(obj)<=12:raise ValueError('Expected 1–12 files')
    for x in obj:
        n=x['path']; p=path(root,n); key=str(p.resolve()).casefold()
        if key in seen or not isinstance(x['content'],str):raise ValueError('Duplicate or invalid file')
        seen.add(key); old=read(p); new=x['content'].encode('utf-8')
        if len(new)>100000 or (old is not None and len(old)>100000):raise ValueError('File too large')
        if old is not None:old.decode('utf-8')
        if old!=new:changes.append((n,old,new))
    return changes

def journal(root):
    # Outside the project, keyed by its absolute path.
    return pathlib.Path.home()/'.mexi-studio'/hashlib.sha256(str(root.resolve()).encode()).hexdigest()

def commit(root,changes):
    import base64
    for n,o,b in changes:
        if read(path(root,n))!=o:raise ValueError('File changed: '+n)
    j=journal(root); j.mkdir(parents=True,exist_ok=True); f=j/(uuid.uuid4().hex+'.json')
    enc=lambda b:None if b is None else base64.b64encode(b).decode()
    write(f,json.dumps([[n,enc(o),enc(b)] for n,o,b in changes]).encode())
    applied=[]
    try:
        for n,o,b in changes:write(path(root,n),b);applied.append((n,o,b))
    except Exception:
        for n,o,b in reversed(applied):write(path(root,n),o)
        raise
    return f

def undo(root,f):
    import base64
    dec=lambda b:None if b is None else base64.b64decode(b)
    changes=[(n,dec(o),dec(b)) for n,o,b in json.loads(f.read_text())]
    for n,o,b in changes:
        if read(path(root,n))!=b:raise ValueError('File changed: '+n)
    for n,o,b in reversed(changes):write(path(root,n),o)
    f.rename(f.with_suffix('.undone'))
