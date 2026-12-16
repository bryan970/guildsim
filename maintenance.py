"""Public metadata preflight for local scheduled GuildSim release maintenance."""
import json,re,urllib.request
import helper as h

def public_json(url):
    request=urllib.request.Request(url,headers={'User-Agent':'GuildSim-maintenance/'+h.VERSION})
    with urllib.request.urlopen(request,timeout=30)as response:return json.load(response)

def check():
    release=public_json('https://api.github.com/repos/wowsims/forever/releases/latest')
    tag=release.get('tag_name','')
    if not re.fullmatch(r'v\d+\.\d+\.\d+',tag)or release.get('draft')or release.get('prerelease'):raise ValueError('Unexpected upstream release')
    ref=public_json('https://api.github.com/repos/wowsims/forever/git/ref/tags/'+tag)['object']
    if ref['type']=='tag':ref=public_json(ref['url'])['object']
    if ref['type']!='commit'or not re.fullmatch('[0-9a-f]{40}',ref['sha']):raise ValueError('Upstream tag did not resolve to a commit')
    needed=tuple(map(int,tag[1:].split('.')))>tuple(map(int,h.ENGINE_VERSION[1:].split('.')))
    result={'guildSim':h.VERSION,'installedEngine':h.ENGINE_VERSION,'installedCommit':h.ENGINE_COMMIT,'latestEngine':tag,'latestCommit':ref['sha'],'updateNeeded':needed,'releaseUrl':release['html_url'],'releaseNotes':release.get('body','')}
    if tag==h.ENGINE_VERSION and ref['sha']!=getattr(h,'ENGINE_RELEASE_COMMIT',h.ENGINE_COMMIT):raise ValueError('Pinned upstream tag changed commit; investigate before replacing it')
    published=public_json('https://api.github.com/repos/bryan970/guildsim/releases/latest')
    result['publishedGuildSim']=published['tag_name']
    result['packagePending']=published['tag_name']!='v'+h.VERSION
    active=h.read_json(h.STATE/'active.json',{}).get('version')
    result['activeGuildSim']=active
    result['localActivationPending']=active is not None and active!=published['tag_name'].lstrip('v')
    merged_base=getattr(h,'ENGINE_MERGED_COMMIT',h.ENGINE_COMMIT)
    merged=public_json('https://api.github.com/repos/wowsims/forever/compare/'+merged_base+'...master?per_page=1')
    if merged.get('status') not in ('identical','ahead','behind'):raise ValueError('Merged upstream history diverged; investigate before replacing it')
    result.update(mergedUpdateNeeded=merged.get('status')=='ahead',mergedAhead=merged.get('ahead_by',0),mergedBase=merged_base,
        mergedUrl='https://github.com/wowsims/forever/compare/'+merged_base+'...master')
    result['updateNeeded']=needed or result['mergedUpdateNeeded']
    result['mergedChangedFiles']=[row['filename']for row in merged.get('files',[])]if result['mergedUpdateNeeded']else []
    result['releaseChangedFiles']=[]
    if needed:
        compare=public_json('https://api.github.com/repos/wowsims/forever/compare/'+h.ENGINE_VERSION+'...'+tag)
        result['releaseChangedFiles']=[row['filename']for row in compare['files']]
    if needed or result['mergedUpdateNeeded']:
        result['changedFiles']=list(dict.fromkeys(result['releaseChangedFiles']+result['mergedChangedFiles']))
        result['protocolChanged']=any(name.startswith('proto/')for name in result['changedFiles'])
    return result

if __name__=='__main__':print(json.dumps(check(),indent=2))
