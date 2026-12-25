"""Profession gear never enters combat candidates, regardless of combat stats."""
import re

FISHING_IDS=frozenset({6256,6365,6366,6367,12225,19022,19969,19970,19972,19979,259846,276203,276272,276273})
FISHING_REASON='Fishing equipment is excluded from combat simulations'

def is_fishing_gear(item):
    if not item:return False
    try:ident=int(item.get('id',0))
    except (TypeError,ValueError):ident=0
    name=str(item.get('name','')).lower();icon=str(item.get('icon','')).lower()
    return (ident in FISHING_IDS or bool(re.search(r"\b(?:fishing|angler|anglin)\b",name))
            or 'fishingpole' in icon or icon=='trade_fishing'
            or item.get('itemClass')==2 and item.get('itemSubclass')==20)

def addon_policy():
    ids=','.join('['+str(i)+']=true' for i in sorted(FISHING_IDS))
    return """local fishingIDs={"""+ids+"""}
function ns.IsFishingGear(link,name)
    local text=tostring(link or "")
    local id=tonumber(text:match("item:(%d+)")) or tonumber(link)
    if fishingIDs[id] then return true end
    local info=(C_Item and C_Item.GetItemInfoInstant) or GetItemInfoInstant
    if info then
        local _,_,_,_,icon,class,subclass=info(tonumber(link) or link)
        if class==2 and subclass==20 then return true end
        if type(icon)=="string" and (icon:lower():find("fishingpole",1,true) or icon:lower()=="trade_fishing") then return true end
    end
    local getInfo=(C_Item and C_Item.GetItemInfo) or GetItemInfo
    name=name or (getInfo and getInfo(tonumber(link) or link))
    name=tostring(name or ""):lower()
    return name:find("%f[%a]fishing%f[%A]")~=nil or name:find("%f[%a]angler%f[%A]")~=nil or name:find("%f[%a]anglin%f[%A]")~=nil
end
"""


RET_STATS=frozenset({0,1,3,5,9,13,14,17,18,19,20,21,30,31,37})

def qualified_item_level(item, minimum=60, retained_ids=()):
    if is_fishing_gear(item):return False
    if item.get('id') in retained_ids:return True
    level=item.get('scalingOptions',{}).get('0',{}).get('ilvl')
    return level is None or level>=minimum

def legal_equipment(equipment,db):
    equipped=[db.get(spec.get('id'),{}) for spec in equipment['items'] if spec and spec.get('id')]
    for item in equipped:
        if item.get('unique') and sum(other.get('id')==item['id'] for other in equipped)>1:return False
        category=item.get('limitCategory')
        quantity=item.get('limitQuantity') or item.get('limitCategoryLimit') or 1
        if category and sum(other.get('limitCategory')==category for other in equipped)>quantity:return False
    return True

def viable_ret(item,suffix=0,suffixes=None):
    """Exclude only gear with no represented Ret damage/mana benefit.

    Unknown effects, sets and relics stay eligible rather than guessing their value.
    This is a candidate filter, never an EP ranking or a minimum item-level cutoff.
    """
    if is_fishing_gear(item):return False
    if item.get('type') in (12,14) or item.get('setName') or item.get('setId'):return True
    if item.get('itemEffects') or item.get('procRate'):return True
    scales=item.get('scalingOptions',{})
    for scale in scales.values():
        stats=scale.get('stats',{})
        if any(float(stats.get(str(k),stats.get(k,0)) or 0)>0 for k in RET_STATS):return True
        if scale.get('mobTypeStats'):return True
        if scale.get('weaponDamageMax',0)>0:return True
    row=(suffixes or {}).get(int(suffix),{})
    values=row.get('unitStats',row).get('stats',[])
    if any(v>0 for k,v in enumerate(values) if k in RET_STATS):return True
    # Missing stats are unknown, not evidence that an effect item is useless.
    return not scales
