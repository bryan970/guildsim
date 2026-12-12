from gear_policy import is_fishing_gear, FISHING_REASON
from guild_runtime import runtime_root, usable_faction
"""Compact item presentation metadata; no score or DPS estimates."""
import json
from pathlib import Path


def suffix_names(root):
    path=Path(root)/'vendor/forever-master/assets/database/db.json'
    data=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    return {row['id']:row.get('name','') for row in data.get('randomSuffixes',[])}


RAID_OPEN = 1796857200  # December 9, 2026, 23:00 UTC; Blizzard's global opening.
RAID_CRAFTS = {273908,273909,273910,273911,279247,279248,279260,279263,279264,279265}
LIVE_RAIDS = {2159,16597,16871}
LIVE_DUNGEONS = {1581,1583,1584,2017,2057,2557,719,717,718,722,796,1337,1477,2100,16554,16611}


def availability(item,verified,now=None):
    import time
    now=time.time() if now is None else now
    if item['id'] in RAID_CRAFTS:
        if now < RAID_OPEN:
            return 'upcoming','Raid-material gated; raids open Dec 9, 6 PM Eastern. Recipe acquisition unverified.'
        return 'unverified','Raids are open; verify recipe and raid-material access before farming.'
    if item['id'] in verified:
        return 'available','Recorded non-raid acquisition route; verify current vendor/recipe requirements.'
    if now >= RAID_OPEN and any(s.get('drop',{}).get('zoneId') in LIVE_RAIDS for s in item.get('sources',[])):
        return 'available','Reported in a current raid loot table; source tables are still being expanded.'
    if item.get('phase',1)==1:
        for source in item.get('sources',[]):
            if source.get('drop',{}).get('zoneId') in LIVE_DUNGEONS:
                return 'available','Listed in a live dungeon loot table; individual drop records may be incomplete.'
    return 'unverified','Database presence or legacy phase alone does not verify live availability.'


def metadata(db,root,include_future=False):
    path=Path(root)/'vendor/forever-master/assets/database/db.json'
    data=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    zones={row['id']:row['name'] for row in data.get('zones',[])}
    npcs={row['id']:row['name'] for row in data.get('npcs',[])}
    professions={1:'Alchemy',2:'Blacksmithing',3:'Enchanting',4:'Engineering',7:'Jewelcrafting',8:'Leatherworking',11:'Tailoring'}
    overrides=Path(root)/'source-overrides.json'
    verified={int(i) for i in json.loads(overrides.read_text(encoding='utf-8')).get('verified_routes',{})} if overrides.exists() else set()
    rows={}
    routes=Path(root)/'raid-loot-sources.json'
    raid_sources=json.loads(routes.read_text(encoding='utf-8')).get('items',{}) if routes.exists() else {}
    for item_id,item in db.items():
        if not item.get('sources') and str(item_id) in raid_sources:
            item=dict(item,sources=[{'drop':raid_sources[str(item_id)]}])
        if is_fishing_gear(item):continue
        if item.get('type') not in set(range(1,13))|{13,14}:continue
        if item.get('reqLvl',0)>60 or not usable_faction(item.get('factionRestriction',0)):continue
        if item.get('classAllowlist') and 2 not in item['classAllowlist']:continue
        if item.get('phase',1)>1 and not include_future and not any(s.get('drop',{}).get('zoneId') in LIVE_RAIDS for s in item.get('sources',[])):continue
        if item.get('type')==14 and item.get('rangedWeaponType')!=7:continue
        if item.get('type')==13 and (item.get('handType')!=4 or item.get('weaponType') not in (1,4,6,9)):continue
        group='Other';sources=[]
        for source in item.get('sources',[]):
            if 'quest' in source:
                row=source['quest']
                if not usable_faction(row.get('faction',0)):continue
                group='Quest';sources.append(row.get('name','Quest'))
            elif 'drop' in source:
                row=source['drop'];group='Drop'
                sources.append(' — '.join(filter(None,[npcs.get(row.get('npcId'),row.get('otherName','')),zones.get(row.get('zoneId'), '')])) or 'Drop; location unverified')
            elif 'crafted' in source:
                group='Crafted';sources.append(professions.get(source['crafted'].get('profession'),'Crafting'))
            elif 'soldBy' in source:
                row=source['soldBy'];group='Vendor'
                sources.append(' — '.join(filter(None,[row.get('npcName',npcs.get(row.get('npcId'),'')),zones.get(row.get('zoneId'),'')])) or 'Vendor')
        state,reason=availability(item,verified)
        rows[item_id]=[item.get('type'),item.get('quality',1),item.get('icon',''),group,
            '; '.join(dict.fromkeys(sources)) or 'Acquisition source unverified',item.get('reqLvl',0),item.get('setName',''),
            [s.get('id',0) if isinstance(s,dict) else s for s in item.get('randomSuffixOptions',[])] or [0],state,reason]
    return rows


def loot_catalog(db,root):
    rows=metadata(db,root,True)
    names={i:db[i]['name'] for i in rows}
    for ident in range(280925,280931):
        if ident not in db:
            names[ident]='Justice raid piece #'+str(ident)
            rows[ident]=[0,4,'','Raid','Hyjal Summit / Barrow Deeps: exact source unverified',60,'Justice Battlegear',[0],
                'upcoming','Stats unrevealed; no DPS ranking. Raid opening Dec 9, 6 PM Eastern.']
    return {'items':rows,'names':names,'raidOpensAt':RAID_OPEN,
            'sources':['https://worldofwarcraft.blizzard.com/en-us/news/24320506',
                       'https://www.wowhead.com/forever/item=274030/malleable-essence-of-nature',
                       'https://www.wowhead.com/forever/item=273910/justice-spaulders']}
