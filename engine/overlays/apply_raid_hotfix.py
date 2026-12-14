"""Merge the reviewed raid hotfix into an official source tree, rejecting conflicts."""
import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

MISSING=object()

def merge(base,current,hotfix,path=''):
    if current==hotfix or hotfix==base:return current
    if current==base:return hotfix
    if all(isinstance(x,dict) for x in (base,current,hotfix)):
        result={}
        for key in sorted(base.keys()|current.keys()|hotfix.keys()):
            value=merge(base.get(key,MISSING),current.get(key,MISSING),hotfix.get(key,MISSING),path+'/'+key)
            if value is not MISSING:result[key]=value
        return result
    raise ValueError('Conflicting hotfix data: '+path)

def apply(base,hotfix,target,paths):
    env={k:v for k,v in os.environ.items() if not k.startswith('GIT_CONFIG_')}
    for name in paths:
        relative=Path(name)
        if relative.is_absolute() or '..' in relative.parts:raise ValueError('Unsafe hotfix path')
        old=base/relative;incoming=hotfix/relative;dest=target/relative
        if name=='assets/database/db.bin':continue
        a=old.read_bytes();b=dest.read_bytes();c=incoming.read_bytes()
        if b==c or a==c:continue
        if a==b:dest.write_bytes(c);continue
        if name.endswith('.json'):
            compressed=name=='assets/db_inputs/spell_store_inputs.json'
            decode=lambda raw:json.loads(gzip.decompress(raw) if compressed else raw)
            value=merge(decode(a),decode(b),decode(c),name)
            raw=json.dumps(value,separators=(',',':'),ensure_ascii=False).encode()
            dest.write_bytes(gzip.compress(raw,mtime=0) if compressed else raw)
            continue
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            for label,data in [('base',a),('current',b),('hotfix',c)]:
                (root/label).write_bytes(data)
            process=subprocess.run([shutil.which('git') or 'git','merge-file','-p',str(root/'current'),str(root/'base'),str(root/'hotfix')],env=env,capture_output=True)
            if process.returncode:raise ValueError('Conflicting hotfix file: '+name)
            dest.write_bytes(process.stdout)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('base','hotfix','target','manifest'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();apply(args.base,args.hotfix,args.target,json.loads(args.manifest.read_text()))
