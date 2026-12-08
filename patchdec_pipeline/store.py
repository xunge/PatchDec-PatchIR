"""Resumable SQLite index and global exact-duplicate / conflict gates."""
import json
import sqlite3
from pathlib import Path
from .common import digest, dump, pair_id, validate_row, file_sha, input_files
from .progress import emit

SCHEMA='pipeline-v3-endpoint-components'

def raw_source_endpoint_hash(source):
    """Hash exact raw source bytes; never append function names or metadata."""
    import hashlib
    return hashlib.sha256(source.encode('utf-8')).hexdigest()


def build_endpoint_components(db):
    """Union patch IDs and raw endpoints transitively, preserving explicit splits."""
    parent={}; links={}
    def find(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    for sid,patch,a,b in db.execute('SELECT sid,commit_group,source_a,source_b FROM rows ORDER BY sid'):
        parent[sid]=sid
        for key in [('patch',patch),('endpoint',a),('endpoint',b)]:
            if key in links:
                x,y=find(sid),find(links[key]);parent[max(x,y)]=min(x,y)
            else:links[key]=sid
    groups={}
    for sid in parent:groups.setdefault(find(sid),[]).append(sid)
    db.execute('CREATE TABLE endpoint_components(sid TEXT PRIMARY KEY,component TEXT NOT NULL)')
    db.execute('CREATE INDEX endpoint_component_lookup ON endpoint_components(component)')
    for members in groups.values():
        component=digest(sorted(members))
        db.executemany('INSERT INTO endpoint_components VALUES(?,?)',[(sid,component) for sid in members])
    db.execute("""INSERT OR IGNORE INTO blocks SELECT sid,'raw_source_component_cross_split' FROM endpoint_components
        WHERE component IN (SELECT component FROM endpoint_components JOIN rows USING(sid)
        GROUP BY component HAVING COUNT(DISTINCT split)>1)""")


def discard_empty_index(path):
    """Restart an uncommitted index only; caller must own this cache exclusively."""
    path=Path(path).resolve()
    if not path.exists():return False
    db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
    try:
        tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if tables:
            if not {'meta','rows'}<=tables:raise ValueError('unrecognized incomplete index; refusing to discard it')
            if db.execute("SELECT value FROM meta WHERE key='indexed'").fetchone():return False
            if db.execute('SELECT COUNT(*) FROM rows').fetchone()[0]:
                raise ValueError('incomplete index contains committed rows; refusing to discard it')
    finally:db.close()
    # An interrupted indexing transaction has no committed samples to preserve.
    for candidate in (path,Path(str(path)+'-wal'),Path(str(path)+'-shm')):
        candidate.unlink(missing_ok=True)
    return True


def connect(path):
    db=sqlite3.connect(path,timeout=60)
    db.execute('PRAGMA journal_mode=WAL');db.execute('PRAGMA synchronous=NORMAL')
    db.execute('PRAGMA foreign_keys=ON')
    return db


def create(path,roots,config,resume=False,limit_per_project_opt=0):
    files=input_files(roots)
    spec={'schema':SCHEMA,'files':[(f,s,n,file_sha(f)) for f,s,n in files],
          'config':config,'limit_per_project_opt':limit_per_project_opt}
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists() and not resume:raise FileExistsError('cache exists; use --resume or new cache')
    if resume and not p.exists():raise FileNotFoundError('resume cache does not exist')
    db=connect(p)
    if resume:
        old=db.execute("SELECT value FROM meta WHERE key='spec'").fetchone()
        if not old or json.loads(old[0])!=json.loads(dump(spec)):raise ValueError('cache configuration, inputs or code changed; use a new cache')
        if db.execute("SELECT value FROM meta WHERE key='indexed'").fetchone():return db
        db.close();raise ValueError('index incomplete; remove incomplete cache and rebuild index')
    db.executescript('''CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);
    CREATE TABLE rows(sid TEXT PRIMARY KEY,split TEXT NOT NULL,project TEXT NOT NULL,opt TEXT NOT NULL,
      pair TEXT NOT NULL,commit_group TEXT NOT NULL,source_a TEXT NOT NULL,source_b TEXT NOT NULL,
      asm_hash TEXT NOT NULL,label_hash TEXT NOT NULL,payload TEXT NOT NULL,selected INTEGER DEFAULT 1,
      status TEXT DEFAULT 'pending',result TEXT,error TEXT);
    CREATE TABLE blocks(sid TEXT NOT NULL,reason TEXT NOT NULL,PRIMARY KEY(sid,reason));
    CREATE TABLE endpoints(sid TEXT NOT NULL,endpoint TEXT NOT NULL,split TEXT NOT NULL);
    CREATE INDEX rows_asm ON rows(asm_hash);CREATE INDEX rows_pair ON rows(pair);CREATE INDEX rows_group ON rows(commit_group);
    CREATE INDEX rows_status ON rows(status,selected);CREATE INDEX endpoint_index ON endpoints(endpoint);
    ''')
    db.execute('INSERT INTO meta VALUES(?,?)',('spec',dump(spec)))
    duplicates=0;invalid=0;indexed=0;expected_rows=sum(f[2] for f in files)
    emit('global-index',0,expected_rows)
    with db:
        for filename,split,expected in files:
            seen=0
            with open(filename,encoding='utf-8') as f:
                for n,line in enumerate(f,1):
                    if not line.strip():continue
                    seen+=1;r=json.loads(line);indexed+=1
                    emit('global-index',indexed,expected_rows)
                    sid=r.get('sample_id')
                    if not isinstance(sid,str) or not sid:raise ValueError(f'{filename}:{n}: invalid sample_id')
                    payload=dump(r);prev=db.execute('SELECT payload,split FROM rows WHERE sid=?',(sid,)).fetchone()
                    if prev:
                        if prev!=(payload,split):raise ValueError('conflicting duplicate sample_id: '+sid)
                        duplicates+=1;continue
                    # Validate core schema even if the upstream record is invalid;
                    # malformed required identity fields are hard errors.
                    try:validate_row(r,split);error=None
                    except (KeyError,ValueError,TypeError) as e:error=str(e);invalid+=1
                    project=r['project'];opt=r['optimization']
                    pa,pb=(raw_source_endpoint_hash(r['source_'+s]) for s in ('before','after'))
                    inp=digest([r['assembly_normalized_before'],r['assembly_normalized_after']]);lab=digest(r['source_canonical_diff'])
                    db.execute('INSERT INTO rows(sid,split,project,opt,pair,commit_group,source_a,source_b,asm_hash,label_hash,payload) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                               (sid,split,project,opt,pair_id(r),digest([project,r['patch_id']]),pa,pb,inp,lab,payload))
                    db.executemany('INSERT INTO endpoints VALUES(?,?,?)',[(sid,pa,split),(sid,pb,split)])
                    if error:db.execute('INSERT INTO blocks VALUES(?,?)',(sid,'invalid_upstream: '+error))
            if seen!=expected:raise ValueError(f'{filename}: manifest count {expected}, found {seen}')
        emit('global-conflicts',0,1)
        # Block all affected rows, not just the second one encountered.
        for column,reason,condition in [('pair','pair_cross_split','COUNT(DISTINCT split)>1'),
                                        ('commit_group','patch_group_cross_split','COUNT(DISTINCT split)>1'),
                                        ('asm_hash','same_asm_cross_split','COUNT(DISTINCT split)>1'),
                                        ('asm_hash','same_asm_conflicting_c_labels','COUNT(DISTINCT label_hash)>1')]:
            db.execute(f'''INSERT OR IGNORE INTO blocks SELECT sid,? FROM rows WHERE {column} IN
                         (SELECT {column} FROM rows GROUP BY {column} HAVING {condition})''',(reason,))
        db.execute('''INSERT OR IGNORE INTO blocks SELECT sid,'raw_source_endpoint_cross_split' FROM endpoints
                      WHERE endpoint IN (SELECT endpoint FROM endpoints GROUP BY endpoint HAVING COUNT(DISTINCT split)>1)''')
        build_endpoint_components(db)
        db.execute("UPDATE rows SET selected=0,status='blocked' WHERE sid IN (SELECT sid FROM blocks)")
        if limit_per_project_opt:
            # Pilot only; deterministic by sample_id within project/optimization.
            # Different opt variants may be selected, but split is never altered.
            db.execute('''UPDATE rows SET selected=0,status='pilot_skipped' WHERE sid IN
             (SELECT sid FROM (SELECT sid,ROW_NUMBER() OVER(PARTITION BY project,opt ORDER BY sid) AS rn
              FROM rows WHERE status='pending') WHERE rn>?)''',(limit_per_project_opt,))
        db.executemany('INSERT INTO meta VALUES(?,?)',[('indexed','true'),('duplicates',str(duplicates)),('invalid',str(invalid))])
        for f,s,n,h in spec['files']:
            if file_sha(f)!=h:raise ValueError('input changed during indexing: '+f)
        emit('global-conflicts',1,1)
    return db


def report(db):
    statuses=dict(db.execute('SELECT status,COUNT(*) FROM rows GROUP BY status'))
    groups=[dict(zip(('project','optimization','split','status','rows','pairs'),r)) for r in db.execute(
        'SELECT project,opt,split,status,COUNT(*),COUNT(DISTINCT pair) FROM rows GROUP BY project,opt,split,status')]
    components=[]
    for component, in db.execute('SELECT DISTINCT component FROM endpoint_components ORDER BY component'):
        members=list(db.execute('SELECT sid,split FROM endpoint_components JOIN rows USING(sid) WHERE component=? ORDER BY sid',(component,)))
        splits=sorted({r[1] for r in members})
        components.append({'component':component,'members':[r[0] for r in members],'splits':splits,'quarantined':len(splits)>1})
    return {'schema':SCHEMA,'endpoint_components':{'components':len(components),
            'mixed_split_components':sum(g['quarantined'] for g in components),'groups':components},'statuses':statuses,'global_blocks':dict(db.execute('SELECT reason,COUNT(*) FROM blocks GROUP BY reason')),
            'unique_input_pairs':db.execute('SELECT COUNT(DISTINCT pair) FROM rows').fetchone()[0],
            'duplicate_rows':int(db.execute("SELECT value FROM meta WHERE key='duplicates'").fetchone()[0]),
            'distribution':groups}
