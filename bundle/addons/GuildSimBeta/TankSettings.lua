if select(2,UnitClass("player"))~="WARRIOR" then return end
local _,ns=...
local window
function ns.ShowTankSettings()
 if not window then
  window=CreateFrame("Frame","GuildSimTankSettings",UIParent,"BasicFrameTemplateWithInset");window:SetSize(420,345);window:SetPoint("CENTER");window.TitleText:SetText("Protection Warrior encounter")
  window.fields={}
  local fields={{"tankTargetLevel","Boss level",63},{"tankDuration","Fight seconds",180},{"tankIncomingHps","Incoming healing / second",760},{"tankBossDamage","Minimum swing damage before armor",2601},{"tankSwingSpeed","Boss swing seconds",2}}
  window.defs=fields
  for i,def in ipairs(fields)do
   local label=window:CreateFontString(nil,"OVERLAY","GameFontNormal");label:SetPoint("TOPLEFT",18,-32-i*33);label:SetText(def[2])
   local edit=CreateFrame("EditBox",nil,window,"InputBoxTemplate");edit:SetSize(80,22);edit:SetPoint("TOPRIGHT",-24,-28-i*33);edit:SetAutoFocus(false);window.fields[def[1]]=edit
  end
  local note=window:CreateFontString(nil,"OVERLAY","GameFontHighlightSmall");note:SetPoint("BOTTOMLEFT",18,65);note:SetWidth(380);note:SetText("Permanent crit immunity is mandatory: 440 total Defense vs level 63. Shield Block cannot substitute. Single stationary melee boss; survival is shown separately.")
  local save=CreateFrame("Button",nil,window,"UIPanelButtonTemplate");save:SetSize(180,25);save:SetPoint("BOTTOM",0,22);save:SetText("Apply and capture")
  save:SetScript("OnClick",function()
   local values={};for _,def in ipairs(window.defs)do values[def[1]]=tonumber(window.fields[def[1]]:GetText())end
   if not values.tankTargetLevel or values.tankTargetLevel%1~=0 or values.tankTargetLevel<60 or values.tankTargetLevel>63 or not values.tankDuration or values.tankDuration%1~=0 or values.tankDuration<30 or values.tankDuration>900 or not values.tankIncomingHps or values.tankIncomingHps<0 or values.tankIncomingHps>10000 or not values.tankBossDamage or values.tankBossDamage<100 or values.tankBossDamage>50000 or not values.tankSwingSpeed or values.tankSwingSpeed<.5 or values.tankSwingSpeed>5 then print("GuildSim: Invalid encounter values. Level 60-63; duration 30-900; HPS 0-10000; damage 100-50000; swing 0.5-5.");return end
   GuildSimBetaDB=GuildSimBetaDB or{};GuildSimBetaDB.characters=GuildSimBetaDB.characters or{};local guid=UnitGUID("player");local state=GuildSimBetaDB.characters[guid]or{};GuildSimBetaDB.characters[guid]=state
   for key,value in pairs(values)do state[key]=value end;state.reviewScenario=nil
   if ns.GuildCapture then ns.GuildCapture()end;window:Hide()
  end)
  table.insert(UISpecialFrames,"GuildSimTankSettings")
 end
 local state=GuildSimBetaDB and GuildSimBetaDB.characters and GuildSimBetaDB.characters[UnitGUID("player")]or{}
 for _,def in ipairs(window.defs)do window.fields[def[1]]:SetText(tostring(state[def[1]]or def[3]))end
 window:Show()
end
