"""Compare complete no-tier and Justice targets with the captured character."""
import copy
import json
from pathlib import Path
import time

from guild_runtime import runtime_root, usable_faction
import run
import bulk_bridge
import sim_progress
from build_prebis import database
from gear_policy import is_fishing_gear, legal_equipment
from weapon_sims import full_gear, contexts, lua_value

BASE = runtime_root()
POLICY = 'whole-sets-equipped-slot-enchants-v1'
SLOTS = ['Head','Neck','Shoulders','Back','Chest','Wrists','Hands','Waist','Legs','Feet',
         'Ring 1','Ring 2','Trinket 1','Trinket 2','Two-hand','Off-hand','Relic']
PROFESSIONS = {'Alchemy':1,'Blacksmithing':2,'Enchanting':3,'Engineering':4,'Leatherworking':8,'Mining':9,'Tailoring':11}


def build_sets(presets, character, db):
    current = full_gear(character['gear'])
    known = {PROFESSIONS.get(p['name']) for p in character.get('professions', [])}
    sets = {}
    for preset in presets['sets']:
        gear = full_gear(preset['equipment'])
        justice = 0
        for slot, spec in enumerate(gear['items']):
            if not spec.get('id'):
                if slot != 15:
                    raise ValueError('Target has an empty '+SLOTS[slot]+' slot')
                continue
            item = db.get(spec['id'])
            if not item or is_fishing_gear(item):
                raise ValueError('Target contains missing or fishing gear')
            if item.get('classAllowlist') and 2 not in item['classAllowlist']:
                raise ValueError('Target contains gear unusable by a Paladin')
            if item.get('reqLvl',0)>60 or not usable_faction(item.get('factionRestriction',0)):
                raise ValueError('Target contains unavailable character requirements')
            if item.get('requiredProfession') and item['requiredProfession'] not in known:
                raise ValueError('Target requires a profession this character does not have')
            expected = slot+1 if slot<10 else 11 if slot<12 else 12 if slot<14 else 13 if slot<16 else 14
            if item.get('type') != expected or slot==14 and item.get('handType')!=4:
                raise ValueError('Target contains gear in an incompatible slot')
            if preset['key']=='ultra' and (item.get('setId') or item.get('setName')):
                raise ValueError('No-tier target contains a set piece')
            justice += 'justice' in item.get('setName','').lower()
            spec['enchant'] = int(current['items'][slot].get('enchant',0))
        if not legal_equipment(gear, db):
            raise ValueError('Target violates unique-equipped limits')
        if justice != preset['expectedTierPieces']:
            raise ValueError('Target tier-piece count does not match its label')
        sets[preset['key']] = dict(preset, equipment=gear, tierPieces=justice)
    if set(sets) != {'tier','ultra'}:
        raise ValueError('Both complete target sets are required')
    return sets


def verdict(delta, error, partial=False):
    if partial:
        return 'partial'
    if abs(delta) <= error:
        return 'tie'
    return 'higher' if delta > 0 else 'lower'


def refresh(config):
    record, character = run.latest(config)
    presets = json.loads((BASE/'ultra-bis-presets.json').read_text(encoding='utf-8'))
    provenance = json.loads((BASE/'provenance.json').read_text(encoding='utf-8'))
    payload = dict(guid=character['id'], sourceExport=record['data'], generated=int(time.time()),
                   engineCommit=provenance['upstream_commit'], policy=POLICY, complete=False,
                   source=presets['source'], sourceDate=presets['sourceDate'], guideEngine=presets['guideEngine'],
                   scope=presets['scope'], sets={}, assumptions='Your race, talents, raid support and consumables. Equal equipped-slot enchants. Each target uses its own trinket pair.')
    db = database()
    try:
        sets = build_sets(presets,character,db)
    except ValueError as error:
        payload['error'] = str(error)
    else:
        scenario = json.loads((BASE/'scenario.json').read_text(encoding='utf-8'))
        sc = contexts(character,scenario)[0][1]
        sc['target_gear'] = sets['tier']['equipment']
        jobs = [dict(label='current',equipment=full_gear(character['gear']))]
        jobs += [dict(label=key,equipment=value['equipment']) for key,value in sets.items()]
        cfg = dict(config,bulk_stage_label='Ultra-BiS complete sets')
        cfg.pop('_catalog_reference',None)
        def check_capture():
            _,latest = run.latest(config)
            if run.model_identity(latest,'current') != run.model_identity(character,'current'):
                raise ValueError('Combat setup changed during complete-set comparison')
        sim_progress.update('Ultra-BiS complete sets','Comparing your kit, five-piece Justice and the zero-tier target')
        rows = bulk_bridge.refine(cfg,character,sc,jobs,BASE/'output/ultra-bis',check_capture)
        check_capture()
        from effect_coverage import catalog_metadata
        from browser_data import metadata
        coverage = catalog_metadata(db)
        display = metadata(db,BASE,True)
        relevant = {s['id'] for p in sets.values() for s in p['equipment']['items'] if s.get('id')}
        missing = {i:coverage['missingItemEffects'][i] for i in relevant if i in coverage['missingItemEffects']}
        provisional = [i for i in relevant if db[i].get('procRate') and db[i]['procRate'].get('status')!=1]
        payload.update(complete=True,iterations=min(r['iterations'] for r in rows.values()),
                       currentDps=rows['current']['dps'],missingEffects=missing,provisionalRates=provisional)
        for key,preset in sets.items():
            result = rows[key]
            gear_rows = []
            for slot,spec in enumerate(preset['equipment']['items']):
                if not spec.get('id'):continue
                item = db[spec['id']];meta = display.get(item['id'])
                gear_rows.append(dict(slot=SLOTS[slot],id=item['id'],name=item['name'],enchant=spec.get('enchant',0),
                    icon=item.get('icon',''),quality=item.get('quality',1),source=meta[4] if meta else 'Acquisition source unverified',
                    availability=meta[8] if meta else 'unverified'))
            payload['sets'][key] = dict(label=preset['label'],dps=result['dps'],tierPieces=preset['tierPieces'],
                iterations=result['iterations'],rows=gear_rows,guideDps=preset['guideDps'])
        delta = rows['ultra']['dps']-rows['tier']['dps']
        error = rows['ultra']['pairedError95']
        payload.update(deltaVsTier=delta,pairedError95=error,
                       verdict=verdict(delta,error,bool(missing or provisional)))
    run.atomic(BASE/'output/ultra-bis.json',json.dumps(payload,indent=2))
    run.atomic(BASE/'addon/UltraBisResults.lua','local _,ns=...\nns.ultraBis='+lua_value(payload)+'\n')
    return payload
