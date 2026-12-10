"""Build public data only. Never copy account exports or personal config."""
import hashlib
from helper import VERSION, ENGINE_VERSION, ENGINE_COMMIT
from pipeline.gear_policy import addon_policy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).parent
ENGINE=HERE/'engine/upstream'
DEST=HERE/'bundle'

def run():
    (DEST/'addons/GuildSimBeta/Engine.lua').write_text('local _, ns = ...\nns.engineCommit = "'+ENGINE_COMMIT+'"\nns.engineVersion = "'+ENGINE_VERSION+'"\n'+addon_policy(),encoding='utf-8')
    profiles=json.loads((DEST/'profiles.json').read_text(encoding='utf-8'))
    profiles.update(engineVersion=ENGINE_VERSION,engineCommit=ENGINE_COMMIT)
    (DEST/'profiles.json').write_text(json.dumps(profiles,indent=2),encoding='utf-8')
    if not (DEST/'addons/WowSimsExporter').exists():
        exporter=os.environ.get('GUILDSIM_EXPORTER_SOURCE')
        if not exporter:raise ValueError('Provide the official exporter package through GUILDSIM_EXPORTER_SOURCE.')
        shutil.copytree(Path(exporter), DEST/'addons/WowSimsExporter',ignore=shutil.ignore_patterns('.git','.github','node_modules','__pycache__'))
    sys.path.insert(0,str(HERE/'pipeline'))
    spec=importlib.util.spec_from_file_location('coverage_source',HERE/'pipeline/effect_coverage.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    missing=module.gaps(ENGINE)
    public_database=DEST/'ret-engine/vendor/forever-master/assets/database'
    data=json.loads((public_database/'db.json').read_text(encoding='utf-8'))
    npcs={i['id']:i['name'] for i in data.get('npcs',[])};zones={i['id']:i['name'] for i in data.get('zones',[])}
    professions={1:'Alchemy',2:'Blacksmithing',3:'Enchanting',4:'Engineering',8:'Leatherworking',11:'Tailoring'}
    items={}
    keys=('id','name','icon','type','armorType','weaponType','handType','rangedWeaponType','quality','phase','reqLvl','factionRestriction','classAllowlist','requiredProfession','unique','limitCategory','setName','randomSuffixOptions','mobTypes','creatureFamilies')
    for item in data['items']:
        if item.get('type',0) not in range(1,15):continue
        sources=[]
        for source in item.get('sources',[]):
            for key,row in source.items():
                if key=='quest':sources.append(row.get('name','Quest'))
                elif key=='crafted':sources.append(professions.get(row.get('profession'),'Crafting'))
                elif key=='drop':sources.append(' â€” '.join(filter(None,[npcs.get(row.get('npcId'),row.get('otherName','')),zones.get(row.get('zoneId'),'')])) or 'Drop; source unverified')
                elif key=='soldBy':sources.append(' â€” '.join(filter(None,[row.get('npcName',npcs.get(row.get('npcId'),'')),zones.get(row.get('zoneId'),'')])) or 'Vendor')
        items[str(item['id'])]={k:item[k] for k in keys if k in item}
        items[str(item['id'])]['source']='; '.join(dict.fromkeys(sources)) or 'Acquisition source unverified'
        if item['id'] in missing:items[str(item['id'])]['missingEffects']=missing[item['id']]
    (DEST/'items.json').write_text(json.dumps(items,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    (DEST/'suffixes.json').write_text(json.dumps({r['id']:r['name'] for r in data.get('randomSuffixes',[])},ensure_ascii=False),encoding='utf-8')
    licenses=DEST/'licenses';licenses.mkdir(exist_ok=True)
    shutil.copy2(ENGINE/'LICENSE',licenses/'WoWSims-Forever-MIT.txt')
    shutil.copy2(DEST/'addons/WowSimsExporter/LICENSE',licenses/'WowSimsExporter-MIT.txt')
    python_license=Path(sys.base_prefix)/'LICENSE.txt'
    if python_license.exists():shutil.copy2(python_license,licenses/'Python.txt')
    import browser_data
    from weapon_sims import lua_value
    combined={}
    for name in ('db.json','leftover_db.json'):
        combined.update({i['id']:i for i in json.loads((public_database/name).read_text(encoding='utf-8'))['items']})
    catalog=browser_data.loot_catalog(combined,DEST/'ret-engine')
    engine_lua=DEST/'addons/GuildSimBeta/Engine.lua'
    with engine_lua.open('a',encoding='utf-8') as stream:
        stream.write('\nns.lootCatalog = '+lua_value(catalog)+'\n')
    print(f'Prepared {len(items)} public item records; no character exports copied.')

def manifest(base):
    files={p.relative_to(base).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in base.rglob('*') if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts and p.suffix!='.pyc'}
    addon=base/'addons/GuildSimBeta/GuildSim.lua'
    if addon.exists() and 'if p.version~=' in addon.read_text(encoding='utf-8') and ('p.version~="'+VERSION+'"') not in addon.read_text(encoding='utf-8'):
        raise ValueError('Addon result version does not match the helper release')
    (base/'manifest.json').write_text(json.dumps({'version':VERSION,'engineVersion':ENGINE_VERSION,'engineCommit':ENGINE_COMMIT,'files':files},indent=2),encoding='utf-8')

if __name__=='__main__':run();manifest(DEST)
