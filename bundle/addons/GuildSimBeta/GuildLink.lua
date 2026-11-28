local _,ns=...
local PREFIX="GSimReview1"
local profiles={PALADIN="ret",PRIEST="disc-raid",WARRIOR="prot-warrior"}
local profile=profiles[select(2,UnitClass("player"))]
if not profile then return end
local fields={"profile","engine","generated","metric","score","defense","requiredDefense","critChance","dtps","survival","duration","targetLevel","incomingHps","bossDamage","swingSpeed","assignment","complete","talents","gear","rows","assumptions","note"}
local known={};for _,key in ipairs(fields)do known[key]=true end
local queue,inflight,seen,lastReport,lastProposal={}, {}, {}, {}, {}
local sequence=0
local window,selected
local guildPage=1
local function say(text)print("|cffffcc33GuildSim guild:|r "..text)end
local function store()
 GuildSimBetaDB=GuildSimBetaDB or{};GuildSimBetaDB.guildReview=GuildSimBetaDB.guildReview or{}
 local g=GuildSimBetaDB.guildReview;g.enabled=g.enabled or{};g.reports=g.reports or{};g.proposals=g.proposals or{};return g
end
local function enabled()return store().enabled[UnitGUID("player")]==true end
local function canonical(name)
 name=tostring(name or"")
 if not name:find("-",1,true)then name=name.."-"..((GetNormalizedRealmName and GetNormalizedRealmName())or GetRealmName()):gsub("%s","")end
 return name:lower()
end
local function guildmate(sender)
 if not IsInGuild or not IsInGuild()then return false end
 local wanted=canonical(sender)
 for i=1,(GetNumGuildMembers and GetNumGuildMembers()or 0)do local name=GetGuildRosterInfo(i);if name and canonical(name)==wanted then return true end end
 return false
end
local function escape(text)return tostring(text):gsub("([^%w%._%-])",function(c)return string.format("%%%02X",c:byte())end)end
local function unescape(text)
 if text:gsub("%%[%x][%x]",""):find("%",1,true)then return nil end
 return(text:gsub("%%(%x%x)",function(x)return string.char(tonumber(x,16))end))
end
local function pack(record)
 local parts={};for _,key in ipairs(fields)do if record[key]~=nil then parts[#parts+1]=key.."="..escape(record[key])end end
 return table.concat(parts,"&")
end
local function unpackRecord(text)
 if #text>12000 then return end
 local out={}
 for entry in (text.."&"):gmatch("(.-)&")do
  local key,value=entry:match("^([%w]+)=(.*)$")
  if not key or not known[key]or out[key]~=nil then return end
  value=unescape(value);if not value or #value>5000 or value:find("[%z\1-\8\11\12\14-\31]")then return end
  out[key]=value:gsub("|","")
 end
 return out
end
local function number(value,low,high,whole)
 local n=tonumber(value);if not n or n~=n or n==math.huge or n==-math.huge or n<low or n>high or(whole and n%1~=0)then return end;return n
end
local function proposalSettings(r)
 if not r or r.profile~=profile or not number(r.duration,30,900,true)then return end
 local out={profile=profile,duration=tonumber(r.duration)}
 if profile=="disc-raid"then
  if out.duration~=180 and out.duration~=300 then return end
  if r.assignment~="group"and r.assignment~="tank"and r.assignment~="burst"then return end;out.assignment=r.assignment
 else
  out.targetLevel=number(r.targetLevel,60,63,true);if not out.targetLevel then return end
  if profile=="prot-warrior"then
   out.incomingHps=number(r.incomingHps,0,10000);out.bossDamage=number(r.bossDamage,100,50000);out.swingSpeed=number(r.swingSpeed,.5,5)
   if not out.incomingHps or not out.bossDamage or not out.swingSpeed then return end
  end
 end
 return out
end
local function send(kind,record,channel,target)
 if not enabled()or not IsInGuild()then say("Enable sharing first. It is off by default.");return false end
 if channel=="WHISPER"and not guildmate(target)then say("Recipient must be in your guild roster.");return false end
 local body=pack(record);if #body>12000 then say("Report too large; update GuildSim.");return false end
 local count=math.max(1,math.ceil(#body/180));if #queue+count>100 then say("A report is already queued; try again shortly.");return false end
 sequence=sequence+1;local id=tostring(time()).."."..sequence
 for i=1,count do queue[#queue+1]={kind.."|"..id.."|"..i.."|"..count.."|"..body:sub((i-1)*180+1,i*180),channel,target}end
 return true
end
local function tick()
 if not enabled()then queue={};return end
 if #queue>0 and IsInGuild()then local message=table.remove(queue,1);C_ChatInfo.SendAddonMessage(PREFIX,message[1],message[2],message[3])end
 for key,value in pairs(inflight)do if time()-value.created>60 then inflight[key]=nil end end
 for key,value in pairs(seen)do if time()-value>120 then seen[key]=nil end end
end
local function report()
 local p=ns.results and ns.results[UnitGUID("player")]
 if profile=="ret"then
  if not ns.payload or not ns.payload.guildSummary then say("Update sims and /reload before sharing this new report format.");return end
  if ns.payload.mode~="current"then say("Only current equipped level-60 results can be shared. Update sims first.");return end
  local ok=ns.CheckPayload and ns.CheckPayload(ns.payload);if not ok then say("Your Ret result is stale. Update sims before sharing.");return end
  p=ns.payload.guildSummary
 else
  if not p or not p.baseline then say("No result loaded. Update sims and /reload first.");return end
  if ns.CheckGuildResult then local ok,why=ns.CheckGuildResult(p);if not ok then say(why);return end end
  if p.engine~=ns.engineCommit then say("Result uses another engine. Update sims first.");return end
 end
 local r={profile=profile,engine=ns.engineCommit,generated=p.generated,complete=p.complete==false and"0"or"1",talents=p.talents or"",duration=p.duration or 180,targetLevel=63}
 if time()-(tonumber(r.generated)or 0)>86400 then say("Result is over 24 hours old. Update sims first.");return end
 local baseline=p.baseline or p
 if profile=="ret"then r.metric="DPS";r.score=p.score;r.targetLevel=p.targetLevel;r.assumptions=p.assumptions
 elseif profile=="disc-raid"then r.metric="useful HPS";r.score=baseline.usefulHps;r.survival=baseline.survival;r.assignment=(p.healingScenario or{}).assignment or"group";r.assumptions=p.guildAssumptions
 else
  r.metric=baseline.capEligible and"TPS"or"BELOW CAP";r.score=baseline.capEligible and baseline.tps or 0
  for _,key in ipairs({"defense","requiredDefense","critChance","dtps","survival"})do r[key]=baseline[key]end
  for key,value in pairs(p.tankScenario or{})do if known[key]then r[key]=value end end;r.assumptions=p.guildAssumptions
 end
 local gear={};for slot,item in ipairs(p.equipped or p.gear or{})do gear[#gear+1]=table.concat({slot-1,item.id or 0,item.enchant or 0,item.randomSuffix or 0},",")end;r.gear=table.concat(gear,";")
 local rows={};local eligible={}
 if profile=="ret"and ns.itemResults and ns.itemResults.engineCommit==ns.engineCommit and ns.SameCombatExport and ns.SameCombatExport(ns.itemResults.sourceExport,ns.payload.sourceExport)then
  local slots={[1]=0,[2]=1,[3]=2,[15]=3,[5]=4,[9]=5,[10]=6,[6]=7,[7]=8,[8]=9,[11]=10,[12]=11,[13]=12,[14]=13,[16]=14,[17]=15,[18]=16}
  for _,row in pairs(ns.itemResults.items or{})do if type(row.dps)=="number"then eligible[#eligible+1]={slot=slots[row.inventorySlot]or-1,items={{id=row.id}},dps=row.dps}end end
 end
 for _,row in ipairs(p.rows or{})do if not row.error and(profile~="prot-warrior"or row.capEligible)then eligible[#eligible+1]=row end end
 table.sort(eligible,function(a,b)return(a.tps or a.usefulHps or a.dps or 0)>(b.tps or b.usefulHps or b.dps or 0)end)
 for i=1,math.min(12,#eligible)do local row=eligible[i];rows[#rows+1]=table.concat({row.slot or-1,(row.items[1]or{}).id or 0,row.tps or row.usefulHps or row.dps or 0,row.capEligible==false and 0 or 1},",")end;r.rows=table.concat(rows,";")
 return r
end
local function share()
 local r=report();if r and send("R",r,"GUILD")then say("Sharing build, equipped gear, encounter assumptions and result summary with your guild.")end
end
local function accept()
 local g=store();local pending=g.proposals[UnitGUID("player")]
 if not enabled()or not pending or time()-pending.received>600 or not guildmate(pending.sender)then say("No current proposal from a guildmate.");return false end
 local settings=proposalSettings(pending.data);if not settings then say("Invalid proposal; nothing changed.");return false end
 GuildSimBetaDB.characters=GuildSimBetaDB.characters or{};local state=GuildSimBetaDB.characters[UnitGUID("player")]or{};GuildSimBetaDB.characters[UnitGUID("player")]=state
 state.reviewScenario=settings;state.reviewRequestedAt=time()
 if profile=="disc-raid"then state.healingDuration=settings.duration;state.healingAssignment=settings.assignment end
 if profile=="prot-warrior"then
  for dest,src in pairs({tankDuration="duration",tankTargetLevel="targetLevel",tankIncomingHps="incomingHps",tankBossDamage="bossDamage",tankSwingSpeed="swingSpeed"})do state[dest]=settings[src]end
 end
 g.proposals[UnitGUID("player")]=nil
 if ns.GuildCapture then ns.GuildCapture()elseif ns.SmartSync then ns.SmartSync()end
 say("Proposal accepted locally. /reload to save and run it; /reload again after results finish.");return true
end
local function receive(prefix,message,channel,sender)
 if prefix~=PREFIX or not enabled()or(channel~="GUILD"and channel~="WHISPER")or not guildmate(sender)then return end
 local kind,id,index,total,body=message:match("^([RQP])|([%d%.]+)|(%d+)|(%d+)|(.*)$")
 index,total=tonumber(index),tonumber(total)
 if not kind or #id>40 or not index or not total or total<1 or total>67 or index<1 or index>total or #body>180 then return end
 if kind=="P"and channel~="WHISPER"then return end
 local key=canonical(sender)..":"..kind..":"..id
 if seen[key]then return end
 local pending=inflight[key]
 if not pending then
  local count=0;for _ in pairs(inflight)do count=count+1 end;if count>=12 then return end
  pending={parts={},total=total,created=time(),sender=sender,size=0};inflight[key]=pending
 end
 if pending.total~=total then inflight[key]=nil;return end
 if not pending.parts[index]then pending.parts[index]=body;pending.size=pending.size+#body end
 if pending.size>12000 then inflight[key]=nil;return end
 for i=1,total do if not pending.parts[i]then return end end
 inflight[key]=nil;seen[key]=time();local seenCount=0;local oldestSeen;for k,v in pairs(seen)do seenCount=seenCount+1;if not oldestSeen or v<seen[oldestSeen]then oldestSeen=k end end;if seenCount>256 then seen[oldestSeen]=nil end;local r=unpackRecord(table.concat(pending.parts));if not r then return end
 local who=canonical(sender);local g=store()
 if kind=="Q"then
  if time()-(lastReport[who]or 0)<30 then return end;lastReport[who]=time();share()
 elseif kind=="R"then
  if time()-(lastReport[who]or 0)<10 then return end;lastReport[who]=time()
  if r.profile~="ret"and r.profile~="disc-raid"and r.profile~="prot-warrior"then return end
  if not r.engine or not r.engine:match("^%x+$")or #r.engine~=40 or not number(r.generated,0,time()+60,true)or not number(r.score,0,1e9)or not number(r.duration,30,900,true)or not number(r.targetLevel,60,63,true)then return end
  local previous=g.reports[sender]
  if previous and (tonumber(previous.generated)or 0)>tonumber(r.generated)then return end
  if previous and tonumber(previous.generated)==tonumber(r.generated)and previous.complete=="1"and r.complete~="1"then return end
  r.sender=sender;r.received=time();g.reports[sender]=r
  local count=0;local oldest;for name,value in pairs(g.reports)do count=count+1;if not oldest or(value.received or 0)<(g.reports[oldest].received or 0)then oldest=name end end;if count>40 then g.reports[oldest]=nil end
 elseif kind=="P"then
  if time()-(lastProposal[who]or 0)<10 then return end;lastProposal[who]=time()
  local clean=proposalSettings(r);if not clean or #(r.note or"")>200 then return end
  clean.note=r.note
  g.proposals[UnitGUID("player")]={sender=sender,received=time(),data=clean}
  say("Proposal from "..sender..". /guildsim guild to review; nothing has been applied.")
 end
 if window and window:IsShown()and ns.RefreshGuildReview then ns.RefreshGuildReview()end
end
ns.GuildLink={Pack=pack,Unpack=unpackRecord,Receive=receive,Tick=tick,Report=report,Accept=accept,Send=send}
local function label(parent,text,x,y,width)
 local f=parent:CreateFontString(nil,"OVERLAY","GameFontHighlightSmall");f:SetPoint("TOPLEFT",x,y);f:SetWidth(width or 760);f:SetJustifyH("LEFT");f:SetText(text);return f
end
local function button(parent,text,x,y,width,action)
 local b=CreateFrame("Button",nil,parent,"UIPanelButtonTemplate");b:SetSize(width,24);b:SetPoint("TOPLEFT",x,y);b:SetText(text);b:SetScript("OnClick",action);return b
end
function ns.ShowGuildReview()
 if not window then
  window=CreateFrame("Frame","GuildSimGuildReview",UIParent,"BasicFrameTemplateWithInset");window:SetSize(900,655);window:SetPoint("CENTER");window.TitleText:SetText("GuildSim - shared reports and proposals")
  label(window,"Off by default. Enabling shares your build, gear, encounter assumptions and results with guildmates. Proposals require your acceptance. Both players must be online with this version.",18,-35,860)
  window.toggle=button(window,"",18,-78,180,function()local g=store();g.enabled[UnitGUID("player")]=not enabled();queue={};inflight={};ns.RefreshGuildReview()end)
  button(window,"Share current",208,-78,145,share)
  button(window,"Request reports",363,-78,145,function()send("Q",{profile="all"},"GUILD")end)
  button(window,"Previous",520,-78,100,function()guildPage=math.max(1,guildPage-1);ns.RefreshGuildReview()end)
  button(window,"Next",630,-78,100,function()guildPage=guildPage+1;ns.RefreshGuildReview()end)
  label(window,"Received reports: select a guildmate. /reload, then Open guild review in the desktop helper for gear/build details.",18,-111,860)
  window.rows={};for i=1,6 do local b=button(window,"",18,-130-(i-1)*27,860,function()end);window.rows[i]=b end
  window.details=label(window,"",18,-302,860)
  label(window,"Proposal for selected guildmate: seconds | boss level | incoming HPS | swing damage | swing seconds | healing assignment",18,-362,860)
  window.fields={}
  for i,key in ipairs({"duration","targetLevel","incomingHps","bossDamage","swingSpeed","assignment"})do local edit=CreateFrame("EditBox",nil,window,"InputBoxTemplate");edit:SetSize(125,22);edit:SetPoint("TOPLEFT",25+(i-1)*142,-388);edit:SetAutoFocus(false);window.fields[key]=edit end
  window.note=CreateFrame("EditBox",nil,window,"InputBoxTemplate");window.note:SetSize(660,22);window.note:SetPoint("TOPLEFT",25,-423);window.note:SetAutoFocus(false);window.note:SetMaxLetters(200)
  button(window,"Send proposal",704,-423,174,function()
   local r=store().reports[selected or""];if not r then say("Select a guildmate's report first.");return end
   local proposal={profile=r.profile,note=window.note:GetText()}
   for key,edit in pairs(window.fields)do proposal[key]=edit:GetText()end
   -- Validate in the recipient profile's units before sending.
   local old=profile;profile=r.profile;local valid=proposalSettings(proposal);profile=old
   if not valid then say("Invalid proposal values for that profile.");return end
   valid.note=proposal.note
   if send("P",valid,"WHISPER",selected)then say("Proposal sent. Only the recipient can apply it.")end
  end)
  window.pending=label(window,"",18,-467,860)
  button(window,"Accept & capture",18,-568,180,function()accept();ns.RefreshGuildReview()end)
  button(window,"Decline",208,-568,120,function()store().proposals[UnitGUID("player")]=nil;ns.RefreshGuildReview()end)
  label(window,"No remote helper control. No Lua, file paths, credentials or account exports are sent. Changed gear/talents must be equipped by the player, then captured normally.",18,-605,860)
  table.insert(UISpecialFrames,"GuildSimGuildReview")
 end
 window:Show();ns.RefreshGuildReview()
end
function ns.RefreshGuildReview()
 if not window then return end
 window.toggle:SetText(enabled()and"Sharing: ON"or"Sharing: OFF")
 local g=store();local names={};for name in pairs(g.reports)do names[#names+1]=name end;table.sort(names)
 guildPage=math.min(guildPage,math.max(1,math.ceil(#names/6)))
 for i,b in ipairs(window.rows)do local name=names[(guildPage-1)*6+i];if name then
  local r=g.reports[name];b:SetText(string.format("%s | %s | %s %s | %s | %s",name,r.profile,r.score or"?",r.metric or"",r.engine==ns.engineCommit and"same engine"or"DIFFERENT ENGINE",time()-(tonumber(r.generated)or 0)>86400 and"STALE"or(r.complete=="1"and"complete"or"partial")))
  b:SetScript("OnClick",function()selected=name;for key,edit in pairs(window.fields)do edit:SetText(tostring(r[key]or({duration=180,targetLevel=63,incomingHps=760,bossDamage=2601,swingSpeed=2,assignment="group"})[key]))end;ns.RefreshGuildReview()end);b:Show()
 else b:Hide()end end
 local r=g.reports[selected or""]
 window.details:SetText(r and("Selected: "..selected.." | Defense "..(r.defense or"n/a").." / "..(r.requiredDefense or"n/a").." | Crit chance "..(r.critChance or"n/a").."% | DTPS "..(r.dtps or"n/a").." | Survival "..(r.survival or"n/a").."\nBuild: "..(r.talents or"unknown").."\nTop rows (slot,item,score,eligible): "..(r.rows or"none"))or"No report selected. Sharing must be enabled to exchange reports; each guildmate chooses independently.")
 local p=g.proposals[UnitGUID("player")]
 window.pending:SetText(p and("INCOMING from "..p.sender.." (expires after 10 minutes)\nSeconds "..p.data.duration.." | Boss level "..(p.data.targetLevel or"n/a").." | Incoming HPS "..(p.data.incomingHps or"n/a").." | Swing damage "..(p.data.bossDamage or"n/a").." | Swing seconds "..(p.data.swingSpeed or"n/a").." | Assignment "..(p.data.assignment or"n/a").."\n"..(p.data.note or"").."\nAccept changes only simulation assumptions; you must /reload to save.")or"No incoming proposal. Receiving a report or proposal never changes your settings.")
end
local event=CreateFrame("Frame");event:RegisterEvent("PLAYER_LOGIN");event:RegisterEvent("CHAT_MSG_ADDON");event:RegisterEvent("PLAYER_GUILD_UPDATE")
event:SetScript("OnEvent",function(_,kind,...)
 if kind=="PLAYER_LOGIN"then
  if C_ChatInfo and C_ChatInfo.RegisterAddonMessagePrefix then C_ChatInfo.RegisterAddonMessagePrefix(PREFIX)end
  if C_GuildInfo and C_GuildInfo.GuildRoster then C_GuildInfo.GuildRoster()end
  if C_Timer and C_Timer.NewTicker then C_Timer.NewTicker(.25,tick)end
 elseif kind=="PLAYER_GUILD_UPDATE"then queue={};inflight={}
 else receive(...)end
end)
SLASH_GUILDSIMREVIEW1="/gsimguild";SlashCmdList.GUILDSIMREVIEW=ns.ShowGuildReview
