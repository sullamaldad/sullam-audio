import json,subprocess,re,os,sys,hashlib,statistics
from concurrent.futures import ThreadPoolExecutor
VOICE='ar-EG-SalmaNeural'
TRIM=("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.10,"
      "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.10,areverse,"
      "adelay=60,apad=pad_dur=0.12")
COMP="acompressor=threshold=0.1:ratio=2.5:attack=3:release=80:knee=2"
def meas(path,filt):
    e=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',path,'-af',filt+',ebur128,volumedetect','-f','null','-'],capture_output=True,text=True).stderr
    ls=[l for l in e.split('\n') if 'I:' in l]
    I=float(re.search(r'I:\s+(-?[\d.]+)',ls[-1]).group(1)) if ls else None
    mv=re.search(r'max_volume:\s+(-?[\d.]+) dB',e)
    return I,(float(mv.group(1)) if mv else None)
def tts(raw,text):
    if os.path.exists(raw) and os.path.getsize(raw)>500: return 'cached'
    r=subprocess.run(['edge-tts','--voice',VOICE,'--text',text,'--write-media',raw],capture_output=True,text=True)
    return 'ok' if r.returncode==0 else 'FAIL:'+r.stderr[-150:]
def norm(raw,out):
    I,pk=meas(raw,TRIM+','+COMP)
    if I is None: return False
    g=min(-18.0-I,-1.0-pk)
    r=subprocess.run(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',raw,'-af',TRIM+','+COMP+f",volume={g:.2f}dB",'-ac','1','-ar','24000','-c:a','libmp3lame','-b:a','48k',out],capture_output=True,text=True)
    return r.returncode==0
def main(controls_path,workers=5):
    ct=json.load(open(controls_path))
    seen=set(); items=[]
    for c in ct:
        t=c['text'].strip()
        if not t: continue
        k=(c['lesson'],t)
        if k in seen: continue
        seen.add(k)
        items.append({'lesson':c['lesson'],'text':t,'id':hashlib.sha1(t.encode()).hexdigest()[:10],
                      'attr':c.get('attr','say'),'cls':c.get('cls',''),'tag':c.get('tag',''),'sec':c.get('sec','')})
    print('unique clips needed',len(items))
    os.makedirs('raw',exist_ok=True)
    def job(it):
        return it['id'],it['lesson'],tts(f"raw/{it['lesson']}_{it['id']}.mp3",it['text'])
    with ThreadPoolExecutor(max_workers=workers) as ex:
        res=list(ex.map(job,items))
    bad=[r for r in res if r[2].startswith('FAIL')]
    print('tts ok',len(res)-len(bad),'fail',len(bad))
    for b in bad[:5]: print('  ',b)
    man=[]
    for it in items:
        raw=f"raw/{it['lesson']}_{it['id']}.mp3"; out=f"site/{it['lesson']}/{it['id']}.mp3"
        os.makedirs(f"site/{it['lesson']}",exist_ok=True)
        if not os.path.exists(raw): continue
        if os.path.exists(out) and os.path.getmtime(out)>=os.path.getmtime(raw):
            pass
        elif not norm(raw,out):
            print('NORMFAIL',raw); continue
        dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',out],capture_output=True,text=True).stdout.strip())
        man.append({'lesson':it['lesson'],'id':it['id'],'text':it['text'],'attr':it['attr'],'cls':it['cls'],
                    'section':it['sec'],'file':f"{it['lesson']}/{it['id']}.mp3",
                    'bytes':os.path.getsize(out),'seconds':round(dur,2)})
    json.dump(man,open('manifest.json','w'),ensure_ascii=False,indent=1)
    open('site/manifest.json','w').write(json.dumps(man,ensure_ascii=False,indent=1))
    print('manifest entries',len(man),'KB',round(sum(m['bytes'] for m in man)/1024,1),
          'seconds',round(sum(m['seconds'] for m in man),1))
if __name__=='__main__':
    main(sys.argv[1] if len(sys.argv)>1 else 'controls_full.json')
