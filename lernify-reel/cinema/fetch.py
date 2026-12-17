# Download completed generations from a saved creative_get_flow_run_status JSON.
# usage: python3 fetch.py status.json outdir sid=name [sid=name ...]
import json, sys, subprocess, os
d=json.load(open(sys.argv[1])); out=sys.argv[2]; os.makedirs(out,exist_ok=True)
names=dict(a.split('=') for a in sys.argv[3:])
for g in d['generations']:
    url=g.get('content_url')
    sid=url.split('/content_generation/')[1].split('/')[0] if url else None
    if g['status']!='completed' or sid not in names: print('skip',g['id'],g['status']); continue
    ext={'audio':'mp3','video':'mp4','image':'png'}[g['modality']]
    path=f"{out}/{names[sid]}.{ext}"
    subprocess.run(['curl','-sL','-o',path,url],check=True)
    w=g.get('words')
    if w: json.dump(w,open(path.rsplit('.',1)[0]+'.words.json','w'),ensure_ascii=False)
    print('ok',path,g.get('duration_secs',''),g.get('width',''),g.get('height',''))
