import os,sys
if os.environ.get('GUILDSIM_QA_LIBS'):sys.path.insert(0,os.environ['GUILDSIM_QA_LIBS'])
from lupa.lua51 import LuaRuntime

def fixture():
    lua=LuaRuntime(unpack_returned_tuples=True)
    lua.execute('''
      nodes={};SlashCmdList={};UISpecialFrames={};links={};testClass="PALADIN"
      function node()
        local n={scripts={},hooks={},value="",shown=false}
        setmetatable(n,{__index=function(_,key)
          if key=="CreateFontString" or key=="CreateTexture" then return function()return node()end end
          if key=="SetScript" then return function(self,k,fn)self.scripts[k]=fn end end
          if key=="HookScript" then return function(self,k,fn)self.hooks[k]=fn end end
          if key=="GetFont" then return function()return "font.ttf",12 end end
          if key=="SetText" then return function(self,v)self.value=v end end
          if key=="GetText" then return function(self)return self.value end end
          if key=="Show" then return function(self)self.shown=true end end
          if key=="Hide" then return function(self)self.shown=false end end
          if key=="IsShown" then return function(self)return self.shown end end
          if key=="SetSize" then return function(self,w,h)self.width=w;self.height=h end end
          return function()end
        end});table.insert(nodes,n);return n
      end
      function CreateFrame(_,name)local f=node();if name then _G[name]=f end;return f end
      function UnitGUID()return "Player-TEST" end
      function UnitClass()return testClass,testClass end
      function GetInventoryItemLink(_,slot)return links[slot]end
      function GetItemInfo(id)return "Item "..tostring(id),nil,3,nil,nil,nil,nil,nil,nil,"INV_Icon" end
      function time()return 100 end
      function print()end
      UIParent=node();CharacterFrame=node()
      ITEM_QUALITY_COLORS={[3]={r=.1,g=.4,b=1}}
      WowSimsExporter={BuildExport=function()return "export"end}
    ''')
    ns=lua.table()
    return lua,ns
