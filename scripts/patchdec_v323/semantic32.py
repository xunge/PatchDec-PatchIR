"""Small, dependency-free ctypes adapter to the matching libclang C API.
Uses compiler-resolved declarations, target ABI, and constant evaluator.
All offsets refer to the unmarked, captured preprocessed translation unit.
"""
import ctypes as C
import ctypes.util, os, re, json, hashlib
from pathlib import Path
from collections import defaultdict
class Str(C.Structure): _fields_=[('data',C.c_void_p),('flags',C.c_uint)]
class Cur(C.Structure): _fields_=[('kind',C.c_int),('xdata',C.c_int),('data',C.c_void_p*3)]
class Ty(C.Structure): _fields_=[('kind',C.c_int),('data',C.c_void_p*2)]
class Loc(C.Structure): _fields_=[('ptr',C.c_void_p*2),('data',C.c_uint)]
class Range(C.Structure): _fields_=[('ptr',C.c_void_p*2),('begin',C.c_uint),('end',C.c_uint)]
class Unsaved(C.Structure): _fields_=[('Filename',C.c_char_p),('Contents',C.c_char_p),('Length',C.c_ulong)]
P=C.c_void_p; U=C.c_uint; I=C.c_int; LL=C.c_longlong; S=C.c_char_p
VIS=C.CFUNCTYPE(U,Cur,Cur,P)
class API:
    def __init__(self,path=None,major=None):
        candidates=[path] if path else [f'/usr/lib/llvm-{major}/lib/libclang.so.1',f'/usr/lib/llvm-{major}/lib/libclang.so',f'libclang-{major}.so.1',ctypes.util.find_library('clang'),'/usr/local/swift/usr/lib/libclang.so']
        for p in candidates:
            if not p: continue
            try: self.lib=C.CDLL(str(p)); break
            except OSError: continue
        else: raise RuntimeError('libclang not found; install libclang-'+str(major)+'-dev or specify --libclang')
        def f(n,r,*a):
            z=getattr(self.lib,'clang_'+n); z.restype=r; z.argtypes=list(a); setattr(self,n,z)
        f('getCString',S,Str); f('disposeString',None,Str); f('getClangVersion',Str)
        self.version=self.string(self.getClangVersion()); m=re.search(r'clang version (\d+)',self.version,re.I)
        if major and (not m or int(m[1])!=int(major)): raise RuntimeError(f'libclang version mismatch: {self.version}; expected {major}')
        f('createIndex',P,I,I);f('disposeIndex',None,P); f('parseTranslationUnit2',I,P,S,C.POINTER(S),I,C.POINTER(Unsaved),U,U,C.POINTER(P));f('disposeTranslationUnit',None,P)
        f('getTranslationUnitCursor',Cur,P);f('getFile',P,P,S);f('getLocationForOffset',Loc,P,P,U);f('getCursor',Cur,P,Loc);f('getCursorLocation',Loc,Cur);f('getFileLocation',None,Loc,C.POINTER(P),C.POINTER(U),C.POINTER(U),C.POINTER(U));f('getCursorExtent',Range,Cur);f('getRangeStart',Loc,Range);f('getRangeEnd',Loc,Range)
        for n in ['getCursorReferenced','getCanonicalCursor','getCursorDefinition','getCursorSemanticParent','getCursorLexicalParent']: f(n,Cur,Cur)
        f('Cursor_isNull',I,Cur);f('isCursorDefinition',U,Cur);f('getCursorKindSpelling',Str,I);f('getCursorSpelling',Str,Cur);f('getCursorUSR',Str,Cur);f('getCursorType',Ty,Cur);f('getCanonicalType',Ty,Ty);f('getTypeSpelling',Str,Ty);f('getTypeDeclaration',Cur,Ty);f('getTypedefDeclUnderlyingType',Ty,Cur);f('getEnumDeclIntegerType',Ty,Cur);f('getEnumConstantDeclValue',LL,Cur);f('getEnumConstantDeclUnsignedValue',C.c_ulonglong,Cur)
        f('Type_getSizeOf',LL,Ty);f('Type_getAlignOf',LL,Ty);f('Cursor_getOffsetOfField',LL,Cur);f('getFieldDeclBitWidth',I,Cur);f('Cursor_isBitField',U,Cur);f('isConstQualifiedType',U,Ty);f('isVolatileQualifiedType',U,Ty);f('isRestrictQualifiedType',U,Ty);f('getPointeeType',Ty,Ty);f('getCursorLinkage',I,Cur);f('Cursor_getStorageClass',I,Cur)
        f('getResultType',Ty,Ty);f('getNumArgTypes',I,Ty);f('getArgType',Ty,Ty,U);f('isFunctionTypeVariadic',U,Ty);f('getArrayElementType',Ty,Ty);f('getArraySize',LL,Ty);f('visitChildren',U,Cur,VIS,P);f('getNumDiagnostics',U,P);f('getDiagnostic',P,P,U);f('getDiagnosticSeverity',I,P);f('getDiagnosticSpelling',Str,P);f('disposeDiagnostic',None,P)
        f('Cursor_Evaluate',P,Cur);f('EvalResult_getKind',I,P);f('EvalResult_getAsLongLong',LL,P);f('EvalResult_getAsUnsigned',C.c_ulonglong,P);f('EvalResult_isUnsignedInt',U,P);f('EvalResult_dispose',None,P)
    def string(self,s):
        try: return (self.getCString(s) or b'').decode('utf-8','replace')
        finally: self.disposeString(s)
    def spelling(self,c): return self.string(self.getCursorSpelling(c))
    def kind(self,c): return self.string(self.getCursorKindSpelling(c.kind))
    def type(self,t): return self.string(self.getTypeSpelling(t))
    def usr(self,c): return self.string(self.getCursorUSR(c))
    def offset(self,l):
        p=P();o=U(); self.getFileLocation(l,C.byref(p),None,None,C.byref(o));return o.value if p else -1
    def range(self,c):
        r=self.getCursorExtent(c);return self.offset(self.getRangeStart(r)),self.offset(self.getRangeEnd(r))
    def children(self,c):
        out=[]
        @VIS
        def visit(x,parent,data):out.append(x);return 1
        self.visitChildren(c,visit,None);return out
    def eval_int(self,c):
        q=self.Cursor_Evaluate(c)
        if not q:return None
        try:
            if self.EvalResult_getKind(q)!=1:return None
            return self.EvalResult_getAsUnsigned(q) if self.EvalResult_isUnsignedInt(q) else self.EvalResult_getAsLongLong(q)
        finally:self.EvalResult_dispose(q)
_APIS={}
def api(path,major):
    k=(path,major)
    if k not in _APIS:_APIS[k]=API(path,major)
    return _APIS[k]
class Unit:
    def __init__(self,pp,marked,flags,std,target,cfg):
        self.pp=pp;self.api=a=api(cfg.get('libclang'),cfg['major']);self.index=a.createIndex(0,0); self.tu=P(); self.file=None
        self.origin=[]; file=''; line=0; system=False
        # V3.1 replaced marker lines by blank lines, without deleting their newline.
        for s in marked.splitlines():
            m=re.match(rb'^\s*#\s+(\d+)\s+"((?:[^"\\]|\\.)*)"(.*)$',s)
            if m:
                line=int(m[1]);file=m[2].decode('utf-8','replace');system=b'3' in m[3].split();self.origin.append(('',0,False))
            else:self.origin.append((file,line,system));line+=1
        import bisect
        self.lines=[0]+[m.end() for m in re.finditer(b'\n',pp)];self.bisect=bisect
        filename=b'/__patchdec_v32__/unit.i'; arg=[b'-x',b'cpp-output',('-std='+std).encode(),('--target='+target).encode(),*[f.encode() for f in flags if not f.startswith('-g')],b'-Wno-everything',*([b'-Wno-error=implicit-function-declaration',b'-Wno-error=implicit-int'] if cfg.get('historical_implicit') else [])]
        uns=Unsaved(filename,pp,len(pp));arr=(S*len(arg))(*arg)
        try:
            rc=a.parseTranslationUnit2(self.index,filename,arr,len(arg),C.byref(uns),1,0,C.byref(self.tu))
            if rc or not self.tu:raise ValueError('libclang parse failed: '+str(rc))
            self.file=a.getFile(self.tu,filename)
            if not self.file:raise ValueError('libclang virtual unit missing')
            errors=[]
            for i in range(a.getNumDiagnostics(self.tu)):
                d=a.getDiagnostic(self.tu,i)
                try:
                    if a.getDiagnosticSeverity(d)>=3:errors.append(a.string(a.getDiagnosticSpelling(d)))
                finally:a.disposeDiagnostic(d)
            if errors:raise ValueError('libclang semantic errors: '+str(errors[:5]))
            self.records={};self._expr={};self._decl={}
        except BaseException:self.close();raise
    def close(self):
        if self.tu:self.api.disposeTranslationUnit(self.tu);self.tu=P()
        if self.index:self.api.disposeIndex(self.index);self.index=None
    def __del__(self):
        try:self.close()
        except Exception:pass
    def at(self,off): return self.api.getCursor(self.tu,self.api.getLocationForOffset(self.tu,self.file,off))
    def source(self,c):
        o=self.api.offset(self.api.getCursorLocation(c));i=self.bisect.bisect_right(self.lines,o)-1
        return self.origin[i] if 0<=i<len(self.origin) else ('',0,False)
    def ref(self,c):
        a=self.api;r=a.getCursorReferenced(c);return c if a.Cursor_isNull(r) else r
    def definition(self,c):
        a=self.api;d=a.getCursorDefinition(c);return c if a.Cursor_isNull(d) else d
    def typeinfo(self,t):
        a=self.api;q=a.getCanonicalType(t);return {'spelling':a.type(t),'canonical':a.type(q),'kind':q.kind,'size':a.Type_getSizeOf(q),'align':a.Type_getAlignOf(q),'const':bool(a.isConstQualifiedType(q)),'volatile':bool(a.isVolatileQualifiedType(q))}
    def record_key(self,c):
        a=self.api;c=self.definition(c);k=a.kind(c);n=a.spelling(c);u=a.usr(c)
        # Named record identities; anonymous records are keyed by their actual source-local USR,
        # never collapsed simply because their member names happen to agree.
        return (k,u or (n+':'+str(a.range(c)[0])))
    def layout(self,c):
        a=self.api;c=self.definition(c);k=self.record_key(c)
        if k in self.records:return self.records[k]
        fields=[]
        for f in a.children(c):
            if a.kind(f)!='FieldDecl':continue
            fields.append({'name':a.spelling(f),'ordinal':len(fields),'bit_offset':a.Cursor_getOffsetOfField(f),'bit_width':a.getFieldDeclBitWidth(f) if a.Cursor_isBitField(f) else None,'type':self.typeinfo(a.getCursorType(f)),'usr':a.usr(f)})
        out={'identity':list(k),'name':a.spelling(c),'category':a.kind(c),'declaration_offset':a.range(c)[0],'type':self.typeinfo(a.getCursorType(c)),'fields':fields};self.records[k]=out;return out
    def field(self,c):
        a=self.api;parent=a.getCursorSemanticParent(c);lay=self.layout(parent);u=a.usr(c);name=a.spelling(c);off=a.Cursor_getOffsetOfField(c)
        matches=[f for f in lay['fields'] if (u and f['usr']==u) or (f['name']==name and f['bit_offset']==off)]
        if len(matches)!=1:raise ValueError('ambiguous field '+name)
        return tuple(lay['identity']),matches[0]
    def enumerate_expr(self,c):
        a=self.api;stack=[c]
        while stack:
            x=stack.pop();r=a.range(x);self._expr.setdefault(r,[]).append(x);stack.extend(reversed(a.children(x)))
    def resolve_field(self,off,name,extent):
        a=self.api;matches={}
        candidates=list(self._expr.get(extent,[]))
        # Clang JSON and libclang can use different inclusive/exclusive end
        # conventions; accept only a member reference whose location matches.
        for (lo,hi),nodes in self._expr.items():
            if extent[0]<=lo<=off<hi<=extent[1]+len(name.encode()):
                candidates.extend(c for c in nodes if a.offset(a.getCursorLocation(c))==off)
        for cur in candidates:
            ref=self.ref(cur)
            if a.kind(ref)=='FieldDecl' and a.spelling(ref)==name:
                matches[(a.usr(ref),a.offset(a.getCursorLocation(ref)))]=ref
        return next(iter(matches.values())) if len(matches)==1 else None
    def eval(self,lo,hi):
        for c in self._expr.get((lo,hi),[]):
            val=self.api.eval_int(c)
            if val is not None:return val
        return None
