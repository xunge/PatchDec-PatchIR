"""LLVM process isolation, version checks and verification."""
from dataclasses import dataclass
from pathlib import Path
import json
import os
import subprocess
import tempfile
import time
from .errors import PatchIRError
from .artifacts import write_json, publish


def run(argv, *, env=None, timeout=120, allowed=(0,)):
    try:
        p = subprocess.run(list(map(str,argv)),env=env,capture_output=True,text=True,timeout=timeout)
    except (OSError,subprocess.TimeoutExpired) as e:
        raise PatchIRError(str(e)) from e
    if p.returncode not in allowed:
        raise PatchIRError(f'{argv[0]} exited {p.returncode}: {p.stderr.strip()}')
    return p



@dataclass
class Toolchain:
    plugin: Path
    opt: str = 'opt'
    timeout: int = 120

    def check(self):
        if not self.plugin.is_file():
            raise PatchIRError(f'plugin missing: {self.plugin}; run cmake --build build')
        version = run([self.opt,'--version'],timeout=self.timeout).stdout
        if 'version 18.' not in version:
            raise PatchIRError('LLVM 18 opt is required (must match plugin)')

    def verify(self, path):
        run([self.opt,'-passes=verify','-disable-output',Path(path).resolve()],timeout=self.timeout)

    def transform(self, source, output, analysis, mode, rename=None):
        source,output,analysis = map(lambda p:Path(p).resolve(),(source,output,analysis))
        if source in (output,analysis) or output == analysis:
            raise PatchIRError('input and output paths must be distinct')
        if not source.is_file():
            raise PatchIRError(f'input missing: {source}')
        output.parent.mkdir(parents=True,exist_ok=True)
        analysis.parent.mkdir(parents=True,exist_ok=True)
        start=time.perf_counter()
        with tempfile.TemporaryDirectory(prefix='.patchir-',dir=output.parent) as td:
            tmp=Path(td); out=tmp/'output.pir'; meta=tmp/'analysis.json'
            env={k:v for k,v in os.environ.items() if not k.startswith('PATCHIR_')}
            env.update(PATCHIR_OUTPUT=str(out),PATCHIR_ANALYSIS=str(meta))
            if rename is not None:
                write_json(tmp/'rename.json',rename); env['PATCHIR_RENAME']=str(tmp/'rename.json')
            p=run([self.opt,'-load-pass-plugin',self.plugin.resolve(),'-passes='+mode,
                   '-disable-output',source],env=env,timeout=self.timeout)
            self.verify(out)
            data=json.loads(meta.read_text())
            publish([(out,output),(meta,analysis)])
        return {'seconds':time.perf_counter()-start,'stderr':p.stderr,'analysis':data}



def normalize(tc, source, output, raw=False):
    return tc.transform(source,output,str(output)+'.json','patchir-raw' if raw else 'patchir')

