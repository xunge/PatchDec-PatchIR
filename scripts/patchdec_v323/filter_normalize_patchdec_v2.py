#!/usr/bin/env python3
"""PatchDec paired C normalization, V2 (Clang semantic AST).

No original records are changed; no compiled code is executed.  The stats cache
separates source normalization from optional .ll/.o availability.  Project
context is optional, supplied as a trusted JSONL manifest (see --context-jsonl).
Only declarations actually resolved by Clang are used for external prototypes.
"""
from __future__ import annotations
import argparse
import collections
import concurrent.futures
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

VERSION = 'clang-c-paired-v2.0'
SPLITS = ('train', 'validation', 'test')
SIX = ('source_before', 'source_after', 'llvm_ir_before', 'llvm_ir_after', 'assembly_before', 'assembly_after')
UNITS = ('module_ir_before', 'module_ir_after', 'object_before', 'object_after')
STAGES = ('semantic_parse', 'type_filter', 'dependency_filter', 'binding_normalization', 'nonempty_patch', 'normalized_validation')
# These are real headers, not artificial typedefs or guessed signatures.
LIB = {n:h for h,names in {
    'string.h': 'memcpy memmove memset memcmp memchr strlen strnlen strcmp strncmp strcpy strncpy strcat strncat strchr strrchr strstr strspn strcspn strpbrk strtok strtok_r strdup strndup strerror',
    'stdlib.h': 'malloc calloc realloc free aligned_alloc abort exit _Exit abs labs llabs atoi atol atoll strtol strtoul strtoll strtoull strtod strtof strtold qsort bsearch rand srand getenv',
    'stdio.h': 'printf fprintf sprintf snprintf puts putchar getchar sscanf scanf fscanf fputs fputc fgets fgetc fread fwrite fopen fclose fflush perror',
    'ctype.h': 'isalnum isalpha isblank iscntrl isdigit isgraph islower isprint ispunct isspace isupper isxdigit tolower toupper',
    'math.h': 'sqrt sqrtf sqrtl fabs fabsf fabsl floor floorf floorl ceil ceilf ceill pow powf powl sin sinf cos cosf tan tanf exp expf log logf log10 log10f fmod fmodf trunc truncf round roundf copysign copysignf hypot hypotf frexp frexpf ldexp ldexpf acos asin atan atan2',
    'wchar.h': 'wcslen wcscmp wcsncmp wcscpy wmemcpy wmemmove wmemcmp',
    'inttypes.h': 'strtoimax strtoumax imaxabs',
}.items() for n in names.split()}
HEADER_TOKENS = {h:set(s.split()) for h,s in {
    'stddef.h': 'size_t ptrdiff_t wchar_t NULL offsetof max_align_t',
    'stdint.h': 'int8_t int16_t int32_t int64_t uint8_t uint16_t uint32_t uint64_t intptr_t uintptr_t intmax_t uintmax_t INT8_MIN INT8_MAX INT16_MIN INT16_MAX INT32_MIN INT32_MAX INT64_MIN INT64_MAX UINT8_MAX UINT16_MAX UINT32_MAX UINT64_MAX INTPTR_MIN INTPTR_MAX UINTPTR_MAX SIZE_MAX PTRDIFF_MAX PTRDIFF_MIN INTMAX_MAX INTMAX_MIN UINTMAX_MAX',
    'stdbool.h': 'bool true false __bool_true_false_are_defined',
    'limits.h': 'CHAR_BIT CHAR_MIN CHAR_MAX SCHAR_MIN SCHAR_MAX UCHAR_MAX SHRT_MIN SHRT_MAX USHRT_MAX INT_MIN INT_MAX UINT_MAX LONG_MIN LONG_MAX ULONG_MAX LLONG_MIN LLONG_MAX ULLONG_MAX MB_LEN_MAX',
    'float.h': 'FLT_MAX FLT_MIN FLT_EPSILON DBL_MAX DBL_MIN DBL_EPSILON LDBL_MAX LDBL_MIN LDBL_EPSILON FLT_RADIX FLT_DIG DBL_DIG',
    'math.h': 'NAN INFINITY HUGE_VAL HUGE_VALF HUGE_VALL M_PI M_E isfinite isnan isinf signbit fpclassify',
    'stdio.h': 'EOF BUFSIZ SEEK_SET SEEK_CUR SEEK_END FILE stdin stdout stderr',
    'stdlib.h': 'EXIT_SUCCESS EXIT_FAILURE RAND_MAX',
    'sys/types.h': 'ssize_t off_t pid_t uid_t gid_t',
    'time.h': 'time_t clock_t CLOCKS_PER_SEC',
    'inttypes.h': 'PRId8 PRId16 PRId32 PRId64 PRIu8 PRIu16 PRIu32 PRIu64 PRIx32 PRIx64',
}.items()}
BUILTIN_CALLS=set('''__builtin_expect __builtin_expect_with_probability __builtin_unreachable __builtin_trap __builtin_popcount __builtin_popcountl __builtin_popcountll __builtin_clz __builtin_clzl __builtin_clzll __builtin_ctz __builtin_ctzl __builtin_ctzll __builtin_bswap16 __builtin_bswap32 __builtin_bswap64 __builtin_memcpy __builtin_memmove __builtin_memset __builtin_constant_p __builtin_isnan __builtin_isinf __builtin_isfinite __builtin_signbit __builtin_fabs __builtin_fabsf __builtin_nan __builtin_nanf __builtin_inf __builtin_inff __builtin_add_overflow __builtin_sub_overflow __builtin_mul_overflow'''.split())
PRIMITIVE=set('void char short int long float double signed unsigned _Bool _Complex __int128 __uint128_t __float128 _Float16'.split())
QUALIFIERS=set('const volatile restrict __restrict __restrict__ _Atomic'.split())
KEYWORDS=PRIMITIVE|QUALIFIERS|set('''auto register static extern inline __inline __inline__ _Noreturn _Thread_local __thread return if else for while do switch case default break continue goto sizeof _Alignof __alignof __alignof__ __extension__ __const __const__ __volatile __volatile__ __signed __signed__ _Static_assert _Generic typeof __typeof __typeof__'''.split())
# Strings, chars, numeric preprocessing tokens and identifiers are indivisible.
TOK=re.compile(rb'''(?:u8|[LuU])?"(?:\\.|[^"\\])*"|(?:[LuU])?'(?:\\.|[^'\\])*'|/\*[\s\S]*?\*/|//[^\r\n]*|(?:[0-9]|\.[0-9])(?:[eEpP][+-]|[A-Za-z0-9_.])*|[A-Za-z_][A-Za-z0-9_]*|\s+|(?:>>=|<<=|\.\.\.|->|\+\+|--|<<|>>|<=|>=|==|!=|&&|\|\||\*=|/=|%=|\+=|-=|&=|\^=|\|=|##)|.''',re.S)
IDENT=re.compile(rb'[A-Za-z_][A-Za-z0-9_]*\Z')
MARK_CONTEXT=b'__patchdec_v2_context_boundary_87ac'
MARK_SOURCE=b'__patchdec_v2_source_boundary_87ac'
UNSTABLE=set('__FILE__ __LINE__ __COUNTER__ __DATE__ __TIME__ __TIMESTAMP__ __func__ __FUNCTION__ __PRETTY_FUNCTION__ __BASE_FILE__ __INCLUDE_LEVEL__ __OPTIMIZE__ __OPTIMIZE_SIZE__'.split())

class Reject(Exception):
    def __init__(self, stage, reason, detail=''):
        super().__init__(reason)
        self.stage, self.reason, self.detail = stage, reason, str(detail)[:1800]

def tokens(data):
    return TOK.finditer(data)

def ids(data):
    return {m.group().decode('ascii') for m in tokens(data) if IDENT.fullmatch(m.group())}

def token_sequence(data):
    return tuple(m.group() for m in tokens(data) if not m.group().isspace() and not m.group().startswith((b'/*',b'//')))

def headers_for(src, allow_stdlib):
    names=ids(src.encode())
    hs={h for h,n in HEADER_TOKENS.items() if names & n}
    if any(re.fullmatch(r'(?:u?int_(?:least|fast)\d+_t|u?int(?:8|16|32|64)_c|(?:U?INT)(?:_LEAST|_FAST)?\d+_(?:MIN|MAX|C))',n,re.I) for n in names):
        hs.add('stdint.h')
    if allow_stdlib: hs.update(LIB[n] for n in names if n in LIB)
    return sorted(hs)

def includes(headers):
    return ''.join(f'#include <{h}>\n' for h in headers)

def walk(node):
    if not isinstance(node,dict): return
    yield node
    for c in node.get('inner',[]): yield from walk(c)

def loc_offset(loc):
    if 'offset' not in loc or 'spellingLoc' in loc or 'expansionLoc' in loc:
        return None
    return loc['offset']

def node_start(n): return loc_offset(n.get('range',{}).get('begin',{}))

def node_range(n):
    b=n.get('range',{}).get('begin',{}); e=n.get('range',{}).get('end',{})
    lo=loc_offset(b); hi=loc_offset(e)
    if lo is None or hi is None or not e.get('tokLen'): raise Reject('binding_normalization','invalid_source_location')
    return lo,hi+e['tokLen']

def clang_cmd(cfg):
    return [cfg['clang'],'-target',cfg['target'],'-x','c','-std=gnu11','-Werror=implicit-function-declaration','-Werror=implicit-int','-Werror=incompatible-pointer-types','-Werror=int-conversion','-fno-color-diagnostics']

def run_clang(cfg, flags, data, stage):
    try:
        p=subprocess.run(clang_cmd(cfg)+flags+['-'],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=cfg['timeout'])
    except subprocess.TimeoutExpired:
        raise Reject(stage,'clang_timeout') from None
    if p.returncode:
        err=p.stderr.decode('utf-8','replace')[-5000:]
        reason='clang_validation_failed' if stage=='normalized_validation' else 'clang_semantic_error'
        if stage=='semantic_parse':
            if re.search(r'unknown type name|must use .struct. tag',err): reason='unknown_type_or_missing_typedef'
            elif re.search(r'implicit declaration of function|call to undeclared function',err): reason='unresolved_external_function'
            elif re.search(r'undeclared identifier|use of undeclared',err): reason='unknown_identifier_or_missing_macro'
            elif 'file not found' in err: reason='missing_header'
            elif 'expected ' in err: reason='syntax_or_unexpanded_macro'
        raise Reject(stage,reason,err)
    if len(p.stdout)>cfg['max_ast_bytes']:
        raise Reject(stage,'clang_output_too_large',len(p.stdout))
    return p.stdout

def ast_json(cfg,data,stage):
    raw=run_clang(cfg,['-fsyntax-only','-Xclang','-ast-dump=json'],data,stage)
    try: return json.loads(raw)
    except (ValueError,RecursionError) as e: raise Reject(stage,'invalid_clang_ast',e) from None

def defn(n):
    return n.get('kind')=='FunctionDecl' and any(c.get('kind')=='CompoundStmt' for c in n.get('inner',[]))

def primitive_aliases(tree):
    # Only unqualified scalar aliases can be substituted lexically without
    # changing pointer/array declarator precedence or qualifier binding.
    raw=collections.defaultdict(set)
    for n in tree.get('inner',[]):
        if n.get('kind')=='TypedefDecl' and n.get('name'):
            t=n.get('type',{}); raw[n['name']].add(t.get('desugaredQualType',t.get('qualType','')))
    result={}
    for _ in range(len(raw)+1):
        changed=False
        for name,vals in raw.items():
            if name in result or name in PRIMITIVE or len(vals)!=1: continue
            words=next(iter(vals)).split()
            exp=' '.join(result.get(w,w) for w in words)
            if exp and all(w in PRIMITIVE for w in exp.split()):
                result[name]=exp; changed=True
        if not changed: break
    return result

def canonical_type(q,aliases):
    return re.sub(r'\b[A-Za-z_]\w*\b',lambda m:aliases.get(m.group(),m.group()),q)

def validate_type(q,aliases):
    if not q: return ''
    q=canonical_type(q,aliases)
    if re.search(r'\b(?:struct|union|enum)\b',q): raise Reject('type_filter','struct_union_enum',q)
    if re.search(r'\(\s*\*[^)]*\)\s*\(',q): raise Reject('type_filter','function_pointer_type',q)
    if any(not re.fullmatch(r'\s*\d*\s*',s) for s in re.findall(r'\[([^\]]*)\]',q)):
        raise Reject('type_filter','variable_length_or_dependent_array',q)
    if not ids(q.encode()) <= PRIMITIVE|QUALIFIERS:
        raise Reject('type_filter','custom_or_unsupported_type',q)
    if any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_ *(),.[]\t\n' for c in q):
        raise Reject('type_filter','custom_or_unsupported_type',q)
    return q

def external_proto(name,q,aliases):
    q=validate_type(q,aliases)
    m=re.fullmatch(r'(.+?)\s*\(([^()]*)\)',q)
    if not m or not m.group(2).strip() or '[' in q:
        raise Reject('dependency_filter','unsupported_external_prototype',f'{name}: {q}')
    ret=m.group(1).strip(); params=m.group(2).strip()
    return f'extern {ret} {name}({params});'

class Side:
    def __init__(self,src,expected,preamble,cfg):
        self.src=src; self.expected=expected; self.preamble=preamble; self.cfg=cfg
        self.headers=headers_for(src,cfg['allow_stdlib'])
        self.bindings=[]; self.refs=[]; self.labels=[]; self.external={}; self.libcalls=set(); self.builtins=set()
        self.aliases={}; self.edits={}; self.stage_done=[]

    def parse(self):
        if not re.fullmatch(r'[A-Za-z_]\w*',self.expected,re.ASCII): raise Reject('semantic_parse','unsupported_function_name',self.expected)
        if len(self.src.encode())>self.cfg['max_source_bytes']: raise Reject('semantic_parse','source_too_large')
        bad=ids(self.src.encode()) & UNSTABLE
        if bad: raise Reject('semantic_parse','context_dependent_predefined_macro',','.join(sorted(bad)))
        if re.search(r'^\s*#',self.src,re.M): raise Reject('semantic_parse','preprocessor_directive_in_function','Supply resolved context; conditional source fragments are not guessed.')
        # C guarantees callable library functions even when a function-like macro exists.
        # Undefine only the standard ctype macros introduced by our headers,
        # before project context is applied; project-specific macros remain intact.
        ctype_undef = ''.join(f'#undef {n}\n' for n,h in LIB.items() if h=='ctype.h') if self.cfg['allow_stdlib'] and 'ctype.h' in self.headers else ''
        prefix=((includes(self.headers)+ctype_undef).encode()+b'\ntypedef int '+MARK_CONTEXT+b';\n'+self.preamble.encode()+b'\ntypedef int '+MARK_SOURCE+b';\n')
        self.pp=run_clang(self.cfg,['-E','-P'],prefix+self.src.encode()+b'\n','semantic_parse')
        def boundary(mark):
            hits=list(re.finditer(rb'\btypedef\s+int\s+'+mark+rb'\s*;',self.pp))
            if len(hits)!=1: raise Reject('semantic_parse','context_boundary_not_preserved')
            return hits[0].end()
        ctx=boundary(MARK_CONTEXT); source=boundary(MARK_SOURCE)
        if ctx>=source: raise Reject('semantic_parse','context_boundary_not_preserved')
        self.tree=ast_json(self.cfg,self.pp,'semantic_parse')
        ext=self.tree.get('inner',[])
        candidates=[n for n in ext if defn(n) and (node_start(n) or -1)>=source and n.get('name')==self.expected]
        if len(candidates)!=1: raise Reject('semantic_parse','target_function_not_unique',self.expected)
        self.func=candidates[0]; self.lo,self.hi=node_range(self.func)
        for n in ext:
            if n is self.func or n.get('isImplicit'): continue
            offset=node_start(n)
            if offset is not None and offset>=source:
                raise Reject('semantic_parse','not_single_function',n.get('kind',''))
        self.nodes=list(walk(self.func)); self.decls={n['id']:n for n in walk(self.tree) if 'id' in n and n.get('kind','').endswith('Decl')}
        self.context_ids={n['id'] for n in self.decls.values() if (node_start(n) or -1)>=ctx and (node_start(n) or -1)<source}
        self.aliases=primitive_aliases(self.tree)
        self.stage_done.append('semantic_parse')

    def types(self):
        for n in self.nodes:
            kind=n.get('kind','')
            if kind in {'RecordDecl','EnumDecl','MemberExpr','OffsetOfExpr','IndirectFieldDecl','FieldDecl'}:
                raise Reject('type_filter','struct_union_enum_or_member_access',kind)
            if kind=='TypedefDecl': raise Reject('type_filter','local_typedef')
            if kind in {'GCCAsmStmt','MSAsmStmt','IndirectGotoStmt','AddrLabelExpr','PredefinedExpr','StmtExpr','VAArgExpr','BlockExpr'}:
                raise Reject('type_filter','unsupported_extension',kind)
            if kind.endswith('Attr') and not n.get('implicit'):
                raise Reject('type_filter','unsupported_explicit_attribute',kind)
            if kind=='FunctionDecl' and n is not self.func: raise Reject('type_filter','nested_or_local_function_declaration')
            # Check declared and explicit types; references and calls checked below.
            if kind in {'FunctionDecl','ParmVarDecl','VarDecl','CStyleCastExpr','CompoundLiteralExpr','UnaryExprOrTypeTraitExpr','GenericSelectionExpr'}:
                for field in ('type','argType'):
                    t=n.get(field,{})
                    if isinstance(t,dict):
                        validate_type(t.get('desugaredQualType',t.get('qualType','')),self.aliases)
                        validate_type(t.get('qualType',''),self.aliases)
            if kind=='ParmVarDecl' and not n.get('name'): raise Reject('type_filter','unnamed_parameter')
            if kind in {'VarDecl','ParmVarDecl'} and n.get('storageClass')=='extern':
                raise Reject('dependency_filter','external_variable_declaration')
        if self.func.get('variadic'): raise Reject('type_filter','variadic_target_function')
        self.stage_done.append('type_filter')

    def _edit(self,loc,old,key):
        off=loc_offset(loc); raw=old.encode()
        if off is None or not (self.lo<=off<self.hi) or self.pp[off:off+len(raw)]!=raw or loc.get('tokLen')!=len(raw):
            raise Reject('binding_normalization','identifier_location_mismatch',old)
        prev=self.edits.get(off)
        val=(len(raw),key)
        if prev is not None and prev!=val: raise Reject('binding_normalization','conflicting_identifier_edit',old)
        self.edits[off]=val

    def dependencies(self):
        local={}
        for n in self.nodes:
            k=n.get('kind')
            if k in {'VarDecl','ParmVarDecl'}:
                name=n.get('name'); ident=n.get('id')
                if not name or not ident: raise Reject('binding_normalization','unnamed_declaration')
                kind='arg' if k=='ParmVarDecl' else ('static' if n.get('storageClass')=='static' else 'var')
                b={'id':ident,'name':name,'kind':kind,'type':canonical_type(n.get('type',{}).get('qualType',''),self.aliases),'offset':loc_offset(n.get('loc',{}))}
                self.bindings.append(b); local[ident]=b
                self._edit(n.get('loc',{}),name,ident)
            elif k=='LabelStmt':
                ident=n.get('declId'); name=n.get('name')
                if not ident or not name: raise Reject('binding_normalization','invalid_label')
                self.labels.append({'id':ident,'name':name,'kind':'label','type':'','offset':node_start(n)})
                self._edit(n.get('range',{}).get('begin',{}),name,ident)
        self.bindings.sort(key=lambda x:x['offset'] if x['offset'] is not None else -1)
        self.labels.sort(key=lambda x:x['offset'] if x['offset'] is not None else -1)
        label_names={x['id']:x['name'] for x in self.labels}
        self._edit(self.func.get('loc',{}),self.expected,'@self')
        direct_refs=set()
        for n in self.nodes:
            if n.get('kind')!='CallExpr': continue
            children=n.get('inner',[])
            if not children: raise Reject('dependency_filter','indirect_call')
            callee=children[0]
            while callee.get('kind') in {'ImplicitCastExpr','ParenExpr','CStyleCastExpr'} and len(callee.get('inner',[]))==1:
                callee=callee['inner'][0]
            if callee.get('kind')!='DeclRefExpr' or callee.get('referencedDecl',{}).get('kind')!='FunctionDecl':
                raise Reject('dependency_filter','indirect_call')
            direct_refs.add(callee.get('id'))
        for n in self.nodes:
            k=n.get('kind')
            if k=='GotoStmt':
                ident=n.get('targetLabelDeclId')
                if ident not in label_names: raise Reject('binding_normalization','unknown_label')
                self._edit(n.get('range',{}).get('end',{}),label_names[ident],ident)
            if k!='DeclRefExpr': continue
            d=n.get('referencedDecl',{}); ident=d.get('id'); name=d.get('name',''); dk=d.get('kind')
            if ident in local: key=ident
            elif dk=='FunctionDecl':
                if n.get('id') not in direct_refs: raise Reject('dependency_filter','function_address_reference',name)
                if name==self.expected: key='@self'
                elif name in LIB and self.cfg['allow_stdlib']:
                    self.libcalls.add(name); key='@keep:'+name
                    if LIB[name] not in self.headers: self.headers.append(LIB[name]); self.headers.sort()
                elif name in BUILTIN_CALLS and self.cfg['allow_stdlib']:
                    self.builtins.add(name); key='@keep:'+name
                elif self.cfg['allow_external'] and ident in self.context_ids:
                    q=d.get('type',{}).get('qualType','')
                    # Do not invent declarations for implicit or no-prototype calls.
                    external_proto(name,q,self.aliases)
                    sig=canonical_type(q,self.aliases)
                    if name in self.external and self.external[name]!=sig: raise Reject('dependency_filter','conflicting_external_prototypes',name)
                    self.external[name]=sig; key='@external:'+name
                else: raise Reject('dependency_filter','unknown_external_function',name)
            else:
                raise Reject('dependency_filter','global_variable_or_external_constant',f'{dk}: {name}')
            self._edit(n.get('range',{}).get('begin',{}),name,key)
        self.stage_done.append('dependency_filter')

    def rewrite(self,mapping,external):
        repl={**mapping,'@self':'func0'}
        repl.update({'@external:'+k:v for k,v in external.items()})
        repl.update({'@keep:'+k:k for k in self.libcalls|self.builtins})
        raw=self.pp[self.lo:self.hi]; result=[]; hit=set()
        for m in tokens(raw):
            tok=m.group(); off=self.lo+m.start()
            if off in self.edits:
                length,key=self.edits[off]
                if len(tok)!=length or key not in repl: raise Reject('binding_normalization','identifier_token_mismatch')
                result.append(repl[key].encode()); hit.add(off)
            elif IDENT.fullmatch(tok):
                s=tok.decode()
                if s in self.aliases: result.append(self.aliases[s].encode())
                elif s in KEYWORDS: result.append(tok)
                else: raise Reject('binding_normalization','unresolved_token_after_ast',s)
            else: result.append(tok)
        if hit!=set(self.edits): raise Reject('binding_normalization','unapplied_identifier_edits')
        text=b''.join(result).decode('utf-8').strip()+'\n'
        return text

    def deps(self,external):
        # Keep only real headers and explicitly resolved external signatures.
        decls=[external_proto(external[name],q,{}) for name,q in self.external.items()]
        return includes(self.headers)+''.join(d+'\n' for d in decls)

    def validate(self,code,external):
        if self.cfg['no_clang_check']: return
        run_clang(self.cfg,['-fsyntax-only'],(self.deps(external)+code).encode(),'normalized_validation')


def assign_pair(a,b):
    counters=collections.Counter(); ma={}; mb={}
    def alloc(k):
        i=counters[k]; counters[k]+=1; return f'{k}{i}'
    before=a.bindings+a.labels; after=b.bindings+b.labels
    for x in before: ma[x['id']]=alloc(x['kind'])
    # Same name + kind: unambiguous match, or equal-count same-typed occurrences.
    ga=collections.defaultdict(list); gb=collections.defaultdict(list)
    for x in before: ga[x['kind'],x['name']].append(x)
    for y in after: gb[y['kind'],y['name']].append(y)
    used=set()
    for k,ys in gb.items():
        xs=ga.get(k,[])
        if len(xs)==len(ys)==1 or (len(xs)==len(ys) and xs and [x['type'] for x in xs]==[y['type'] for y in ys]):
            for x,y in zip(xs,ys): mb[y['id']]=ma[x['id']]; used.add(x['id'])
    aa=[x for x in a.bindings if x['kind']=='arg']; bb=[x for x in b.bindings if x['kind']=='arg']
    if len(aa)==len(bb):
        for x,y in zip(aa,bb):
            if x['id'] not in used and y['id'] not in mb and x['type']==y['type']:
                mb[y['id']]=ma[x['id']]; used.add(x['id'])
    for y in after:
        if y['id'] not in mb: mb[y['id']]=alloc(y['kind'])
    # External names are matched only by actual symbol name; a call to a different
    # function must not vanish as a pure alpha-renaming.
    names=list(dict.fromkeys([*a.external,*b.external]))
    ext={name:f'func{i+1}' for i,name in enumerate(names)}
    return ma,mb,ext

def independent(s):
    c=collections.Counter(); result={}
    for x in s.bindings+s.labels:
        kind=x['kind']; result[x['id']]=f'{kind}{c[kind]}'; c[kind]+=1
    return result

def mapping_record(s,m,external):
    counts=collections.Counter(x['name'] for x in s.bindings)
    variables={}; details=[]
    for i,x in enumerate(s.bindings):
        name=x['name']; key=name if counts[name]==1 else f'{name}@{i}'
        variables[key]=m[x['id']]
        details.append({'original':name,'normalized':m[x['id']],'kind':x['kind'],'type':x['type']})
    return {'function':{s.expected:'func0'},'variables':variables,'bindings':details,'labels':{x['name']:m[x['id']] for x in s.labels},'external_functions':{n:external[n] for n in s.external}}

def full_diff(a,b):
    al,bl=a.splitlines(),b.splitlines(); lines=[]
    for tag,i,j,k,l in difflib.SequenceMatcher(None,al,bl,autojunk=False).get_opcodes():
        if tag=='equal': lines.extend(' '+s for s in al[i:j])
        else:
            if tag in ('delete','replace'): lines.extend('-'+s for s in al[i:j])
            if tag in ('insert','replace'): lines.extend('+'+s for s in bl[k:l])
    return '\n'.join(lines)+'\n'

def normalize(task):
    key,src_a,src_b,name,ctx,cfg=task
    done=[]; side='pair'
    try:
        a=Side(src_a,name,ctx.get('before',''),cfg); b=Side(src_b,name,ctx.get('after',''),cfg)
        for stage,method in [('semantic_parse','parse'),('type_filter','types'),('dependency_filter','dependencies')]:
            for side,s in [('before',a),('after',b)]: getattr(s,method)()
            done.append(stage)
        side='pair'; ma,mb,external=assign_pair(a,b)
        aa=a.rewrite(ma,external); bb=b.rewrite(mb,external)
        xa=a.rewrite(independent(a),external); xb=b.rewrite(independent(b),external)
        done.append('binding_normalization')
        if token_sequence(xa.encode())==token_sequence(xb.encode()) or token_sequence(aa.encode())==token_sequence(bb.encode()):
            raise Reject('nonempty_patch','empty_after_normalization')
        done.append('nonempty_patch')
        # Formatting is optional and only accepted if the lexical tokens match.
        format_status={'before':'not_requested','after':'not_requested'}
        if cfg.get('clang_format'):
            for side,code in [('before',aa),('after',bb)]:
                try:
                    p=subprocess.run([cfg['clang_format'],'--assume-filename=normalized.c','--style=LLVM'],input=code.encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=cfg['timeout'])
                except subprocess.TimeoutExpired:
                    format_status[side]='fallback_timeout'; continue
                if p.returncode or token_sequence(p.stdout)!=token_sequence(code.encode()):
                    format_status[side]='fallback_token_mismatch_or_error'; continue
                format_status[side]='formatted'
                if side=='before': aa=p.stdout.decode().strip()+'\n'
                else: bb=p.stdout.decode().strip()+'\n'
        for side,s,code in [('before',a,aa),('after',b,bb)]: s.validate(code,external)
        if not cfg['no_clang_check']: done.append('normalized_validation')
        side='pair'; patch=full_diff(aa,bb)
        if '\n'.join(l[1:] for l in patch.splitlines() if l[0]!='+')+'\n'!=aa or '\n'.join(l[1:] for l in patch.splitlines() if l[0]!='-')+'\n'!=bb:
            raise Reject('binding_normalization','diff_roundtrip_mismatch')
        return key,{'ok':True,'stages_passed':done,'source_normalized_before':aa,'source_normalized_after':bb,'source_normalized_diff':patch,'normalization_headers_before':a.headers,'normalization_headers_after':b.headers,'normalization_dependencies_before':a.deps(external),'normalization_dependencies_after':b.deps(external),'identifier_mapping':{'before':mapping_record(a,ma,external),'after':mapping_record(b,mb,external)},'normalized_changed_lines':sum(l[0] in '+-' for l in patch.splitlines()),'normalization_context_used':{'before':bool(a.preamble),'after':bool(b.preamble)},'normalization_compiler_checked':not cfg['no_clang_check'],'normalization_format':format_status}
    except Reject as e:
        return key,{'ok':False,'stage':e.stage,'reason':e.reason,'detail':e.detail,'side':side,'stages_passed':done}
    except (RecursionError,UnicodeError) as e:
        return key,{'ok':False,'stage':'binding_normalization','reason':type(e).__name__,'detail':str(e)[:1800],'side':side,'stages_passed':done}


def input_paths(inputs):
    paths=[]
    for item in inputs:
        p=Path(item).resolve()
        if p.is_dir():
            found=[p/f'{s}.jsonl' for s in SPLITS if (p/f'{s}.jsonl').is_file()]
            if not found: raise ValueError(f'No split JSONL files in {p}')
            paths.extend(found)
        elif p.is_file(): paths.append(p)
        else: raise FileNotFoundError(p)
    return list(dict.fromkeys(paths))

def snapshot(paths):
    return [{'path':str(p),'size':p.stat().st_size,'mtime_ns':p.stat().st_mtime_ns} for p in paths]

def rows(paths):
    seen={}
    for p in paths:
        with p.open(encoding='utf-8') as f:
            for lineno,line in enumerate(f,1):
                if not line.strip(): continue
                try:
                    r=json.loads(line)
                    for k in ('sample_id','patch_id','project','function_name','optimization',*SIX):
                        if not isinstance(r.get(k),str) or not r[k].strip(): raise ValueError(f'missing/invalid {k}')
                    split=p.stem if p.stem in SPLITS else r.get('split','train')
                    if split not in SPLITS: raise ValueError(f'Invalid split {split}')
                except (ValueError,TypeError,AttributeError) as e:
                    raise ValueError(f'{p}:{lineno}: {e}') from e
                sid=r['sample_id']; digest=hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
                if sid in seen:
                    if seen[sid]!=(digest,split): raise ValueError(f'Conflicting duplicate sample_id: {sid} at {p}:{lineno}')
                    continue
                seen[sid]=(digest,split)
                key=hashlib.sha256(json.dumps([r['project'],r['patch_id'],r['function_name'],r['source_before'],r['source_after']],ensure_ascii=False).encode()).hexdigest()
                yield key,split,r

def chunks(it,n):
    chunk=[]
    for item in it:
        chunk.append(item)
        if len(chunk)>=n: yield chunk; chunk=[]
    if chunk: yield chunk

def context_key(r): return (r['project'],r['patch_id'],r['function_name'])

def load_context(path):
    if not path: return {},None
    p=Path(path).resolve(); raw=p.read_bytes(); data={}
    for i,line in enumerate(raw.decode('utf-8').splitlines(),1):
        if not line.strip(): continue
        r=json.loads(line); k=context_key(r)
        if not all(isinstance(x,str) and x for x in k): raise ValueError(f'{p}:{i}: invalid context key')
        v={side:r.get('preamble_'+side,'') for side in ('before','after')}
        if not all(isinstance(x,str) for x in v.values()): raise ValueError(f'{p}:{i}: preambles must be strings')
        if k in data: raise ValueError(f'{p}:{i}: duplicate context key {k}')
        data[k]=v
    return data,{'path':str(p),'sha256':hashlib.sha256(raw).hexdigest(),'entries':len(data)}

def unit_options(args):
    maps=[]
    for entry in args.unit_path_map:
        if '=' not in entry: raise ValueError('--unit-path-map requires OLD=NEW')
        old,new=entry.split('=',1)
        if not old or not new: raise ValueError('--unit-path-map requires nonempty OLD=NEW')
        maps.append((str(Path(old).resolve()),str(Path(new).resolve())))
    maps.sort(key=lambda x:len(x[0]),reverse=True)
    return {'root':str(Path(args.unit_root or os.getcwd()).resolve()),'maps':maps}

def unit_status(r,opts):
    m=r.get('metadata') or {}; missing={}
    if not isinstance(m,dict): return {k:'invalid_metadata' for k in UNITS}
    for k in UNITS:
        raw=m.get(k)
        if not isinstance(raw,str) or not raw.strip(): missing[k]='missing_field'; continue
        try:
            p=Path(raw)
            if not p.is_absolute(): p=Path(opts['root'])/p
            # Match directory components, not partial path prefixes.
            for old,new in opts['maps']:
                try: rel=p.relative_to(old)
                except ValueError: continue
                p=Path(new)/rel; break
            if not p.is_file(): missing[k]='file_not_found'
            elif p.stat().st_size<=0: missing[k]='empty_file'
        except (OSError,ValueError): missing[k]='invalid_or_unreadable_path'
    return missing

def put_meta(db,key,value): db.execute('INSERT INTO meta VALUES (?,?)',(key,json.dumps(value,ensure_ascii=False)))
def get_meta(db,key):
    row=db.execute('SELECT value FROM meta WHERE key=?',(key,)).fetchone()
    if row is None: raise ValueError(f'Cache missing {key}; run stats first')
    return json.loads(row[0])

def init_project():
    return {'all_pairs':set(),'source_pairs':set(),'unit_pairs':set(),'input_variants':0,'source_variants':0,'unit_variants':0,'stage_pairs':collections.Counter(),'source_reasons':collections.Counter(),'variant_reasons':collections.Counter(),'unit_missing':collections.Counter(),'unit_missing_all':collections.Counter(),'context_pairs':0,'examples':collections.defaultdict(list)}

def summarize(p,require_units):
    return {'input_unique':len(p['all_pairs']),'input_variants':p['input_variants'],'source_passed_unique':len(p['source_pairs']),'source_passed_variants':p['source_variants'],'source_and_units_unique':len(p['unit_pairs']),'source_and_units_variants':p['unit_variants'],'source_passed_but_no_valid_unit_unique':len(p['source_pairs']-p['unit_pairs']),'source_passed_missing_units_variants':p['source_variants']-p['unit_variants'],'retained_unique':len(p['unit_pairs'] if require_units else p['source_pairs']),'retained_variants':p['unit_variants'] if require_units else p['source_variants'],'stage_passed_unique':dict(p['stage_pairs']),'rejected_unique_by_reason':dict(p['source_reasons']),'rejected_variants_by_reason':dict(p['variant_reasons']),'missing_unit_fields_among_source_passed':dict(p['unit_missing']),'missing_unit_fields_all_variants':dict(p['unit_missing_all']),'context_pairs':p['context_pairs'],'failure_examples':dict(p['examples'])}

def scan(args):
    paths=input_paths(args.inputs); snap=snapshot(paths)
    cache=Path(args.cache).resolve(); cache.parent.mkdir(parents=True,exist_ok=True)
    if cache.exists(): raise FileExistsError(f'{cache} exists; choose a new cache path')
    clang=shutil.which(args.clang)
    if not clang: raise RuntimeError(f'{args.clang} not found; Clang is required even with --no-clang-check')
    formatter=shutil.which(args.clang_format) if args.clang_format else None
    if args.clang_format and not formatter: raise RuntimeError(f'{args.clang_format} not found')
    version=subprocess.check_output([clang,'--version'],text=True).splitlines()[0]
    cfg={'clang':clang,'clang_version':version,'target':args.target,'allow_stdlib':args.allow_stdlib,'allow_external':not args.no_external,'no_clang_check':args.no_clang_check,'timeout':args.timeout,'max_source_bytes':args.max_source_bytes,'max_ast_bytes':args.max_ast_mb*1024*1024,'clang_format':formatter}
    contexts,context_info=load_context(args.context_jsonl); uopts=unit_options(args)
    temp=cache.with_name(cache.name+'.tmp')
    if temp.exists(): raise FileExistsError(f'{temp} exists; another scan may be running')
    # Reserve temporary cache atomically to avoid concurrent writers.
    fd=os.open(temp,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
    db=sqlite3.connect(temp)
    db.executescript('CREATE TABLE result(key TEXT PRIMARY KEY,payload TEXT NOT NULL); CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL); CREATE TABLE variant(sample_id TEXT PRIMARY KEY,pair_key TEXT NOT NULL,split TEXT NOT NULL,unit_missing TEXT NOT NULL);')
    decisions={}; projects=collections.defaultdict(init_project); n=0; seen_context=set()
    try:
        with concurrent.futures.ProcessPoolExecutor(max_workers=args.jobs) as pool:
            for batch in chunks(rows(paths),256):
                tasks={}; first={}
                for key,split,r in batch:
                    if key not in decisions and key not in tasks:
                        ck=context_key(r); ctx=contexts.get(ck,{})
                        if ck in contexts: seen_context.add(ck)
                        tasks[key]=(key,r['source_before'],r['source_after'],r['function_name'],ctx,cfg); first[key]=r
                for key,result in pool.map(normalize,tasks.values(),chunksize=2):
                    r=first[key]; p=projects[r['project']]
                    decisions[key]=(result['ok'],result.get('reason'))
                    db.execute('INSERT INTO result VALUES (?,?)',(key,json.dumps(result,ensure_ascii=False)))
                    p['stage_pairs'].update(result['stages_passed'])
                    if context_key(r) in contexts: p['context_pairs']+=1
                    if not result['ok']:
                        reason=result['reason']; p['source_reasons'][reason]+=1
                        if len(p['examples'][reason])<args.examples_per_reason:
                            p['examples'][reason].append({'patch_id':r['patch_id'],'sample_id':r['sample_id'],'function_name':r['function_name'],'stage':result['stage'],'side':result['side'],'detail':result['detail']})
                for key,split,r in batch:
                    p=projects[r['project']]; p['all_pairs'].add(key); p['input_variants']+=1
                    missing=unit_status(r,uopts)
                    db.execute('INSERT INTO variant VALUES (?,?,?,?)',(r['sample_id'],key,split,json.dumps(missing)))
                    p['unit_missing_all'].update(f'{k}:{v}' for k,v in missing.items())
                    ok,reason=decisions[key]
                    if not ok: p['variant_reasons'][reason]+=1; continue
                    p['source_pairs'].add(key); p['source_variants']+=1
                    if missing:
                        p['unit_missing'].update(f'{k}:{v}' for k,v in missing.items())
                        if args.require_units: p['variant_reasons']['missing_units']+=1
                    else:
                        p['unit_pairs'].add(key); p['unit_variants']+=1
                n+=len(batch); db.commit()
                if n//2048!=(n-len(batch))//2048:
                    print(f'Scanned {n:,} variants; {len(decisions):,} source pairs; source passed rows {sum(x["source_variants"] for x in projects.values()):,}; units passed rows {sum(x["unit_variants"] for x in projects.values()):,}',file=sys.stderr,flush=True)
        if snapshot(paths)!=snap: raise RuntimeError('Input changed during scan; rerun stats')
        result={k:summarize(v,args.require_units) for k,v in sorted(projects.items())}
        scalars=('input_unique','input_variants','source_passed_unique','source_passed_variants','source_and_units_unique','source_and_units_variants','source_passed_but_no_valid_unit_unique','source_passed_missing_units_variants','retained_unique','retained_variants','context_pairs')
        total={k:sum(v[k] for v in result.values()) for k in scalars}
        for k in ('stage_passed_unique','rejected_unique_by_reason','rejected_variants_by_reason','missing_unit_fields_among_source_passed','missing_unit_fields_all_variants'):
            c=collections.Counter()
            for v in result.values(): c.update(v[k])
            total[k]=dict(c)
        report={'version':VERSION,'inputs':snap,'options':{**cfg,'require_units':args.require_units,'units':uopts},'context_manifest':context_info,'context_entries_matched':len(seen_context),'projects':result,'total':total}
        put_meta(db,'report',report); db.commit(); db.close(); os.replace(temp,cache)
        report_path=cache.with_suffix(cache.suffix+'.report.json'); report_path.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
        tsv=cache.with_suffix(cache.suffix+'.tsv')
        with tsv.open('w') as f:
            fields=['input_unique','source_passed_unique','source_and_units_unique','retained_unique','input_variants','source_passed_variants','source_and_units_variants','retained_variants']
            f.write('project\t'+'\t'.join(fields)+'\tretention_pct\n')
            print(f'{"Project":20s} {"All pairs":>10s} {"Source OK":>10s} {"Units OK":>10s} {"Kept pairs":>10s} {"Rate":>8s} {"All rows":>10s} {"Kept rows":>10s}')
            for name,v in [*result.items(),('TOTAL',total)]:
                rate=v['retained_unique']*100/max(1,v['input_unique'])
                print(f'{name:20s} {v["input_unique"]:10,d} {v["source_passed_unique"]:10,d} {v["source_and_units_unique"]:10,d} {v["retained_unique"]:10,d} {rate:7.2f}% {v["input_variants"]:10,d} {v["retained_variants"]:10,d}')
                f.write(name+'\t'+'\t'.join(str(v[k]) for k in fields)+f'\t{rate:.2f}\n')
        print('\nCumulative pair stages:')
        for stage in STAGES:
            if stage=='normalized_validation' and args.no_clang_check: print(f'{stage:30s} SKIPPED'); continue
            print(f'{stage:30s} {total["stage_passed_unique"].get(stage,0):10,d}')
        print('\nFirst source rejection per unique pair:')
        for k,v in collections.Counter(total['rejected_unique_by_reason']).most_common(): print(f'{k:45s} {v:10,d}')
        print(f'\nSource-passed rows with missing units: {total["source_passed_missing_units_variants"]:,}')
        print(f'Cache: {cache}\nReport: {report_path}\nTSV: {tsv}')
    except BaseException:
        db.close()
        if temp.exists(): temp.unlink()
        raise

def export(args):
    cache=Path(args.cache).resolve(); db=sqlite3.connect(cache.as_uri()+'?mode=ro',uri=True)
    report=get_meta(db,'report')
    if report['version']!=VERSION: raise ValueError('Normalization cache version mismatch; run V2 stats')
    paths=[Path(v['path']) for v in report['inputs']]
    if snapshot(paths)!=report['inputs']: raise ValueError('Input files changed since stats; run stats again')
    require=report['options']['require_units'] if args.units=='stats' else args.units=='require'
    out=Path(args.out).resolve()
    if out.exists(): raise FileExistsError(f'Output already exists: {out}')
    out.parent.mkdir(parents=True,exist_ok=True); staging=Path(tempfile.mkdtemp(prefix=out.name+'.tmp-',dir=out.parent))
    handles={}; counts=collections.Counter(); patches=collections.defaultdict(set); projects=collections.defaultdict(set); project_rows=collections.Counter(); pair_splits=collections.defaultdict(set)
    try:
        for split in SPLITS: handles[split]=(staging/f'{split}.jsonl').open('w',encoding='utf-8')
        for key,split,r in rows(paths):
            hit=db.execute('SELECT payload FROM result WHERE key=?',(key,)).fetchone()
            variant=db.execute('SELECT pair_key,split,unit_missing FROM variant WHERE sample_id=?',(r['sample_id'],)).fetchone()
            if hit is None or variant is None or variant[:2]!=(key,split): raise ValueError('Row differs from cache; rerun stats')
            v=json.loads(hit[0]); old_missing=json.loads(variant[2])
            if not v['ok']: continue
            if require:
                now=unit_status(r,report['options']['units'])
                if now!=old_missing: raise RuntimeError(f'Unit availability changed for {r["sample_id"]}; rerun stats')
                if now: continue
            dest='train' if args.all_train else split
            pair_splits[key].add(dest)
            # Preserve original fields; use new fields for normalized supervision.
            additions={k:x for k,x in v.items() if k not in ('ok','stages_passed')}
            if any(k in r and r[k]!=x for k,x in additions.items()): raise ValueError(f'Normalization field collision: {r["sample_id"]}')
            r.update(additions); r['normalization_version']=VERSION; r['original_split']=r.get('split',split); r['split']=dest
            r['normalization_unit_missing']=old_missing
            handles[dest].write(json.dumps(r,ensure_ascii=False)+'\n'); counts[dest]+=1; patches[dest].add(key); projects[r['project']].add(key); project_rows[r['project']]+=1
        if snapshot(paths)!=report['inputs']: raise RuntimeError('Input changed during export')
        expected=report['total']['source_and_units_variants' if require else 'source_passed_variants']
        if sum(counts.values())!=expected: raise RuntimeError(f'Retained count changed: {sum(counts.values())} != {expected}')
        overlap=sum(len(s)>1 for s in pair_splits.values())
        if overlap and not args.allow_split_overlap: raise RuntimeError(f'{overlap} source pairs cross splits; use --all-train for training-only export or explicitly --allow-split-overlap')
        for f in handles.values(): f.close()
        manifest={'normalization_version':VERSION,'unique':{s:len(patches[s]) for s in SPLITS},'variants':{s:counts[s] for s in SPLITS},'project_counts':{p:len(v) for p,v in sorted(projects.items())},'project_variants':dict(project_rows),'all_train':args.all_train,'require_units':require,'cross_split_pairs':overlap,'source_stats':report,'normalization_cache':str(cache)}
        (staging/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n'); staging.rename(out)
        print(json.dumps({k:v for k,v in manifest.items() if k!='source_stats'},indent=2,ensure_ascii=False)); print(f'Saved: {out}')
    finally:
        for f in handles.values(): f.close()
        if staging.exists(): shutil.rmtree(staging)
        db.close()

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('stats',help='Normalize and record statistics, no dataset export')
    s.add_argument('--inputs',nargs='+',required=True); s.add_argument('--cache',required=True); s.add_argument('--jobs',type=int,default=8)
    s.add_argument('--allow-stdlib',action='store_true',help='Allow known standard/POSIX library and selected compiler builtin calls; standard types/macros are supported separately')
    s.add_argument('--clang',default='clang-14'); s.add_argument('--target',default='x86_64-linux-gnu')
    s.add_argument('--context-jsonl',help='Trusted JSONL with project, patch_id, function_name, preamble_before/after strings (actual declarations, typedefs, macros or headers)')
    s.add_argument('--no-external',action='store_true',help='Reject all non-standard external calls even if declared in supplied context')
    s.add_argument('--no-clang-check',action='store_true',help='Skip final normalized syntax check only; semantic AST is still required (not recommended)')
    s.add_argument('--require-units',action='store_true',help='Default export requires all 4 .ll/.o files; stats always report both policies')
    s.add_argument('--unit-root',help='Base directory for relative metadata paths (default current working directory)')
    s.add_argument('--unit-path-map',action='append',default=[],metavar='OLD=NEW',help='Remap moved unit directory prefixes, repeatable')
    s.add_argument('--clang-format',help='Optional clang-format executable; original preprocessed layout otherwise')
    s.add_argument('--timeout',type=int,default=30); s.add_argument('--max-source-bytes',type=int,default=256*1024); s.add_argument('--max-ast-mb',type=int,default=64); s.add_argument('--examples-per-reason',type=int,default=3)
    e=sub.add_parser('export',help='Export from completed V2 stats cache, no AST rerun')
    e.add_argument('--cache',required=True); e.add_argument('--out',required=True); e.add_argument('--all-train',action='store_true')
    e.add_argument('--units',choices=('stats','require','ignore'),default='stats',help='Override default unit requirement using the same cached source normalization')
    e.add_argument('--allow-split-overlap',action='store_true',help='Explicitly allow identical source pairs across splits (not recommended)')
    args=p.parse_args()
    if args.command=='stats':
        if min(args.jobs,args.timeout,args.max_source_bytes,args.max_ast_mb)<1 or args.examples_per_reason<0: p.error('invalid numeric option')
        scan(args)
    else: export(args)

if __name__=='__main__': main()
