"""Owner-accepted settings and local analysis of opt-in, in-game guild reports."""
from pathlib import Path
import html
import json
import math
import time

from lua_data import loads

def accepted_settings(value, profile):
    if not value:return {}
    if not isinstance(value,dict) or value.get('profile')!=profile:raise ValueError('Guild proposal does not match this profile')
    allowed={'profile','duration','targetLevel','incomingHps','bossDamage','swingSpeed','assignment'}
    if set(value)-allowed:raise ValueError('Unsupported guild proposal setting')
    result={}
    limits={'duration':(30,900),'targetLevel':(60,63),'incomingHps':(0,10000),'bossDamage':(100,50000),'swingSpeed':(.5,5)}
    permitted={'ret':{'duration','targetLevel'},'disc-raid':{'duration','assignment'},'prot-warrior':set(limits)}[profile]
    for key,val in value.items():
        if key=='profile':continue
        if key not in permitted:raise ValueError('Setting is unavailable for this profile')
        if key=='assignment':
            if val not in ('group','tank','burst'):raise ValueError('Invalid healing assignment')
        else:
            if isinstance(val,bool) or not isinstance(val,(int,float)) or not math.isfinite(val) or not limits[key][0]<=val<=limits[key][1]:raise ValueError('Invalid guild proposal value')
            if key in ('duration','targetLevel') and int(val)!=val:raise ValueError('Whole-number setting required')
            if profile=='disc-raid' and key=='duration' and val not in (180,300):raise ValueError('Priest duration must be 180 or 300')
        result[key]=val
    return result

def apply_ret_settings(work, request):
    value=request.get('reviewScenario')
    accepted=accepted_settings(value,'ret')
    if not accepted:return
    marker=work/'accepted-guild-settings.json'
    old=json.loads(marker.read_text(encoding='utf-8')) if marker.exists() else None
    if old==value:return
    path=work/'scenario.json';scenario=json.loads(path.read_text(encoding='utf-8'))
    if 'duration' in accepted:scenario['duration']=accepted['duration']
    if 'targetLevel' in accepted:scenario['target_level']=accepted['targetLevel']
    import helper
    helper.save(path,scenario);helper.save(marker,value)

def reports_from_game(root):
    reports={}
    for path in sorted((Path(root)/'WTF/Account').glob('*/SavedVariables/GuildSimBeta.lua')):
        try:
            if path.stat().st_size>16*1024*1024:continue
            data=loads(path.read_text(encoding='utf-8-sig')).get('GuildSimBetaDB',{}).get('guildReview',{}).get('reports',{})
        except (ValueError,OSError):continue
        if not isinstance(data,dict):continue
        for sender,report in list(data.items())[:40]:
            if isinstance(sender,str) and len(sender)<=128 and isinstance(report,dict) and report.get('profile') in ('ret','disc-raid','prot-warrior'):
                try:stamp=float(report.get('received',0));generated=float(report.get('generated',0))
                except (ValueError,TypeError):continue
                if not math.isfinite(stamp) or not math.isfinite(generated):continue
                if stamp>=float(reports.get(sender,{}).get('received',0)):reports[sender]=report
    return reports

def write_dashboard(root,state,items):
    reports=reports_from_game(root);rows=[]
    esc=lambda x:html.escape(str(x),quote=True)
    for sender,r in sorted(reports.items()):
        stale=time.time()-float(r.get('generated',0))>86400
        gear=[]
        for part in str(r.get('gear','')).split(';')[:17]:
            try:slot,item,enchant,suffix=(int(v) for v in part.split(','))
            except ValueError:continue
            gear.append(esc(f"Slot {slot+1}: {items.get(str(item),{}).get('name','Item '+str(item))}; enchant {enchant}; suffix {suffix}"))
        details='<br>'.join(gear)
        rows.append('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in (sender,r.get('profile'),r.get('engine'),r.get('metric'),r.get('score'),r.get('defense','—'),r.get('requiredDefense','—'),r.get('critChance','—'),r.get('dtps','—'),r.get('survival','—'),r.get('duration'),r.get('targetLevel'),r.get('incomingHps','—'),'stale' if stale else ('complete' if r.get('complete')=='1' else 'partial')))+f'<td><details><summary>Gear and build</summary>{details}<p>Talents: {esc(r.get("talents",""))}</p><p>Top comparisons (slot, item, score, cap eligible): {esc(r.get("rows",""))}</p><p>Assumptions: {esc(r.get("assumptions",""))}</p></details></td></tr>')
    page='''<!doctype html><meta charset="utf-8"><title>GuildSim guild review</title><style>body{font:15px system-ui;background:#10151e;color:#e7edf5;padding:24px}table{border-collapse:collapse;width:100%}th,td{text-align:left;border:1px solid #465161;padding:8px;vertical-align:top}th{background:#263349}details{min-width:230px}p{max-width:1000px}a{color:#91c5ff}</style><h1>GuildSim guild review</h1><p>Opt-in reports received through WoW while guildmates were online. Use /reload after receiving reports, then reopen this page from the helper. These are shared reports, not independently verified simulations. Compare matching engine versions, encounters and buffs.</p><p>To suggest changes, use /guildsim guild in game, select the guildmate and send a proposal. Only the recipient's Accept &amp; capture button applies it. This page does not control other computers.</p><table><thead><tr>'''+''.join('<th>'+x+'</th>' for x in ('Guildmate','Profile','Engine commit','Metric','Score','Defense','Required','Crit chance %','DTPS','Survival','Seconds','Target level','Incoming HPS','Status','Details'))+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table>'
    if not rows:page+='<p>No shared reports saved yet. Both players must enable sharing in /guildsim guild, then Share current and /reload on the receiving character.</p>'
    path=Path(state)/'guild-review.html'
    import helper
    helper.atomic(path,page)
    return path
