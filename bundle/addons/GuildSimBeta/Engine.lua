local _, ns = ...
ns.engineCommit = "f93a49063371fca6ffd103c916e86085a5de4e9d"
ns.engineVersion = "v1.0.145"
local fishingIDs={[6256]=true,[6365]=true,[6366]=true,[6367]=true,[12225]=true,[19022]=true,[19969]=true,[19970]=true,[19972]=true,[19979]=true,[259846]=true,[276203]=true,[276272]=true,[276273]=true}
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

