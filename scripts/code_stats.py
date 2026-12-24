#!/usr/bin/env python3
"""Count my own added/removed lines per language over the last 12 months.

Usage: code_stats.py <repos.txt> <out.json>
repos.txt lines are "<origin url>|<local path>". Counts the default branch
plus my open pull requests (via `gh`), skips merges, lock/vendor/generated files and single-file changes over 20k lines.
The JSON holds repo URLs, so keep it out of this repository.
"""
import subprocess, sys, os, re, json, collections, datetime
repos=[l.rstrip('\n').split('|',1) for l in open(sys.argv[1])]
since=(datetime.date.today()-datetime.timedelta(days=365)).isoformat()
AUTH=re.compile(r'quaid', re.I)
EXT={'.go':'Go','.swift':'Swift','.kt':'Kotlin','.kts':'Kotlin','.dart':'Dart','.cs':'C#','.csproj':'C#','.ts':'TypeScript','.tsx':'TypeScript',
 '.js':'JavaScript','.jsx':'JavaScript','.mjs':'JavaScript','.php':'PHP','.py':'Python','.sql':'SQL','.astro':'Astro','.css':'CSS','.scss':'CSS',
 '.html':'HTML','.sh':'Shell','.yml':'YAML','.yaml':'YAML','.md':'Markdown','.rs':'Rust','.java':'Java','.m':'Objective-C','.vue':'Vue','.blade.php':'PHP'}
SKIP=re.compile(r'(^|/)(vendor|node_modules|dist|build|\.next|Pods|generated|gen|\.dart_tool)/|\.(lock|min\.js|g\.dart|freezed\.dart|pb\.go|svg|snap)$|lock\.(json|yaml)$|Designer\.cs$|ModelSnapshot\.cs$|/Migrations/.*\.cs$|package-lock|yarn\.lock|pubspec\.lock|composer\.lock', re.I)
# Repos to leave out (e.g. a monorepo that mirrors other repos), one owner/name per line.
# Kept outside this public repo: ~/.config/code-card/skip.txt or $CODE_CARD_SKIP_FILE.
_skip=os.environ.get('CODE_CARD_SKIP_FILE', os.path.expanduser('~/.config/code-card/skip.txt'))
SKIP_REPOS={l.strip() for l in open(_skip)} if os.path.exists(_skip) else set()
lang=collections.Counter(); dele=collections.Counter(); per_repo={}; month=collections.defaultdict(lambda:[0,0]); month_lang=collections.defaultdict(collections.Counter)
for url,d in repos:
    if url=='local' or url.removesuffix('.git').split('github.com')[-1].lstrip('/:') in SKIP_REPOS: continue
    try: ref=subprocess.run(['git','-C',d,'rev-parse','--abbrev-ref','origin/HEAD'],capture_output=True,text=True).stdout.strip() or 'HEAD'
    except Exception: ref='HEAD'
    out=subprocess.run(['git','-C',d,'log',ref,'--no-merges',f'--since={since}','--format=@@%an|%ae|%as','--numstat'],capture_output=True,text=True,errors='replace').stdout
    mine=False; m=None; a_tot=d_tot=0
    for line in out.splitlines():
        if line.startswith('@@'):
            n,e,dt=line[2:].split('|'); mine=bool(AUTH.search(n) or AUTH.search(e) or '101791420' in e); m=dt[:7]; continue
        if not mine or not line.strip(): continue
        p=line.split('\t')
        if len(p)<3 or p[0]=='-': continue
        f=p[2]
        if '=>' in f: f=re.sub(r'\{[^}]*=> ([^}]*)\}',r'\1',f).split(' => ')[-1]
        if SKIP.search(f): continue
        ext='.blade.php' if f.endswith('.blade.php') else os.path.splitext(f)[1].lower()
        L=EXT.get(ext)
        if not L: continue
        a,de=int(p[0]),int(p[1])
        if a+de>20000: continue  # bulk imports / generated dumps
        lang[L]+=a; dele[L]+=de; a_tot+=a; d_tot+=de; month[m][0]+=a; month[m][1]+=de; month_lang[m][L]+=a
    # Open pull requests: their lines are not on the default branch yet, so count their diff too.
    # Uses the signed-in `gh`; the month is the month the PR was opened.
    slug=url.removesuffix('.git').split('github.com')[-1].lstrip('/:')
    if 'github.com' in url:
        prs=subprocess.run(['gh','pr','list','-R',slug,'--author','@me','--state','open','--limit','100','--json','number,createdAt',
                            '--jq','.[]|"\\(.number) \\(.createdAt)"'],capture_output=True,text=True).stdout.split('\n')
        for pr in filter(None,prs):
            num,created=pr.split(' ')
            if created[:10]<since: continue
            files=subprocess.run(['gh','api','--paginate',f'repos/{slug}/pulls/{num}/files','--jq','.[]|"\\(.additions)\t\\(.deletions)\t\\(.filename)"'],
                                 capture_output=True,text=True).stdout.split('\n')
            for line in filter(None,files):
                a,de,f=line.split('\t',2); a,de=int(a),int(de)
                if SKIP.search(f) or a+de>20000: continue
                L=EXT.get('.blade.php' if f.endswith('.blade.php') else os.path.splitext(f)[1].lower())
                if not L: continue
                m=created[:7]; lang[L]+=a; dele[L]+=de; a_tot+=a; d_tot+=de; month[m][0]+=a; month[m][1]+=de; month_lang[m][L]+=a
    if a_tot or d_tot: per_repo[url]=(a_tot,d_tot)
json.dump({'lang':lang,'del':dele,'repos':per_repo,'month':month,'month_lang':month_lang},open(sys.argv[2],'w'))
print("repos with my code:",len(per_repo)); 
for u,(a,d) in sorted(per_repo.items(),key=lambda x:-x[1][0]): print(f"  +{a:>8} -{d:>7}  {u.split('github.com')[-1].lstrip('/:')}")
print("languages (+added):"); 
for L,a in lang.most_common(20): print(f"  {L:12} +{a:>8} -{dele[L]:>7}")
