import copy
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import helper as h
import guild_review as review
import qa_lua

ADDON=Path(__file__).parent/'bundle/addons/GuildSimBeta'

class GuildLinkTests(unittest.TestCase):
    def client(self):
        lua,ns=qa_lua.fixture()
        lua.execute('''
          clock=100; sent={};captures=0
          function time()return clock end
          function IsInGuild()return true end
          function GetNormalizedRealmName()return "Realm" end
          function GetNumGuildMembers()return 2 end
          function GetGuildRosterInfo(i)return i==1 and "Alice-Realm" or "Bob-Realm" end
          C_ChatInfo={RegisterAddonMessagePrefix=function()end,SendAddonMessage=function(prefix,text,channel,target)table.insert(sent,{prefix,text,channel,target})end}
          local oldCreate=CreateFrame
          function CreateFrame(...)local f=oldCreate(...);f.TitleText=node();return f end
        ''')
        ns.GuildCapture=lua.eval('function()captures=captures+1 end')
        ns.engineCommit='d'*40
        lua.execute((ADDON/'GuildLink.lua').read_text(encoding='utf-8'),'GuildSimBeta',ns)
        return lua,ns

    def enabled(self,lua):lua.execute('GuildSimBetaDB={guildReview={enabled={["Player-TEST"]=true}}}')

    def deliver(self,ns,data,kind='R',sender='Alice-Realm',channel='GUILD',ident='100.1',reverse=False):
        body=ns.GuildLink.Pack(data)
        parts=[body[i:i+180] for i in range(0,len(body),180)]or['']
        order=list(range(len(parts)))
        if reverse:order.reverse()
        for i in order:ns.GuildLink.Receive('GSimReview1',f'{kind}|{ident}|{i+1}|{len(parts)}|{parts[i]}',channel,sender)

    def record(self,lua,**extra):
        return lua.table_from({'profile':'ret','engine':'d'*40,'generated':100,'metric':'DPS','score':500,'duration':180,'targetLevel':63,'complete':'1',**extra})

    def test_disabled_client_neither_sends_nor_stores(self):
        lua,ns=self.client();self.deliver(ns,self.record(lua));self.assertIsNone(lua.globals().GuildSimBetaDB.guildReview.reports['Alice-Realm'])
        self.assertFalse(ns.GuildLink.Send('Q',lua.table_from({'profile':'all'}),'GUILD'));ns.GuildLink.Tick();self.assertEqual(len(lua.globals().sent),0)

    def test_chunks_reassemble_out_of_order_and_replays_do_not_replace(self):
        lua,ns=self.client();self.enabled(lua);r=self.record(lua,assumptions='x'*1800)
        self.deliver(ns,r,reverse=True);stored=lua.globals().GuildSimBetaDB.guildReview.reports['Alice-Realm'];self.assertEqual(stored.assumptions,'x'*1800)
        r.score=999;self.deliver(ns,r);self.assertEqual(stored.score,'500')

    def test_delayed_report_cannot_replace_newer_or_complete_result(self):
        lua,ns=self.client();self.enabled(lua);self.deliver(ns,self.record(lua))
        lua.globals().clock=120
        self.deliver(ns,self.record(lua,generated=90,score=999),ident='120.1')
        self.assertEqual(lua.globals().GuildSimBetaDB.guildReview.reports['Alice-Realm'].score,'500')
        lua.globals().clock=140
        self.deliver(ns,self.record(lua,complete='0',score=999),ident='140.1')
        self.assertEqual(lua.globals().GuildSimBetaDB.guildReview.reports['Alice-Realm'].complete,'1')

    def test_non_guild_sender_and_wrong_channel_rejected(self):
        lua,ns=self.client();self.enabled(lua)
        self.deliver(ns,self.record(lua),sender='Intruder-Realm');self.deliver(ns,self.record(lua),channel='PARTY',ident='100.2')
        self.assertIsNone(lua.globals().GuildSimBetaDB.guildReview.reports['Intruder-Realm']);self.assertIsNone(lua.globals().GuildSimBetaDB.guildReview.reports['Alice-Realm'])

    def test_receive_proposal_does_not_apply_until_owner_accepts(self):
        lua,ns=self.client();self.enabled(lua)
        data=lua.table_from({'profile':'ret','duration':300,'targetLevel':62,'note':'Try a longer fight'})
        self.deliver(ns,data,'P',channel='WHISPER');self.assertEqual(lua.globals().captures,0);self.assertIsNone(lua.globals().GuildSimBetaDB.characters)
        self.assertTrue(ns.GuildLink.Accept());state=lua.globals().GuildSimBetaDB.characters['Player-TEST'];self.assertEqual(state.reviewScenario.duration,300);self.assertEqual(state.reviewScenario.targetLevel,62);self.assertEqual(lua.globals().captures,1)
        self.assertFalse(ns.GuildLink.Accept())

    def test_invalid_wrong_profile_or_expired_proposals_cannot_apply(self):
        lua,ns=self.client();self.enabled(lua)
        self.deliver(ns,lua.table_from({'profile':'prot-warrior','duration':180,'targetLevel':63}),'P',channel='WHISPER');self.assertFalse(ns.GuildLink.Accept())
        self.deliver(ns,lua.table_from({'profile':'ret','duration':-1,'targetLevel':63}),'P',channel='WHISPER',ident='100.2');self.assertFalse(ns.GuildLink.Accept())
        lua.globals().clock=130
        self.deliver(ns,lua.table_from({'profile':'ret','duration':180,'targetLevel':63}),'P',channel='WHISPER',ident='130.1');lua.globals().clock=731;self.assertFalse(ns.GuildLink.Accept());self.assertEqual(lua.globals().captures,0)

    def test_bounded_queue_and_malformed_wire(self):
        lua,ns=self.client();self.enabled(lua)
        self.assertIsNone(ns.GuildLink.Unpack('profile=ret&profile=ret'));self.assertIsNone(ns.GuildLink.Unpack('profile=ret%QZ'))
        self.assertIsNone(ns.GuildLink.Unpack('code=print%28%29'));self.assertIsNone(ns.GuildLink.Unpack('note=%00'))
        self.assertTrue(ns.GuildLink.Send('R',self.record(lua,assumptions='a'*5000),'GUILD'))
        self.assertTrue(ns.GuildLink.Send('R',self.record(lua,assumptions='b'*5000),'GUILD'))
        self.assertTrue(ns.GuildLink.Send('R',self.record(lua,assumptions='c'*5000),'GUILD'))
        self.assertFalse(ns.GuildLink.Send('R',self.record(lua,assumptions='d'*5000),'GUILD'))
        lua.globals().GuildSimBetaDB.guildReview.enabled['Player-TEST']=False;ns.GuildLink.Tick();self.assertEqual(len(lua.globals().sent),0)

    def test_guild_review_screen_builds_and_lists_report(self):
        lua,ns=self.client();self.enabled(lua);self.deliver(ns,self.record(lua));ns.ShowGuildReview()
        window=lua.globals().GuildSimGuildReview;self.assertTrue(window.shown);self.assertIn('Alice-Realm',window.rows[1].value)
        window.rows[1].scripts.OnClick();self.assertIn('Alice-Realm',window.details.value)



    def test_two_ret_clients_share_summary_without_private_fields(self):
        alice,an=self.client();bob,bn=self.client();self.enabled(alice);self.enabled(bob)
        an.payload=alice.table_from({'mode':'current','sourceExport':'SECRET','guildSummary':{'profile':'ret','engine':'d'*40,'generated':100,'metric':'DPS','score':650,'duration':180,'targetLevel':63,'gear':[{'id':647}],'talents':'example','assumptions':'raid buffs'}},recursive=True)
        an.CheckPayload=alice.eval('function()return true end')
        r=an.GuildLink.Report();self.assertIsNotNone(r)
        self.assertTrue(an.GuildLink.Send('R',r,'GUILD'))
        for _ in range(80):an.GuildLink.Tick()
        for packet in alice.globals().sent.values():
            self.assertLessEqual(len(packet[2].encode()),255);self.assertNotIn('SECRET',packet[2]);bn.GuildLink.Receive(packet[1],packet[2],packet[3],'Alice-Realm')
        received=bob.globals().GuildSimBetaDB.guildReview.reports['Alice-Realm'];self.assertEqual(received.metric,'DPS');self.assertEqual(received.score,'650')

class ReviewSettingsTests(unittest.TestCase):
    def test_settings_are_profile_specific_finite_and_allowlisted(self):
        self.assertEqual(review.accepted_settings({'profile':'ret','duration':180,'targetLevel':63},'ret'),{'duration':180,'targetLevel':63})
        for value in ({'profile':'ret','duration':180,'script':'run'},{'profile':'ret','duration':float('nan')},{'profile':'ret','duration':True},{'profile':'ret','duration':240.5},{'profile':'prot-warrior','defenseCap':0}):
            with self.subTest(value=value),self.assertRaises(ValueError):review.accepted_settings(value,value['profile'])
        with self.assertRaises(ValueError):review.accepted_settings({'profile':'ret','duration':180},'disc-raid')

    def test_ret_proposal_only_updates_selected_assumptions_once(self):
        with tempfile.TemporaryDirectory()as tmp:
            w=Path(tmp);h.save(w/'scenario.json',{'duration':180,'target_level':63,'raid_buffs':{'windfuryTotem':True},'target_gear':{'items':[{'id':1}]}})
            request={'reviewScenario':{'profile':'ret','duration':300,'targetLevel':62}}
            review.apply_ret_settings(w,request);s=h.read_json(w/'scenario.json');self.assertEqual(s['duration'],300);self.assertTrue(s['raid_buffs']['windfuryTotem']);self.assertEqual(s['target_gear']['items'][0]['id'],1)
            with patch('helper.save')as save:review.apply_ret_settings(w,request);save.assert_not_called()

    def test_dashboard_escapes_shared_text_and_omits_private_export(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);sv=root/'WTF/Account/PUBLIC/SavedVariables/GuildSimBeta.lua';sv.parent.mkdir(parents=True)
            data={'guildReview':{'reports':{'Alice-Realm':{'profile':'ret','score':'<script>bad</script>','engine':'d'*40,'generated':time.time(),'received':time.time(),'gear':'0,1,0,0','talents':'<b>','assumptions':'<img>'}}},'privateAccount':'SECRET'}
            sv.write_text('GuildSimBetaDB='+h.lua(data),encoding='utf-8');page=review.write_dashboard(root,root/'state',{'1':{'name':'Example helm'}}).read_text()
            self.assertNotIn('<script>',page);self.assertIn('&lt;script&gt;',page);self.assertNotIn('SECRET',page);self.assertIn('Example helm',page)

