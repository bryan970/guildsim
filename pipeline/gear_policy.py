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
