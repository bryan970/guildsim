"""GuildSim beta: isolated installer, native comparisons and desktop setup.

All private configuration/cache stays in the user's LocalAppData directory.
No game input automation, Lua execution, or writes to other addons.
"""
from __future__ import annotations
import argparse
import copy
import ctypes
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid

from lua_data import loads, saved_characters
from pipeline.gear_policy import is_fishing_gear

VERSION = '0.2.0-beta.43'
ENGINE_VERSION = 'v1.0.42'
ENGINE_COMMIT = '775eed4e42d7f4cad5012328000edf189446cee8'
ENGINE_MERGED_COMMIT = '775eed4e42d7f4cad5012328000edf189446cee8'
ENGINE_RELEASE_COMMIT = '775eed4e42d7f4cad5012328000edf189446cee8'
BASE = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).parent / 'bundle'
STATE = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'GuildSimBeta'
PROFILES = {'ret': 'Retribution Paladin - native DPS'}
SLOTS = ['Head','Neck','Shoulders','Back','Chest','Wrists','Hands','Waist','Legs','Feet','Ring 1','Ring 2','Trinket 1','Trinket 2','Main hand','Off hand','Relic / wand']
TYPES = {1:[0],2:[1],3:[2],4:[3],5:[4],6:[5],7:[6],8:[7],9:[8],10:[9],11:[10,11],12:[12,13],13:[14],14:[16]}
UTILITY = {11122,12846}
TARGETS = {'Unspecified':0,'Beast':1,'Demon':2,'Dragonkin':3,'Elemental':4,'Giant':5,'Humanoid':6,'Mechanical':7,'Undead':8}
FAMILIES = ['Unspecified','Naga','Satyr','Aquatic','Earth elemental','Fire elemental','Mountain giant','Swine','Plant','Troll','Orc','Ogre','Wolf','Worgen','Murloc','Furbolg','Dwarf','Dinosaur','Serpentine']

def read_json(path, default=None):
    try: return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    except FileNotFoundError: return default

def atomic(path, data):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        tmp.write_text(data, encoding='utf-8'); os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)

def save(path, data): atomic(path, json.dumps(data, indent=2, ensure_ascii=False))
def digest(data): return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',',':')).encode()).hexdigest()
def file_hash(path):
    with open(path,'rb') as stream: return hashlib.file_digest(stream, 'sha256').hexdigest()

def verify_bundle(base=BASE):
    manifest = read_json(base / 'manifest.json')
    if not manifest or manifest.get('version') != VERSION: raise ValueError('Missing or incompatible release manifest. Extract the complete ZIP again.')
    for relative, expected in manifest['files'].items():
        path = (base / relative).resolve()
        if not path.is_relative_to(base.resolve()) or not path.is_file() or file_hash(path) != expected:
            raise ValueError('Release file failed verification: ' + relative)
    return manifest

def game_root(path):
    root = Path(path).expanduser().resolve()
    if (root / '_forever_' / 'Interface' / 'AddOns').is_dir(): root /= '_forever_'
    if not (root / 'Interface' / 'AddOns').is_dir() or not (root / 'WTF').is_dir():
        raise ValueError('Select the _forever_ folder containing Interface/AddOns and WTF.')
    return root

def game_running():
    if os.name != 'nt': return False
    result = subprocess.run(['tasklist','/FO','CSV','/NH'], capture_output=True, text=True, creationflags=0x08000000)
    return any(re.match(r'"(?:wow|wowclassic|wow-64|wowclassic-64)\.exe"', line, re.I) for line in result.stdout.splitlines())

def reload_blocker(root, base=BASE):
    """Return why this addon cannot be replaced using the current client's file layout."""
    root=game_root(root);addons=root/'Interface/AddOns';dest=addons/'GuildSimBeta';source=base/'addons/GuildSimBeta'
    if not (dest/'.guildsim-owned').is_file():return 'the first GuildSim addon installation'
    if not (addons/'WowSimsExporter').is_dir():return 'installing the missing WowSimsExporter dependency'
    for folder in (addons,dest,addons/'WowSimsExporter'):
        if folder.is_symlink() or (hasattr(folder,'is_junction') and folder.is_junction()):return 'a linked addon folder'
    def files(folder,suffix):return {p.relative_to(folder).as_posix():p for p in folder.rglob('*'+suffix) if p.is_file()}
    old=files(dest,'.toc');new=files(source,'.toc')
    if not old or old.keys()!=new.keys():return 'a changed addon table of contents'
    def toc_contract(path):
        result=[]
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            line=line.strip()
            if not line:continue
            if line.startswith('##'):
                key,_,value=line[2:].partition(':');key=key.strip().lower()
                if key in ('interface','dependencies','requireddeps','optionaldeps','loadondemand','savedvariables','savedvariablespercharacter'):
                    result.append((key,value.strip()))
            elif not line.startswith('#'):result.append(('file',line.replace(chr(92),'/').lower()))
        return result
    if any(toc_contract(old[name])!=toc_contract(path) for name,path in new.items()):return 'changed addon files or loading requirements'
    # Includes and scripts can also be introduced through XML. Defer structural changes.
    old_xml=files(dest,'.xml');new_xml=files(source,'.xml')
    if old_xml.keys()!=new_xml.keys() or any(old_xml[name].read_bytes()!=path.read_bytes() for name,path in new_xml.items()):return 'changed addon XML includes'
    if any(not (dest/name).is_file() for name in files(source,'.lua')):return 'new addon Lua files'
    return None


def install(root, base=BASE, check_running=True, details=False):
    """Install only our folder and a missing exporter. Never replace another addon."""
    root = game_root(root); verify_bundle(base)
    running=game_running() if check_running else False
    if running:
        reason=reload_blocker(root,base)
        if reason:raise ValueError('Close WoW for '+reason+'. Routine updates only need /reload.')
    addons = root / 'Interface' / 'AddOns'; dest = addons / 'GuildSimBeta'
    exporter = addons / 'WowSimsExporter'
    for path in (addons, dest, exporter):
        if path.is_symlink() or (hasattr(path,'is_junction') and path.is_junction()): raise ValueError('Linked addon folders are not supported by the beta installer.')
    if dest.exists() and not (dest / '.guildsim-owned').is_file(): raise ValueError('GuildSimBeta folder exists without an ownership marker; move it aside before installing.')
    stage = addons / ('.GuildSimBeta-stage-' + uuid.uuid4().hex)
    backup = root / 'GuildSimBetaBackups' / (time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8])
    had_dest = dest.exists(); installed = False; added_exporter = False
    try:
        shutil.copytree(base / 'addons' / 'GuildSimBeta', stage)
        for generated in ('Results.lua','GuildResults.json','Profiles.lua','Weights.lua','TargetWeights.lua','ItemResults.lua','WeaponResults.lua'):
            if had_dest and (dest / generated).exists(): shutil.copy2(dest / generated, stage / generated)
        if had_dest:
            backup.parent.mkdir(parents=True, exist_ok=True)
            dest.rename(backup)
        stage.rename(dest); installed = True
        if not exporter.exists():
            exporter_stage = addons / ('.WowSimsExporter-stage-' + uuid.uuid4().hex)
            try:
                shutil.copytree(base / 'addons' / 'WowSimsExporter', exporter_stage)
                exporter_stage.rename(exporter); added_exporter = True
            finally:
                if exporter_stage.exists(): shutil.rmtree(exporter_stage)
    except Exception:
        if installed: shutil.rmtree(dest)
        if had_dest and backup.exists(): backup.rename(dest)
        if added_exporter: shutil.rmtree(exporter)
        raise
    finally:
        if stage.exists(): shutil.rmtree(stage)
    message=('Installed GuildSimBeta. Use /reload in WoW to load the update. ' if running else 'Installed GuildSimBeta. ') + f'Exporter {"installed" if added_exporter else "preserved"}. ' + (f'Previous beta backed up at {backup}' if had_dest else '')
    return {'message':message,'backup':str(backup) if had_dest else None,'destination':str(dest),'reloadRequired':running} if details else message

def discover(root):
    """Read every account; keep realm/GUID, not names, as identity."""
    found = {}
    for path in sorted((game_root(root) / 'WTF' / 'Account').glob('*/SavedVariables/WowSimsExporter.lua')):
        try:
            rows = saved_characters(loads(path.read_text(encoding='utf-8-sig')))
            for row in rows:
                char = json.loads(row['data']); key = char.get('id')
                if not isinstance(key,str) or not key or char.get('flavor') != 'forever': continue
                if str(char.get('class','')).lower() != 'paladin': continue
                entry = {'character':char, 'timestamp':row['timestamp'], 'account':path.parent.parent.name,'path':str(path)}
                identity = (entry['account'], key)
                if identity not in found or entry['timestamp'] > found[identity]['timestamp']: found[identity] = entry
        except (ValueError, KeyError, IndexError, TypeError): continue
    return sorted(found.values(), key=lambda r:(r['character'].get('name',''),r['account']))

def profile_for(char):
    if char.get('class','').lower()!='paladin':raise ValueError('This suite supports Retribution Paladins only')
    return 'ret'

def sv_request(entry):
    path = Path(entry['path']).with_name('GuildSimBeta.lua')
    if not path.exists(): return {}
    data = loads(path.read_text(encoding='utf-8-sig')).get('GuildSimBetaDB',{})
    if profile_for(entry['character'])=='ret':
        request=data.get('characters',{}).get(entry['character']['id'],{})
        return {**request,'requestedAt':max(float(entry.get('timestamp',0)),float(request.get('requestedAt',0)))}
    request = data.get('characters',{}).get(entry['character']['id'],{})
    return request if isinstance(request,dict) else {}

def item_spec(link):
    if isinstance(link,dict): return {k:v for k,v in link.items() if k in ('id','enchant','randomSuffix') and (k=='id' or v)}
    if isinstance(link,int): return {'id':link}
    fields = str(link).split('item:')[-1].split('|')[0].split(':')
    try:
        if any(int(fields[i] or 0) for i in range(2,min(6,len(fields)))): raise ValueError('Sockets not supported by this beta')
        if len(fields)>12 and int(fields[12] or 0): raise ValueError('Bonus IDs not supported by this beta')
        return item_spec({'id':int(fields[0]), 'enchant':int(fields[1] or 0) if len(fields)>1 else 0, 'randomSuffix':int(fields[6] or 0) if len(fields)>6 else 0})
    except (ValueError,IndexError): raise ValueError('Unsupported item link')

def eligible(item, char, profile):
    if is_fishing_gear(item):return False
    if profile!='ret' or char.get('class','').lower()!='paladin':return False
    class_id = 2
    if item.get('classAllowlist') and class_id not in item['classAllowlist']: return False
    if item.get('reqLvl',0)>60 or item.get('phase',1)>1: return False
    horde = char['race'] in ('Undead','Troll','Orc','Tauren','WindshaperSkyborne')
    if item.get('factionRestriction',0) == (1 if horde else 2): return False
    professions = {p['name'] for p in char.get('professions',[])}
    prof = {1:'Alchemy',2:'Blacksmithing',3:'Enchanting',4:'Engineering',8:'Leatherworking',11:'Tailoring'}.get(item.get('requiredProfession'))
    if prof and prof not in professions: return False
    typ = item.get('type')
    if typ not in TYPES: return False
    if typ==13:return item.get('handType')==4 and item.get('weaponType') in (1,4,6,9)
    if typ==14:return item.get('rangedWeaponType')==7
    return item.get('armorType',0)<=4


def legal(gear, db):
    items=gear['items']; ids=[it.get('id',0) for it in items if it]
    categories={}
    for ident in ids:
        row=db.get(str(ident),{})
        if row.get('unique') and ids.count(ident)>1: return False
        category=row.get('limitCategory')
        if category:
            categories[category]=categories.get(category,0)+1
            if categories[category]>1: return False
    return True

def normalize_gear(gear):
    result=copy.deepcopy(gear);result.pop('version',None)
    result['items']=(result['items']+[{}]*17)[:17]
    return result

def candidates(entry, profile, request, db, reference, full=False):
    char=entry['character']; equipped=normalize_gear(char['gear'])
    rows=[]; seen=set()
    def add(kind, gear, **extra):
        key=digest({'kind':kind,'gear':gear})
        if key in seen or not legal(gear,db): return
        seen.add(key);rows.append({'key':key,'gear':gear,'kind':kind,**extra})
    pool={}
    links=request.get('items',{})
    links=list(links.values()) if isinstance(links,dict) else links
    for it in equipped['items']+list(links or []):
        try:
            spec=item_spec(it);ident=spec.get('id',0);row=db.get(str(ident))
            if row and eligible(row,char,profile): pool[digest(spec)]=spec
        except ValueError: pass
    explicit=request.get('pool',{})
    for ident,enabled in explicit.items():
        if enabled:
            row=db.get(str(ident))
            if row and row.get('type')==12 and eligible(row,char,profile): pool[digest({'id':int(ident)})]={'id':int(ident)}
    exclusions={int(k) for k,v in request.get('excluded',{}).items() if v}
    trinkets=[s for s in pool.values() if db[str(s['id'])].get('type')==12 and s['id'] not in UTILITY|exclusions]
    unique={digest(s):s for s in trinkets};trinkets=list(unique.values())
    if len(trinkets)>40: raise ValueError('Trinket pool exceeds 40 variants; exclude some items before comparing.')
    for a,b in itertools.combinations(trinkets,2):
        for left,right in ((a,b),(b,a)):
            gear=copy.deepcopy(equipped);gear['items'][12:14]=[left,right]
            add('pair',gear,items=[left,right],slot=-1)
    if full:
        specs=[]
        for row in db.values():
            if row.get('type')==12 or not eligible(row,char,profile): continue
            suffixes=row.get('randomSuffixOptions') or [0]
            specs.extend({'id':row['id'],'randomSuffix':s} for s in suffixes)
    else: specs=list(pool.values())
    for spec in specs:
        row=db[str(spec['id'])]
        if row.get('type')==12: continue # Pair tab covers the joint trinket objective.
        slots=[15] if row['type']==13 and row.get('handType')==3 else TYPES[row['type']]
        for slot in slots:
            gear=copy.deepcopy(reference);gear['items'][slot]=spec
            if row['type']==13 and row.get('handType')==4: gear['items'][15]={}
            if slot==15 and db.get(str(gear['items'][14].get('id')),{}).get('handType')==4: continue
            add('gear',gear,items=[spec],slot=slot)
    return rows

def native(request, base=BASE):
    with tempfile.TemporaryDirectory(prefix='guildsim-') as tmp:
        inp=Path(tmp)/'request.json';out=Path(tmp)/'response.json';save(inp,request)
        result=subprocess.run([str(base/'guildsim-engine.exe'),'--defaults',str(base/'defaults.json'),'--input',str(inp),'--output',str(out)],capture_output=True,text=True,creationflags=0x08000000 if os.name=='nt' else 0)
        if result.returncode: raise ValueError(result.stderr.strip()[-2000:] or 'Native engine failed')
        return read_json(out)

def lua(value):
    if value is None: return 'nil'
    if isinstance(value,bool): return 'true' if value else 'false'
    if isinstance(value,(float,int)):
        if not math.isfinite(value): raise ValueError('Non-finite native result')
        return str(value)
    if isinstance(value,str): return '"'+value.replace('\\','\\\\').replace('"','\\"').replace('\r','\\r').replace('\n','\\n')+'"'
    if isinstance(value,list): return '{'+','.join(lua(v) for v in value)+'}'
    return '{'+','.join('['+lua(k)+']='+lua(v) for k,v in value.items())+'}'


def diagnose(base=BASE):
    manifest=verify_bundle(base)
    result=subprocess.run([str(base/'guildsim-engine.exe'),'--capabilities'],capture_output=True,text=True,creationflags=0x08000000 if os.name=='nt' else 0,check=True)
    caps=json.loads(result.stdout)
    return {'version':VERSION,'integrity':'passed','races':caps,'profiles':PROFILES,'engineCommit':manifest['engineCommit'],'pythonRequired':False,'adminRequired':False}

def display_text(value):
    text=str(value)
    for bad,good in [('\xc3\u0192\xc2\xa2\xc3\xa2\xe2\u201a\xac\xc2\xa0\xc3\xa2\xe2\u201a\xac\xe2\u201e\xa2', ' > '), ('\xc3\u0192\xc2\xa2\xc3\xa2\xe2\u20ac\u0161\xc2\xac\xc3\xa2\xe2\u201a\xac\xc5\u201c', ' - '), ('\xc3\u0192\xc2\xa2\xc3\xa2\xe2\u20ac\u0161\xc2\xac\xc3\u201a\xc2\xa6', '...'), ('\xc3\u0192\xe2\u20ac\u0161\xc3\u201a\xc2\xb7', ' | '), ('\xc3\xa2\xe2\u20ac\xa0\xe2\u20ac\u2122', ' > '), ('\xc3\xa2\xe2\u201a\xac\xe2\u20ac\u0153', ' - '), ('\xc3\xa2\xe2\u201a\xac\xc2\xa6', '...'), ('\xc3\u201a\xc2\xb7', ' | '), ('\xe2\u20ac\xa6', '...'), ('\xe2\u2020\u2019', ' > '), ('\xe2\u20ac\u201d', ' - '), ('\xe2\u20ac\u201c', ' - '), ('\xc2\xb7', ' | '), ('\xb7', ' | '), ('\u2026', '...'), ('\u2192', ' > '), ('\u2014', ' - '), ('\u2013', ' - ')]:text=text.replace(bad,good)
    return text


class App:
    def __init__(self):
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
        self.tk=tk;self.ttk=ttk;self.dialog=filedialog;self.msg=messagebox
        self.window=tk.Tk();self.window.title('GuildSim Ret');self.window.geometry('700x670');self.window.minsize(660,650);self.window.configure(bg='#f3f6fa')
        style=ttk.Style();style.theme_use('clam')
        style.configure('.',font=('Segoe UI',10),background='#f3f6fa',foreground='#17283b')
        style.configure('Card.TCheckbutton',background='#ffffff');style.map('Card.TCheckbutton',background=[('active','#ffffff')]);style.configure('Card.TFrame',background='#ffffff');style.configure('Card.TLabel',background='#ffffff')
        style.configure('Muted.TLabel',foreground='#63758a');style.configure('CardMuted.TLabel',background='#ffffff',foreground='#63758a')
        style.configure('Title.TLabel',font=('Segoe UI Semibold',21));style.configure('Section.TLabel',font=('Segoe UI Semibold',11),background='#ffffff')
        style.configure('TButton',padding=(10,7));style.configure('Accent.TButton',background='#2463d7',foreground='#ffffff',font=('Segoe UI Semibold',10),padding=(14,9))
        style.map('Accent.TButton',background=[('active','#1d4eaa'),('disabled','#d9e2ed')],foreground=[('disabled','#6e8198')])
        style.configure('Card.Horizontal.TProgressbar',background='#2463d7',troughcolor='#e9eff7',borderwidth=0,lightcolor='#2463d7',darkcolor='#2463d7')
        self.settings=read_json(STATE/'settings.json',{});self.entries=[];self.busy=False;self.runner=None;self.events=queue.Queue()
        self.last_job=None;self.catalog_due=None;self.seen={};self.job_ok=False;self.last_update_check=0
        self.pending_update=None;self.last_pending_stamp=None;self.pending_install=False
        self.install_requested=False;self.downloading_update=False;self.checking_update=False;self.app_offer=None
        self.update_error=None
        self.engine_info={'installed':ENGINE_VERSION,'status':'checking'};self.rollback_required=bool(read_json(STATE/'active.json',{}).get('failedVersion'))
        frame=ttk.Frame(self.window,padding=22);frame.pack(fill='both',expand=True)
        header=ttk.Frame(frame);header.pack(fill='x',pady=(0,17))
        ttk.Label(header,text='GuildSim Ret',style='Title.TLabel').pack(side='left')
        ttk.Button(header,text='Settings',command=self.toggle_settings).pack(side='right')
        ttk.Label(frame,text='Retribution Paladin  |  '+VERSION,style='Muted.TLabel').pack(anchor='w',pady=(0,16))
        character=ttk.Frame(frame,style='Card.TFrame',padding=14);character.pack(fill='x',pady=(0,12))
        ttk.Label(character,text='CHARACTER',style='CardMuted.TLabel',font=('Segoe UI Semibold',9)).pack(anchor='w',pady=(0,7))
        line=ttk.Frame(character,style='Card.TFrame');line.pack(fill='x')
        self.char=tk.StringVar();self.combo=ttk.Combobox(line,textvariable=self.char,state='readonly');self.combo.pack(side='left',fill='x',expand=True)
        ttk.Button(line,text='Refresh',command=self.refresh).pack(side='left',padx=(9,0))
        sim=ttk.Frame(frame,style='Card.TFrame',padding=14);sim.pack(fill='x',pady=(0,12))
        ttk.Label(sim,text='Comparisons',style='Section.TLabel').pack(anchor='w')
        self.status=tk.StringVar(value='Ready. Capture in WoW with /guildsim, then /reload.')
        ttk.Label(sim,textvariable=self.status,style='Card.TLabel',wraplength=600).pack(anchor='w',fill='x',pady=(8,10))
        self.progress=ttk.Progressbar(sim,style='Card.Horizontal.TProgressbar',mode='determinate',maximum=100);self.progress.pack(fill='x',pady=(0,12))
        line=ttk.Frame(sim,style='Card.TFrame');line.pack(fill='x')
        self.run_button=ttk.Button(line,text='Run comparisons',style='Accent.TButton',command=self.start);self.run_button.pack(side='left')
        self.pause_button=ttk.Button(line,text='Pause',command=self.pause,state='disabled');self.pause_button.pack(side='left',padx=8)
        ttk.Label(sim,text='Focused on your gear, bags and farming targets.',style='CardMuted.TLabel').pack(anchor='w',pady=(10,0))
        update=ttk.Frame(frame,style='Card.TFrame',padding=14);update.pack(fill='x',pady=(0,10))
        self.engine_status=tk.StringVar(value='Ret model '+ENGINE_VERSION)
        ttk.Label(update,textvariable=self.engine_status,style='Section.TLabel').pack(anchor='w')
        self.update_note=tk.StringVar(value='Checking for updates...')
        ttk.Label(update,textvariable=self.update_note,style='Card.TLabel',wraplength=600).pack(anchor='w',fill='x',pady=(6,5))
        self.checked_label=tk.StringVar(value='Checks automatically. You choose when to install.')
        ttk.Label(update,textvariable=self.checked_label,style='CardMuted.TLabel').pack(anchor='w',pady=(0,9))
        line=ttk.Frame(update,style='Card.TFrame');line.pack(fill='x')
        self.update_button=ttk.Button(line,text='Install update',style='Accent.TButton',command=self.trigger_update)
        self.check_button=ttk.Button(line,text='Check now',command=self.check_updates);self.check_button.pack(side='left')
        self.notes_button=ttk.Button(line,text='Release notes',command=self.open_release_notes);self.notes_button.pack(side='left',padx=8)
        self.auto_updates=tk.BooleanVar(value=self.settings.get('check_updates_automatically',True))
        self.install_updates=tk.BooleanVar(value=self.settings.get('auto_install_updates',False))
        self.startup=tk.BooleanVar(value=self.settings.get('start_with_windows',True))
        self.watch=tk.BooleanVar(value=self.settings.get('watch_requests',True));self.full=tk.BooleanVar(value=False)
        self.path=tk.StringVar(value=self.settings.get('root',''))
        if not self.path.get():
            for guess in ('D:/World of Warcraft/_forever_','C:/World of Warcraft/_forever_','C:/Program Files (x86)/World of Warcraft/_forever_'):
                if (Path(guess)/'Interface/AddOns').is_dir():self.path.set(guess);break
        self.settings_window=tk.Toplevel(self.window);self.settings_window.withdraw();self.settings_window.title('GuildSim Ret - Settings');self.settings_window.geometry('700x440');self.settings_window.minsize(660,430)
        self.settings_window.protocol('WM_DELETE_WINDOW',self.toggle_settings)
        self.settings_frame=ttk.Frame(self.settings_window,style='Card.TFrame',padding=16);self.settings_frame.pack(fill='both',expand=True);self.settings_open=False
        ttk.Label(self.settings_frame,text='Setup and options',style='Section.TLabel').pack(anchor='w',pady=(0,8))
        line=ttk.Frame(self.settings_frame,style='Card.TFrame');line.pack(fill='x')
        ttk.Entry(line,textvariable=self.path).pack(side='left',fill='x',expand=True)
        ttk.Button(line,text='Browse...',command=self.browse).pack(side='left',padx=(8,0))
        ttk.Button(self.settings_frame,text='Install / repair addon',command=self.install).pack(anchor='w',pady=8)
        ttk.Checkbutton(self.settings_frame,style='Card.TCheckbutton',text='Check for Ret and GuildSim updates automatically',variable=self.auto_updates,command=self.persist_options).pack(anchor='w')
        ttk.Checkbutton(self.settings_frame,style='Card.TCheckbutton',text='Install tested GuildSim updates automatically',variable=self.install_updates,command=self.persist_options).pack(anchor='w')
        ttk.Checkbutton(self.settings_frame,style='Card.TCheckbutton',text='Start helper with Windows',variable=self.startup,command=self.persist_options).pack(anchor='w')
        ttk.Checkbutton(self.settings_frame,style='Card.TCheckbutton',text='Watch for Update sims requests from WoW',variable=self.watch,command=self.persist_options).pack(anchor='w')
        ttk.Checkbutton(self.settings_frame,style='Card.TCheckbutton',text='Full phase-1 catalog for the next run (slower)',variable=self.full).pack(anchor='w',pady=(4,8))
        line=ttk.Frame(self.settings_frame,style='Card.TFrame');line.pack(fill='x')
        ttk.Button(line,text='Data and history',command=lambda:os.startfile(STATE)).pack(side='left')
        ttk.Button(line,text='Import personal setup',command=self.migrate).pack(side='left',padx=8)
        ttk.Button(line,text='Guild review',command=self.open_guild_review).pack(side='left')
        ttk.Button(self.settings_frame,text='Quit helper',command=self.quit).pack(anchor='w',pady=(9,0))
        ttk.Label(self.settings_frame,text='GuildSim works on its own. GearMatic integration is optional when installed.',style='CardMuted.TLabel',wraplength=600).pack(anchor='w',pady=(8,0))
        self.window.protocol('WM_DELETE_WINDOW',self.close)
        try:verify_bundle();self.refresh()
        except Exception as exc:self.status.set(display_text(str(exc)))
        if not self.path.get():self.toggle_settings()
        self.window.after(500,self.poll)


    def open_guild_review(self):
        try:
            from guild_review import write_dashboard
            path=write_dashboard(game_root(self.path.get()),STATE,read_json(self.base/'items.json',{}) if hasattr(self,'base') else read_json(BASE/'items.json',{}))
            os.startfile(path)
        except Exception as e:self.msg.showerror('Guild review',str(e))

    def auto_setup(self):
        candidates=[p for p in ('D:/World of Warcraft/_forever_','C:/World of Warcraft/_forever_','C:/Program Files (x86)/World of Warcraft/_forever_') if (Path(p)/'Interface/AddOns').is_dir()]
        if len(candidates)!=1:
            self.status.set('Select your WoW Forever folder, then click Install. This is only needed once.');return
        self.path.set(candidates[0])
        if game_running() and reload_blocker(candidates[0]):
            self.pending_install=True;self.status.set('First installation needs WoW closed once. Future routine updates only need /reload.');return
        self.install()

    def browse(self):
        value=self.dialog.askdirectory(title='Choose _forever_ folder')
        if value:self.path.set(value);self.refresh()
    def install(self):
        if self.busy:self.status.set('Wait for comparisons to finish before repairing the addon.');return
        try:
            self.status.set(install(self.path.get()));self.persist();self.refresh();self.persist_options()
            if (Path(self.path.get())/'Interface/AddOns/RetSimBridge').exists():
                self.status.set('GuildSim installed alongside RetSimBridge. Import your personal setup before switching; the existing helper remains active.')
        except Exception as e:self.msg.showerror('Install',str(e))
    def persist_options(self):
        self.settings.update(auto_updates=False,check_updates_automatically=self.auto_updates.get(),auto_install_updates=self.install_updates.get(),start_with_windows=self.startup.get(),watch_requests=self.watch.get())
        save(STATE/'settings.json',self.settings)
        import updates
        if (STATE/'GuildSim Launcher.exe').exists():updates.startup(self.startup.get())
        self.refresh_update_ui()

    def migrate(self):
        try:
            if game_running():raise ValueError('Close WoW before importing saved addon settings. Your existing helper can remain running.')
            self.refresh();index=self.combo.current()
            if index<0:raise ValueError('Choose the Ret character to migrate first.')
            entry=self.entries[index]
            if profile_for(entry['character'])!='ret':raise ValueError('Personal Ret migration applies to Paladins.')
            source=self.dialog.askdirectory(title='Choose the existing Ret helper folder (config.json and output)')
            if source:
                from ret_runtime import migrate_personal
                migrate_personal(source,entry,{'root':self.path.get()})
                self.settings['migration_source']=source;save(STATE/'settings.json',self.settings)
                self.status.set('Personal state copied. GuildSim will validate new results, then switch only when WoW is closed and the original helper has finished.')
                self.start(entry)
        except Exception as e:self.msg.showerror('Import personal setup',str(e))
    def persist(self):
        self.settings['root']=str(game_root(self.path.get()));save(STATE/'settings.json',self.settings)
    def refresh(self):
        try:
            self.entries=discover(self.path.get());values=[]
            for entry in self.entries:
                char=entry['character'];values.append(char.get('name','Paladin')+' | '+char.get('race','')+' Retribution')
            previous=self.char.get();self.combo['values']=values
            if previous in values:self.combo.current(values.index(previous))
            elif values:self.combo.current(0)
            if not values:self.status.set('No saved Paladin yet. In WoW: /guildsim > Update sims > /reload.')
        except Exception as exc:self.status.set(display_text(str(exc)))

    def start(self, entry=None, full_catalog=False):
        if self.busy:return
        try:
            self.persist();verify_bundle()
            if entry is None:
                self.refresh();idx=self.combo.current()
                if idx<0:raise ValueError('Capture a supported character first.')
                entry=self.entries[idx]
            profile_for(entry['character'])
            from ret_runtime import RetRunner
            self.runner=RetRunner()
            self.busy=True;self.job_ok=False;self.sync_controls();full=self.full.get() or full_catalog;self.full.set(False);settings=dict(self.settings)
            self.last_job=(entry,full)
            def work():
                try:
                    self.runner.run(entry,settings,self.events.put,full);self.job_ok=True
                except Exception as e:self.events.put(str(e))
                finally:self.events.put(None)
            threading.Thread(target=work,daemon=True).start()
        except Exception as e:self.msg.showerror('Comparisons',str(e))
    def pause(self):
        if self.runner:self.runner.stop.set();self.status.set('Pausing safely; completed batches are kept.')
    def close(self):
        self.settings_window.withdraw();self.settings_open=False
        self.window.withdraw()
    def quit(self):
        if self.busy:self.pause();self.status.set('Pausing safely. Click Quit helper again when paused.');return
        self.window.destroy()
    def poll(self):
        import updates
        updates.finish_launcher_update(STATE)
        if not self.pending_update:
            try:
                marker=STATE/'pending-update.json';stamp=marker.stat().st_mtime_ns if marker.exists() else None
                if stamp!=self.last_pending_stamp:
                    self.last_pending_stamp=stamp;target=updates.pending_target()
                    if target:self.events.put(('update',str(target)))
            except Exception as exc:self.update_note.set('Staged update needs attention: '+display_text(str(exc)))
        while not self.events.empty():
            message=self.events.get()
            if message is None:
                self.busy=False;self.sync_controls()
                if self.settings.get('auto_full_catalog',False) and self.job_ok and self.last_job and not self.last_job[1] and not self.runner.stop.is_set():self.catalog_due=(time.time()+120,self.last_job[0])
            elif isinstance(message,tuple):
                kind,data=message
                if kind=='progress':
                    total=data.get('total');done=data.get('completed')
                    if isinstance(total,(int,float)) and total>0 and isinstance(done,(int,float)):
                        self.progress.stop();self.progress.configure(mode='determinate',maximum=total,value=min(done,total))
                    else:
                        if str(self.progress['mode'])!='indeterminate':self.progress.configure(mode='indeterminate');self.progress.start(40)
                elif kind=='update':
                    self.pending_update=Path(data);self.downloading_update=False;self.install_requested=updates.update_approved(self.pending_update.name);self.refresh_update_ui()
                elif kind=='engine':self.engine_info=data;self.refresh_update_ui()
                elif kind=='offer':
                    if data:self.app_offer=data
                    self.refresh_update_ui()
                elif kind=='update_error':
                    self.downloading_update=False;self.install_requested=False;self.update_error=display_text(str(data));self.refresh_update_ui()
                elif kind=='check_done':
                    self.checking_update=False;self.refresh_update_ui();self.notify_available_update()
            else:self.status.set(display_text(str(message)))
        show=STATE/'show.request'
        if show.exists():show.unlink();self.window.deiconify();self.window.lift()
        if self.pending_install and not self.busy and (not game_running() or not reload_blocker(self.path.get())):self.pending_install=False;self.install()
        if self.rollback_required and not self.busy and self.settings.get('root') and not updates.activation_blocker(BASE,self.settings['root']):
            try:updates.restore_after_rollback(BASE,STATE,self.settings['root']);self.rollback_required=False
            except Exception as exc:self.status.set('Update recovery needs attention: '+display_text(str(exc)))
        if self.settings.get('auto_install_updates',False) and not self.update_error and not self.install_requested and not self.downloading_update and (self.pending_update or self.app_offer):
            self.trigger_update()
        if self.pending_update and self.install_requested and not self.busy and not self.downloading_update:
            blocker=updates.activation_blocker(self.pending_update,self.settings.get('root'))
            if blocker:self.update_note.set('Update queued. '+blocker)
            else:
                updates.launch_activation(self.pending_update,self.settings.get('root'),os.getpid());self.window.destroy();return
        if self.job_ok and not self.busy and self.settings.get('migration_source'):
            try:
                from ret_runtime import finish_migration
                finished,message=finish_migration(self.settings['migration_source'],self.path.get());self.status.set(display_text(message))
                if finished:self.settings.pop('migration_source');save(STATE/'settings.json',self.settings)
            except Exception as exc:self.status.set('Migration needs attention: '+display_text(str(exc)))
        if self.watch.get() and not self.busy and not (self.pending_update and self.install_requested):
            try:
                for entry in discover(self.path.get()):
                    request=sv_request(entry);stamp=request.get('requestedAt',0);key=(entry['account'],entry['character']['id'])
                    if stamp>self.seen.get(key,0):
                        self.seen[key]=stamp
                        if stamp>time.time()-86400:self.start(entry);break
            except (ValueError,OSError,KeyError,IndexError,TypeError):pass
        if not self.busy and self.catalog_due and time.time()>=self.catalog_due[0]:
            _,entry=self.catalog_due;self.catalog_due=None;self.start(entry,True)
        if self.auto_updates.get() and time.time()-self.last_update_check>3600:self.check_updates(False)
        self.window.after(1500,self.poll)

    def check_updates(self,manual=True):
        if self.checking_update or self.downloading_update:return
        self.last_update_check=time.time();self.update_error=None;self.checking_update=True;self.refresh_update_ui()
        def work():
            try:
                import updates
                self.events.put(('engine',updates.upstream_release(force=True)))
                self.events.put(('offer',updates.release_offer()))
            except Exception as exc:self.events.put(('update_error',str(exc)))
            finally:self.events.put(('check_done',time.time()))
        threading.Thread(target=work,daemon=True).start()


    def toggle_settings(self):
        self.settings_open=not self.settings_open
        if self.settings_open:self.settings_window.deiconify();self.settings_window.lift()
        else:self.settings_window.withdraw()

    def sync_controls(self):
        self.run_button.configure(state='disabled' if self.busy else 'normal')
        self.pause_button.configure(state='normal' if self.busy else 'disabled')
        if not self.busy:
            self.progress.stop();self.progress.configure(mode='determinate',maximum=100,value=100 if self.job_ok else 0)

    def refresh_update_ui(self):
        self.engine_status.set('Ret model '+self.engine_info.get('installed',ENGINE_VERSION))
        checked=self.engine_info.get('checkedAt')
        self.checked_label.set(('Last checked '+time.strftime('%b %d, %I:%M %p',time.localtime(checked))+'  |  ' if checked else '')+('Auto-check hourly' if self.auto_updates.get() else 'Auto-check off')+(' | Auto-install on' if self.settings.get('auto_install_updates',False) else ''))
        self.check_button.configure(state='disabled' if self.checking_update or self.downloading_update else 'normal')
        available=bool(self.pending_update or self.app_offer)
        if available:
            self.update_button.pack(side='left',before=self.check_button,padx=(0,8))
            self.update_button.configure(text='Update queued' if self.install_requested else 'Install update',state='disabled' if self.install_requested or self.downloading_update else 'normal')
        else:self.update_button.pack_forget()
        if self.downloading_update:self.update_note.set('Downloading and verifying your update...')
        elif self.pending_update and self.install_requested:self.update_note.set('Update queued. It installs after comparisons finish; then use /reload in WoW.')
        elif self.pending_update:self.update_note.set('Update '+self.pending_update.name+' is downloaded. Select Install update when ready.')
        elif self.update_error:self.update_note.set('Update check or download failed. '+self.update_error)
        elif self.app_offer:
            data=self.app_offer['metadata'];model=data.get('engineVersion')
            self.update_note.set(('Ret '+model+' / ' if model else '')+'GuildSim '+data['version']+(' is ready for automatic installation.' if self.settings.get('auto_install_updates',False) else ' is ready. You choose when to install.'))
        elif self.checking_update:self.update_note.set('Checking the latest Ret model and GuildSim release...')
        elif self.engine_info.get('status')=='unavailable':self.update_note.set('Update check unavailable. Your installed model is ready to use; we will retry.')
        elif self.engine_info.get('newer'):self.update_note.set('WoWSims '+self.engine_info['latest']+' is out. A compatible GuildSim package is not ready yet.')
        elif self.engine_info.get('mergedNewer'):self.update_note.set('WoWSims has new merged changes. A tested GuildSim package is being prepared; your installed model remains active.')
        elif self.engine_info.get('status')=='ok':
            last=read_json(STATE/'last-update.json',{})
            self.update_note.set('Up to date. Installed '+VERSION+'; use /reload in WoW.' if last.get('version')==VERSION and last.get('reloadRequired') else ('Up to date. Tested updates install automatically when comparisons are idle.' if self.settings.get('auto_install_updates',False) else 'Up to date. Updates wait for you to select Install update.'))
        else:self.update_note.set('Checking for updates...')

    def notify_available_update(self):
        import updates
        if self.app_offer:
            version=self.app_offer['metadata']['version'];kind='suite';body='GuildSim '+version+(' is ready and will install automatically when comparisons finish.' if self.settings.get('auto_install_updates',False) else ' is ready. Open GuildSim and select Install update.')
        elif self.engine_info.get('status')=='ok' and self.engine_info.get('newer'):
            version=self.engine_info['latest'];kind='engine';body='Ret model '+version+' is out. Open GuildSim for package availability and release notes.'
        elif self.engine_info.get('status')=='ok' and self.engine_info.get('mergedNewer'):
            version=self.engine_info['mergedCommit'];kind='engine-merged';body='WoWSims has new merged changes. GuildSim will install a tested signed package when available.'
        else:return
        if updates.notification_needed(kind,version):
            from notifications import desktop_notice
            desktop_notice(self.window,'GuildSim update available',body)

    def open_release_notes(self):
        import webbrowser
        url='https://github.com/bryan970/guildsim/releases/latest'
        if not self.app_offer and self.engine_info.get('newer'):url=self.engine_info['url']
        elif not self.app_offer and self.engine_info.get('mergedNewer'):url=self.engine_info['mergedUrl']
        webbrowser.open(url)

    def trigger_update(self):
        import updates
        if self.downloading_update or self.install_requested:return
        if self.pending_update:
            updates.approve_update(self.pending_update.name);self.install_requested=True;self.refresh_update_ui();return
        if not self.app_offer:return
        offer=self.app_offer;self.update_error=None;updates.approve_update(offer['metadata']['version']);self.install_requested=True;self.downloading_update=True;self.refresh_update_ui()
        def work():
            try:
                target=updates.stage(offer['metadata'],offer['raw'],offer['signature'],BASE,STATE)
                self.events.put(('update',str(target)))
            except Exception as exc:self.events.put(('update_error',str(exc)))
        threading.Thread(target=work,daemon=True).start()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--diagnose',action='store_true');parser.add_argument('--report');parser.add_argument('--install');parser.add_argument('--simulate');parser.add_argument('--output');parser.add_argument('--self-test',action='store_true');parser.add_argument('--gui-smoke',action='store_true');parser.add_argument('--ret-task');parser.add_argument('--full-catalog',action='store_true');parser.add_argument('--background',action='store_true');parser.add_argument('--health-file');parser.add_argument('--activate-update');parser.add_argument('--parent-pid',type=int);parser.add_argument('--game-root');parser.add_argument('--first-run',action='store_true')
    args=parser.parse_args()
    if args.ret_task:
        from ret_runtime import execute_task
        return execute_task(args.ret_task,args.full_catalog)
    if args.activate_update:
        import updates
        return updates.activate(args.activate_update,args.parent_pid,args.game_root)
    if args.diagnose or args.self_test:
        data=diagnose()
        if args.self_test:
            preset=read_json(BASE/'defaults.json')
            checks=[]
            for profile,key,cls in [('ret','ret','Paladin')]:
                player=preset[key]['player'] if key=='ret' else preset[key]
                for race in data['races'][cls]:
                    char={'flavor':'forever','class':cls,'race':race,'name':'Public preset smoke test','level':60,'talents':player['talentsString'],'gear':player['equipment']}
                    result=native({'profile':profile,'character':char,'iterations':20,'duration':30,'candidates':[]},BASE)
                    if result['baseline'].get('error'):raise ValueError(result['baseline']['error'])
                    if profile=='ret' and result['baseline'].get('dps',0)<=0:raise ValueError('No native DPS')
                    checks.append({'profile':profile,'race':race,'passed':True})
            data['nativeSmokeTests']=checks
            portable=[]
            with tempfile.TemporaryDirectory(prefix='guildsim-ret-check-') as tmp:
                tmp=Path(tmp);player=preset['ret']['player']
                for race in data['races']['Paladin']:
                    char={'flavor':'forever','class':'paladin','race':race,'name':'Public Ret smoke test','level':60,'talents':player['talentsString'],'gear':player['equipment']}
                    save(tmp/'character.json',char)
                    command=[str(BASE/'ret-engine/retlocal.exe'),'--root',str(BASE/'ret-engine/vendor/forever-master'),'--character',str(tmp/'character.json'),'--scenario',str(BASE/'ret-engine/scenario.json'),'--mode','current','--iterations','20','--no-weights','--out',str(tmp/'result.json')]
                    result=subprocess.run(command,capture_output=True,timeout=60,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    if result.returncode:raise ValueError('Portable Ret engine failed for '+race)
                    native_result=read_json(tmp/'result.json')
                    if native_result['baseline']['raidMetrics']['dps']['avg']<=0 or native_result['export']['race']!=race:raise ValueError('Portable Ret result failed validation')
                    portable.append({'race':race,'passed':True})
            data['portableRetEngine']=portable
        if args.gui_smoke:
            # Construct the actual setup screen without mapping a visible window,
            # running the watcher, installing anything, or saving user settings.
            app=App();app.window.withdraw();app.window.update_idletasks()
            data['guiRuntime']={'tcl':app.window.tk.call('info','patchlevel'),'tk':app.window.tk.call('package','require','Tk'),'setupScreen':'constructed'}
            app.window.destroy()
        if args.report:save(args.report,data)
        elif sys.stdout:print(json.dumps(data,indent=2))
        return
    if args.install:
        message=install(args.install)
        if args.report:save(args.report,{'result':message})
        return
    if args.simulate:
        result=native(read_json(args.simulate));save(args.output or 'result.json',result);return
    verify_bundle()
    STATE.mkdir(parents=True,exist_ok=True)
    # Session-local kernel lock; beta cannot start two helpers writing the same addon.
    handle=None
    if os.name=='nt':
        ctypes.windll.kernel32.CreateMutexW.restype=ctypes.c_void_p
        handle=ctypes.windll.kernel32.CreateMutexW(None,False,'Local\\GuildSimBetaHelper')
        if ctypes.windll.kernel32.GetLastError()==183:
            atomic(STATE/'show.request',str(time.time()))
            if args.health_file:save(args.health_file,{'version':VERSION,'ready':True,'alreadyRunning':True})
            return
    try:
        app=App()
        app.settings['auto_updates']=False
        app.settings.setdefault('check_updates_automatically',True)
        save(STATE/'settings.json',app.settings)
        if args.background:app.window.withdraw()
        if args.health_file:save(args.health_file,{'version':VERSION,'ready':True})
        if args.first_run:app.window.after(500,app.auto_setup)
        app.window.mainloop()
    finally:
        if handle:ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(handle))

if __name__=='__main__':
    try:main()
    except Exception as exc:
        if '--report' in sys.argv:
            try:save(sys.argv[sys.argv.index('--report')+1],{'error':str(exc)})
            except Exception:pass
        elif not any(flag in sys.argv for flag in ('--ret-task','--activate-update','--diagnose','--self-test','--install')) and os.name=='nt':ctypes.windll.user32.MessageBoxW(None,str(exc),'GuildSim Beta',16)
        if sys.stderr:print(str(exc),file=sys.stderr)
        sys.exit(1)
