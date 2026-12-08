"""Controlled lli scenarios for read_packet; never executes external I/O."""
import re
import subprocess

# Explicit return/free expectations complement original-vs-PIR state comparison.
CASES = [
    dict(name='reset', lp=2, tp=1, restart=1, reads=[], ret=-2, cleanup=False),
    dict(name='header_eof_empty', lp=0, tp=1, reads=[(0,'header',0)], ret=0, cleanup=False),
    dict(name='header_eof_partial', lp=2, tp=1, reads=[(0,'header',0)], ret=-1, cleanup=True),
    *[dict(name=f'header_errno_{err}', lp=0, tp=1, reads=[(-1,'header',err)], ret=-2 if err in (4,11) else -1, cleanup=err not in (4,11)) for err in (4,11,5)],
    dict(name='header_partial', lp=1, tp=1, reads=[(1,'header',0)], ret=-2, cleanup=False),
    dict(name='length_limit', lp=4, tp=2, length=66049, reads=[], ret=-1, cleanup=True),
    dict(name='malloc_failure', lp=4, tp=0, initial=False, fail=True, reads=[], ret=-1, cleanup=True),
    dict(name='data_eof', lp=4, tp=1, reads=[(0,'data',0)], ret=-1, cleanup=True),
    *[dict(name=f'data_errno_{err}', lp=4, tp=1, reads=[(-1,'data',err)], ret=-2 if err in (4,11) else -1, cleanup=err not in (4,11)) for err in (4,11,5)],
    dict(name='data_partial', lp=4, tp=1, reads=[(1,'data',0)], ret=-2, cleanup=False),
    dict(name='success_existing', lp=4, tp=1, reads=[(3,'data',0)], ret=1, cleanup=False),
    dict(name='success_allocated', lp=4, tp=0, initial=False, reads=[(4,'data',0)], ret=1, cleanup=False),
    dict(name='header_and_data_success', lp=0, tp=0, initial=False, reads=[(4,'header',0),(4,'data',0)], ret=1, cleanup=False),
    dict(name='fatal_then_retry', lp=4, tp=2, reads=[(-1,'data',5),(1,'data',0)], ret=-1, cleanup=True, second=-2),
]

FIELDS = ('first_return','last_return','free_calls','malloc_calls','read_calls',
          'len','len_buf_pos','tmpbuf_pos','len_buf_raw','tmpbuf_class','out_length',
          'out_ptr_class','freed_ptr_class','byte0','byte1','byte2','byte3','errno')


def program(ir, case):
    # Replace only the four external services with controlled wrappers. malloc
    # and free still use the real allocator; no fabricated pointer/noalias contract.
    ir=re.sub(r'^declare\b[^\n]*@(timed_read|__errno_location|malloc|free)\([^\n]*$', '', ir, flags=re.M)
    for name in ('timed_read','__errno_location','malloc','free'):
        ir=re.sub(r'@'+name+r'(?=\()', '@patchir_test_'+name, ir)
    length=case.get('length',4)
    network=int.from_bytes(length.to_bytes(4,'big'),'little')
    count=len(FIELDS)
    fmt=' '.join(['%d']*count)+'\\0A\\00'
    fmtsize=count*3+1
    cases='\n'.join(f'i32 {i}, label %step{i}' for i in range(len(case['reads'])))
    steps=[]
    for i,(value,phase,err) in enumerate(case['reads']):
        code=[f'step{i}:',f'store i32 {err}, ptr @patchir_test_errno']
        for j in range(max(value,0)):
            byte=length.to_bytes(4,'big')[case['lp']+j] if phase=='header' else 90
            code.extend([f'%dst{i}_{j} = getelementptr i8, ptr %dst, i64 {j}',f'store i8 {byte}, ptr %dst{i}_{j}'])
        code.append(f'ret i32 {value}')
        steps.append('\n'.join(code))
    helpers=f'''
@patchir_test_errno = internal global i32 0
@patchir_test_reads = internal global i32 0
@patchir_test_frees = internal global i32 0
@patchir_test_allocs = internal global i32 0
@patchir_test_last_free = internal global ptr null
@patchir_test_format = private constant [{fmtsize} x i8] c"{fmt}"
declare i32 @printf(ptr, ...)
declare ptr @malloc(i64)
declare void @free(ptr)
declare void @llvm.memset.p0.i64(ptr, i8, i64, i1)
define ptr @patchir_test___errno_location() {{ ret ptr @patchir_test_errno }}
define ptr @patchir_test_malloc(i64 %size) {{
 %n = load i32, ptr @patchir_test_allocs
 %next = add i32 %n, 1
 store i32 %next, ptr @patchir_test_allocs
 br i1 {str(case.get('fail',False)).lower()}, label %failed, label %allocate
failed: ret ptr null
allocate:
 %p = call ptr @malloc(i64 %size)
 %isnull = icmp eq ptr %p, null
 br i1 %isnull, label %failed, label %init
init:
 call void @llvm.memset.p0.i64(ptr %p, i8 -91, i64 %size, i1 false)
 ret ptr %p
}}
define void @patchir_test_free(ptr %p) {{
 %n = load i32, ptr @patchir_test_frees
 %next = add i32 %n, 1
 store i32 %next, ptr @patchir_test_frees
 store ptr %p, ptr @patchir_test_last_free
 call void @free(ptr %p)
 ret void
}}
define i32 @patchir_test_timed_read(i32 %fd, ptr %dst, i64 %size, i32 %timeout) {{
 %n = load i32, ptr @patchir_test_reads
 %next = add i32 %n, 1
 store i32 %next, ptr @patchir_test_reads
 switch i32 %n, label %unexpected [{cases}]
{chr(10).join(steps)}
unexpected: ret i32 -99
}}
define i32 @patchir_test_ptrclass(ptr %p, ptr %initial) {{
 %same = icmp eq ptr %p, %initial
 %class = select i1 %same, i32 1, i32 2
 %null = icmp eq ptr %p, null
 %r = select i1 %null, i32 0, i32 %class
 ret i32 %r
}}
define i32 @patchir_test_byte(ptr %p, i64 %index) {{
 %null = icmp eq ptr %p, null
 br i1 %null, label %empty, label %read
empty: ret i32 -1
read:
 %ptr = getelementptr i8, ptr %p, i64 %index
 %v = load i8, ptr %ptr
 %r = zext i8 %v to i32
 ret i32 %r
}}
define i32 @main() {{
 %initial = call ptr @malloc(i64 32)
 call void @llvm.memset.p0.i64(ptr %initial, i8 17, i64 32, i1 false)
 %out = alloca {{i64, ptr}}
 %outptr = getelementptr {{i64, ptr}}, ptr %out, i32 0, i32 1
 store i64 999, ptr %out
 store ptr null, ptr %outptr
 store i32 99, ptr @read_packet.len
 store i32 {network}, ptr @read_packet.len_buf
 store i32 {case['lp']}, ptr @read_packet.len_buf_pos
 store i32 {case['tp']}, ptr @read_packet.tmpbuf_pos
 store ptr {'%initial' if case.get('initial',True) else 'null'}, ptr @read_packet.tmpbuf
 %first = call i32 @read_packet(i32 0, ptr %out, i32 0, i32 {case.get('restart',0)})
'''
    last='%first'
    if 'second' in case:
        helpers+=' %second = call i32 @read_packet(i32 0, ptr %out, i32 0, i32 0)\n'
        last='%second'
    helpers+='''
 %frees = load i32, ptr @patchir_test_frees
 %allocs = load i32, ptr @patchir_test_allocs
 %reads = load i32, ptr @patchir_test_reads
 %len = load i32, ptr @read_packet.len
 %lp = load i32, ptr @read_packet.len_buf_pos
 %tp = load i32, ptr @read_packet.tmpbuf_pos
 %lenraw = load i32, ptr @read_packet.len_buf
 %tmp = load ptr, ptr @read_packet.tmpbuf
 %tmpclass = call i32 @patchir_test_ptrclass(ptr %tmp, ptr %initial)
 %olen = load i64, ptr %out
 %olen32 = trunc i64 %olen to i32
 %optr = load ptr, ptr %outptr
 %outclass = call i32 @patchir_test_ptrclass(ptr %optr, ptr %initial)
 %freed = load ptr, ptr @patchir_test_last_free
 %freeclass = call i32 @patchir_test_ptrclass(ptr %freed, ptr %initial)
 %tmpnull = icmp eq ptr %tmp, null
 %live = select i1 %tmpnull, ptr %optr, ptr %tmp
 %b0 = call i32 @patchir_test_byte(ptr %live, i64 0)
 %b1 = call i32 @patchir_test_byte(ptr %live, i64 1)
 %b2 = call i32 @patchir_test_byte(ptr %live, i64 2)
 %b3 = call i32 @patchir_test_byte(ptr %live, i64 3)
 %err = load i32, ptr @patchir_test_errno
'''
    values=['%first',last,'%frees','%allocs','%reads','%len','%lp','%tp','%lenraw','%tmpclass','%olen32','%outclass','%freeclass','%b0','%b1','%b2','%b3','%err']
    helpers+=' %printed = call i32 (ptr, ...) @printf(ptr @patchir_test_format, '+', '.join('i32 '+v for v in values)+')\n ret i32 0\n}\n'
    return ir+helpers


def execute(ir, case, path):
    path.write_text(program(ir,case))
    result=subprocess.run(['lli',str(path)],capture_output=True,text=True,timeout=15)
    if result.returncode or result.stderr:
        raise AssertionError((case['name'],result.returncode,result.stderr))
    values=list(map(int,result.stdout.split()))
    if len(values)!=len(FIELDS): raise AssertionError(result.stdout)
    return dict(zip(FIELDS,values))
