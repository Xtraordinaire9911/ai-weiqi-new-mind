# 无人值守流水线: 视频(下载->转写->识谱) -> 按SGF分组合并树 -> KataGo局部分析 -> 合成带解析SGF
import os,sys,subprocess,re,threading,time,traceback
from concurrent.futures import ThreadPoolExecutor
import startnotes
from treesync import tree_fingerprint,check_analysis,check_kp,kp_ident,pos_key,USABLE
from analyze2 import wrong_turns
import sgfcheck,fixtext
from collections import Counter
from wqutil import atomic_write_json,atomic_write_text,read_json,find_ffmpeg,setup_stdio,utf8_env,Log,Manifest,retry_with_backoff,single_instance   # atomic outputs: a kill mid-write must not leave partial files
# Dirs come from env vars when set (tests, another machine); the defaults are the original Windows paths.
HERE=os.path.dirname(os.path.abspath(__file__))   # sibling scripts (tr.py, board.py, analyze2.py) are looked up here, not in a hard coded dir
W=os.environ.get('WEIQI_WORK',r'D:\tmp\work');V=os.environ.get('WEIQI_VID',r'D:\tmp\vid')
PROJ=os.environ.get('WEIQI_PROJ',r'D:\workspace\fun\Weiqi\Weiqi_AI\josekiapp')
SOURCE=os.environ.get('WEIQI_SOURCE','chenlintao');SEASON=int(os.environ.get('WEIQI_SEASON','1500387'))   # uploader folder under data/sources + playlist (season) id
MAXIDX=int(os.environ.get('WEIQI_MAX_IDX','49'))   # groups that contain a later video are skipped (not downloaded yet)
def _find_py():   # interpreter for the child scripts: env, the Python 3.12 this pipeline was built with, else the current one
    if os.environ.get('WEIQI_PY'):return os.environ['WEIQI_PY']
    c=os.path.join(os.environ.get('LOCALAPPDATA',''),'Programs','Python','Python312','python.exe')
    return c if os.path.exists(c) else sys.executable
PY=_find_py()
FF=find_ffmpeg()   # None when missing: stageA reports a clear error instead of an IndexError at import time
def load_sources():
    """(Re)load index.json and plan.json of SOURCE. Returns an error text instead of raising, so importing this module never fails."""
    global IDX,PLAN,vid
    d=os.path.join(PROJ,'data','sources',SOURCE)
    try:IDX=read_json(os.path.join(d,'index.json'));PLAN=read_json(os.path.join(d,'plan.json'))
    except (OSError,ValueError) as e:IDX,PLAN,vid=[],{'merge':{},'series':{}},{};return str(e)
    vid={x['idx']:x for x in IDX if x['season']==SEASON};return ''
SRC_ERR=load_sources()
DL=threading.Semaphore(1)
log=Log(lambda:os.path.join(W,'logs','orch2.log'))   # console + utf-8 file W/logs/orch2.log (survives a cp936 console and restarts)
ENV=utf8_env()   # utf-8 text mode for every child process
def D(i):return os.path.join(W,'v',str(i))   # per video cache dir: v.mp4, t.json (transcript), b.json (board frames)
# ---- 阶段A: 单视频 ----
SLEEP=time.sleep   # indirection so tests can skip the waiting
DL_TRIES=int(os.environ.get('WEIQI_DL_TRIES','4'));DL_BACKOFF=float(os.environ.get('WEIQI_DL_BACKOFF','60'))   # waits 60, 180, 540 s between tries
DL_TIMEOUT=float(os.environ.get('WEIQI_DL_TIMEOUT','1800'));STAGE_TIMEOUT=float(os.environ.get('WEIQI_STAGE_TIMEOUT','7200'))   # a hung child must not hold a pool slot for ever
RETRY_ROUNDS=int(os.environ.get('WEIQI_RETRY_ROUNDS','1'));RETRY_WAIT=float(os.environ.get('WEIQI_RETRY_WAIT','600'))   # second chance for failed videos at the end of a run
FAILED=Manifest(lambda:os.path.join(W,'failed_videos.json'))   # which videos failed, in which stage, and why
class StageError(RuntimeError):
    def __init__(self,stage,msg):super().__init__(msg);self.stage=stage
def tail(b,n=300):   # last bit of a child's stderr as text
    return b.decode('utf-8','replace').strip()[-n:] if b else ''
def failure_reason(err):
    """One line that says why yt-dlp produced no file."""
    m=re.search(r'HTTP Error (\d+)',err)
    if m:return 'HTTP %s%s'%(m.group(1),' (throttled)' if m.group(1) in ('412','429','567') else '')
    lines=[x.strip() for x in err.splitlines() if x.strip()]
    return lines[-1][:200] if lines else 'yt-dlp produced no file and no error text'
def probe_duration(path):
    """Length in seconds from `ffmpeg -i`, None if unreadable. Catches truncated downloads and preview clips."""
    if not FF:return None
    try:r=subprocess.run([FF,'-hide_banner','-i',path],capture_output=True,env=ENV,timeout=60)
    except (OSError,subprocess.TimeoutExpired):return None
    m=re.search(r'Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)',r.stderr.decode('utf-8','replace'))
    return int(m.group(1))*3600+int(m.group(2))*60+float(m.group(3)) if m else None
def download(i):
    """Fetch v.mp4 with backoff between tries. The download slot DL is held only while yt-dlp runs, never while waiting between tries,
    so one throttled video (HTTP 567) cannot block the others, and after DL_TRIES it gives up instead of holding a pool slot for ever."""
    b=vid[i]['bvid'];mp4=os.path.join(D(i),'v.mp4');want=vid[i].get('sec')
    def attempt():
        with DL:
            try:r=subprocess.run([PY,'-m','yt_dlp','-f','bv*[height<=720][vcodec^=avc]+ba/b[height<=720]/b','--merge-output-format','mp4','--ffmpeg-location',os.path.dirname(FF),'--retries','10','-N','1','--sleep-requests','1','-o',mp4,'https://www.bilibili.com/video/'+b],capture_output=True,env=ENV,timeout=DL_TIMEOUT)
            except subprocess.TimeoutExpired:return False,'yt-dlp timed out after %ds'%DL_TIMEOUT
        if os.path.exists(mp4) and os.path.getsize(mp4)>1e6:
            got=probe_duration(mp4)
            if got and want and got<0.8*want:   # truncated, or a different (preview) video
                os.replace(mp4,mp4+'.short');return False,'file too short: %ds, expected %ds'%(got,want)
            return True,''
        return False,failure_reason(r.stderr.decode('utf-8','replace'))
    ok,why=retry_with_backoff(attempt,tries=DL_TRIES,base=DL_BACKOFF,sleep=lambda s:SLEEP(s),log=lambda *a:log('A',i,*a))
    if not ok:raise StageError('download',why)
def child(stage,args):
    """Run a stage script. A failure carries the stage name and the end of its stderr (it used to be captured and dropped)."""
    try:r=subprocess.run(args,capture_output=True,env=ENV,timeout=STAGE_TIMEOUT)
    except subprocess.TimeoutExpired:raise StageError(stage,'timed out after %ds'%STAGE_TIMEOUT)
    if r.returncode:raise StageError(stage,'exit code %d: %s'%(r.returncode,tail(r.stderr)))
def rejected(p):
    """Reason when a stage already rejected this video (<name>.rej.json), so the heavy work is not repeated for the same verdict.
    WEIQI_RETRY_REJECTED=1 ignores old verdicts (after fixing the recogniser, say)."""
    rj=os.path.splitext(p)[0]+'.rej.json'
    if not os.path.exists(rj):return ''
    if os.environ.get('WEIQI_RETRY_REJECTED'):return ''   # ignore, never delete: the old reasons stay readable; a stage that rejects again overwrites them
    return '; '.join(read_json(rj,default={}).get('reasons',['rejected']))
def stageA(i):
    if not FF:raise StageError('setup','ffmpeg not found (set FFMPEG=path)')
    os.makedirs(D(i),exist_ok=True);mp4=os.path.join(D(i),'v.mp4');tj=os.path.join(D(i),'t.json');bj=os.path.join(D(i),'b.json')
    for p in (tj,bj):   # a json left half written by a killed run is moved aside, so its stage runs again
        if os.path.exists(p):read_json(p,default=None,quarantine=True)
    # board first: its layout check is cheap and a video that fails it (other layout) saves the long whisper run
    todo=[(p,stage,cmd) for p,stage,cmd in ((bj,'board',[PY,os.path.join(HERE,'board.py'),mp4,bj,FF]),(tj,'transcribe',[PY,os.path.join(HERE,'tr.py'),mp4,tj])) if not os.path.exists(p)]
    for p,stage,_ in todo:
        why=rejected(p)
        if why:raise StageError(stage,'rejected earlier: '+why)   # before any download: the verdict would be the same
    if todo and not os.path.exists(mp4):download(i)   # nothing to do when both results exist, even if the video file is gone
    for p,stage,cmd in todo:child(stage,cmd)
    log('A done',i,vid[i]['title'])
def process_video(i):
    """stageA that never raises. True when the video is ready; otherwise False, with the reason in the log and in failed_videos.json."""
    try:stageA(i);FAILED.clear(i);return True
    except Exception as e:
        stage=getattr(e,'stage','error');why=str(e) or e.__class__.__name__;v=vid.get(i,{})
        log('A FAIL',i,v.get('title',''),'|',stage,'|',why)
        try:FAILED.record(i,bvid=v.get('bvid'),title=v.get('title'),stage=stage,reason=why[:400])
        except OSError:pass
        return False
# ---- 分组树 (多视频合并) ----
C=18;DT=1/6
def build_tree(vids):
    st=lambda s:frozenset((i,ch) for i,ch in enumerate(s) if ch!='.')
    nodes=[{'pos':frozenset(),'par':None,'mv':None,'v':[],'ch':[],'setup':False}];index={frozenset():0}
    def new(pos,par,mv,t,vi,setup=False):
        nodes.append({'pos':pos,'par':par,'mv':mv,'v':[[t,t+DT,vi]],'ch':[],'setup':setup});nodes[par]['ch'].append(len(nodes)-1);return len(nodes)-1
    for vi,i in enumerate(vids):
        fr=read_json(os.path.join(D(i),'b.json'));cur=None;prevs=None
        for t,s in fr:
            if s is None:continue
            if s==prevs:
                if cur is not None:nodes[cur]['v'][-1][1]=t+DT
                continue
            prevs=s;P=st(s)
            def visit(c):
                v=nodes[c]['v']
                if v and v[-1][2]==vi and t-v[-1][1]<0.5:v[-1][1]=t+DT
                else:v.append([t,t+DT,vi])
            if cur is None:
                if P in index:cur=index[P];visit(cur)
                else:cur=new(P,0,None,t,vi,True);index[P]=cur
                continue
            if P in index:cur=index[P];visit(cur);continue
            order=sorted(range(len(nodes)),key=lambda k:(len(nodes[k]['pos']^P),k!=cur));b=order[0];N=nodes[b]['pos'];add=P-N;rem=N-P
            if len(add)==1 and all(c!=list(add)[0][1] for _,c in rem):cur=new(P,b,list(add)[0],t,vi);index[P]=cur
            else:cur=new(P,0,None,t,vi,True);index[P]=cur
    dw=lambda n:sum(b-a for a,b,_ in n['v'])
    ch=True
    while ch:
        ch=False
        for k,n in enumerate(nodes):
            if k==0 or n.get('dead'):continue
            if any(not nodes[c].get('dead') for c in n['ch']):continue
            if dw(n)<0.5 or (n['setup'] and True):
                n['dead']=True;nodes[n['par']]['ch'].remove(k);ch=True
    out=[]
    for k,n in enumerate(nodes):
        d={'id':k,'par':n['par'],'mv':n['mv'],'v':n['v'],'ch':n['ch'],'dead':n.get('dead',False),'setup':n['setup'],'n':len(n['pos'])}
        d['pos']=''.join(sorted('%s%d'%(c,q) for q,c in n['pos']));out.append(d)
    return out
# ---- 分组合成 SGF ----
L='ABCDEFGHJKLMNOPQRST'
def xy(k):return (18,k-342) if k>=342 else (k%C,k//C)   # point index -> (column, row); the T line, read later, is 342+row so older caches keep their numbers
def kidx(x,y):return 342+y if x==18 else y*C+x
gtp=lambda k:L[xy(k)[0]]+str(19-xy(k)[1]);sg=lambda k:chr(97+xy(k)[0])+chr(97+xy(k)[1])
sg_=lambda m:chr(97+L.index(m[0]))+chr(97+19-int(m[1:]))
CN={'B':'黑','W':'白'}
FIRED=Counter()   # which typo rules fired while merging the current group (written to fixlog_<group>.json)
def fix(t):   # typo dictionary: built in rules + W/fixdict.json, longest first, repeated until stable (see fixtext.py), idempotent
    return fixtext.fixer_for(os.path.join(W,'fixdict.json')).apply(t,FIRED)
def mm(vi,t):return '@%d|%d:%02d'%(vi,t//60,t%60)
def esc(s):return s.replace('\\','\\\\').replace(']','\\]')
def clean_cands(cs):   # keep candidates whose move is a board coordinate; 'pass' or garbage would put an invalid entry into AN[]
    return [dict(m,pv=[x for x in m['pv'] if sgfcheck.GTP.fullmatch(x)]) for m in cs if sgfcheck.GTP.fullmatch(m['m'])]
def drop_other_colour(cands,kids,turn):
    """Forced entries stand for teacher moves, in the order of `kids` ((point, colour) of the live children). A teacher move of
    the side NOT to move (one side played elsewhere) was evaluated with the sign of the wrong side: drop those entries.
    analyze2.py no longer searches such moves, so a point can have fewer forced entries than children (both colours play
    there in different variations): the entries then belong to the children of the side to move."""
    cols={}
    for p,col in kids:cols.setdefault(gtp(p),[]).append(col)
    forced=Counter(m['m'] for m in cands if m.get('f'))
    owner={p:(c if len(c)<=forced[p] else [x for x in c if x==turn]) for p,c in cols.items()}   # colours of the forced entries, per point
    out=[]
    for m in cands:
        if m.get('f') and owner.get(m['m']) and owner[m['m']].pop(0)!=turn:continue
        out.append(m)
    return out
DUMP=[]
# Credit header for every generated SGF root: AP (application), CP (copyright and license line) and SO (source), so the credit travels with the file. Keep the wording in sync with NOTICE.md and tools/build.ps1.
REPO_URL='https://github.com/Xtraordinaire9911/ai-weiqi-new-mind'
CREDIT_CP='Based on ai-weiqi-new-mind by Xtraordinaire9911 ('+REPO_URL+'), licensed under PolyForm Noncommercial 1.0.0 (code) and CC BY-NC-SA 4.0 (data and docs). The teacher commentary text belongs to %s and is not covered by these licenses.'   # %s = the teacher of this source (plan.json name)
def credit_props():
    try:ver=open(os.path.join(PROJ,'VERSION'),encoding='utf-8').read().strip()
    except OSError:ver='unknown'
    return 'AP[%s]CP[%s]SO[%s]'%(esc('ai-weiqi-new-mind:'+ver),esc(CREDIT_CP%(PLAN.get('name') or SOURCE)),esc(REPO_URL))
def merge(N,A,vids,name,summ='',KP={},textmove=None):
    DUMP.clear();FIRED.clear()   # a failed merge of an earlier group must not leak its nodes into this group's kpin dump
    T=[read_json(os.path.join(D(i),'t.json')) for i in vids]
    TF=[]   # per video: True when a reviewed transcript (t_fix.json, same segments and times as t.json) replaces the raw one; the typo dictionary is not run on it
    for vi,i in enumerate(vids):
        tf=read_json(os.path.join(D(i),'t_fix.json'),default=None)
        ok=isinstance(tf,list) and len(tf)==len(T[vi]) and all(isinstance(a,dict) and abs(a.get('s',-1)-b['s'])<1e-6 and isinstance(a.get('t'),str) for a,b in zip(tf,T[vi]))
        if tf is not None and not ok:log('B WARN',name,'t_fix.json of video',i,'does not match its t.json (segments or times differ), raw transcript used')
        if ok:T[vi]=tf
        TF.append(ok)
    IV=sorted((a,b,k,vi) for k,n in enumerate(N) if not n['dead'] for a,b,vi in n['v'])
    SEG={}
    for vi,tt in enumerate(T):
        ivs=[x for x in IV if x[3]==vi]
        for q,s in enumerate(tt):
            t=s['s']+.3;best=None
            for a,b,k,_ in ivs:
                if a<=t:best=k
                else:break
            SEG.setdefault(best,[]).append((vi,q))
    for a,b in (textmove or {}).items():   # reviewed: this text was said about another node (apply_treefix)
        if a in SEG:SEG[b]=sorted(SEG.get(b,[])+SEG.pop(a))
    live=lambda k:sorted([c for c in N[k]['ch'] if not N[c]['dead']],key=lambda c:min(a for a,_,v in N[c]['v']))
    def teacher(k):
        sg_l=SEG.get(k,[]);
        if not sg_l:return '',None
        txt=[];first=None
        for vi,q in sg_l:
            if first is None:first=(vi,T[vi][q]['s'])
            txt.append((TF[vi],T[vi][q]['t'].strip()))
        if not any(f for f,_ in txt):return fix(''.join(t for _,t in txt)),first   # raw transcripts only: as before, the dictionary runs on the joined text
        return ''.join(t if f else fix(t) for f,t in txt),first
    def ai(k):
        a=A.get('%d'%k)
        if not a or 'cand' not in a:return '',''
        c0=drop_other_colour(clean_cands(a['cand']),[N[x]['mv'] for x in N[k]['ch'] if not N[x]['dead'] and N[x]['mv']],a['turn'])
        if not c0:return '',''
        forced={m['m'] for m in c0 if m.get('f')};c0=[m for m in c0 if m.get('f') or m['m'] not in forced]   # one entry per point: the forced search of the teacher's move replaces the few-visit one, else board and list showed different losses
        srch=[m for m in c0 if not m.get('f')];tv=max([m['v'] for m in srch] or [1])
        c=[m for m in c0 if m.get('f') or m['v']>=max(5,.08*tv)] or c0[:1]
        # Raw priors are shares of the whole board policy: with open corners elsewhere every local move had about 0 and the viewer showed 先验 0%. Store the share among the local candidates instead.
        ps=sum(m['p'] for m in c if not m.get('f') and m['p']>0);c=[dict(m,p=m['p']/ps) if ps>0 and m['p']>=0 else m for m in c]
        best=max(c,key=lambda m:m['s']);c=sorted(c,key=lambda m:-m['s']);ls=[]
        # The list used to be cut at the first 10 (6 in the text) by score, which dropped teacher moves ranked lower (548 of 6211 unscored). Teacher moves of the side to move always stay, forced or searched.
        tm={gtp(N[x]['mv'][0]) for x in live(k) if N[x]['mv'] and N[x]['mv'][1]==a['turn']}
        top=lambda n:c[:n]+[m for m in c[n:] if m.get('f') or m['m'] in tm]
        def cs(m):return "⟨%s⟩%s"%(m['m'],"最优" if m is best else "%+.1f目"%(m['s']-best['s']))+("(老师走的)" if m.get('f') else "")
        ls.append("【AI局部评估】%s先。只在本定式涉及的区域内搜索,不看全盘胜率;数字=比局部最优差几目(0最优,越负越差)。局部最优⟨%s⟩;候选: "%(CN[a['turn']],best['m'])+' '.join(cs(m)+("/先验%d%%"%round(m['p']*100) if m['p']>=0 else "") for m in top(6)))
        ls.append('最优变化 ⟨'+' '.join(best['pv'])+'⟩')
        for ch in live(k):
            if N[ch]['mv'] is None:continue
            m=gtp(N[ch]['mv'][0]);cm=next((x for x in c if x['m']==m),None)
            if N[ch]['mv'][1]!=a['turn']:ls.append('视频变化⟨%s⟩:这是%s棋的着法,这里按%s先分析,未评估'%(m,CN[N[ch]['mv'][1]],CN[a['turn']]));continue
            ls.append('视频变化⟨%s⟩:'%m+(("就是AI局部最优" if cm is best else "比局部最优差%.1f目"%(best['s']-cm['s'])) if cm else "区域外着法(脱先/他处),未评估"))
        b=A.get('%d_0'%k)
        if b and 'cand' in b and b['cand'] and b.get('turn')==a['turn']:   # the control run drops moves outside the region, so it can be for the other side; its best move is then not comparable
            bc=[m for m in b['cand'] if m['v']>=max(5,.08*max(x['v'] for x in b['cand']))] or b['cand'][:1];nb=max(bc,key=lambda m:m['s'])
            ls.append("【周边子力影响】去掉区域外的子力后,局部最优为⟨%s⟩;带着外围子力时为⟨%s⟩"%(nb['m'],best['m'])+(" → 结论一致,外围影响小" if nb['m']==best['m'] else " → 外围子力改变了选择,需结合周边配置判断"))
        return chr(10).join(ls),';'.join("%s:%.1f:%.2f:%d:%d:%s"%(sg_(m['m']),m['s']-best['s'],m['p'],round(m['wr']*100),m['v'],' '.join(m['pv'])) for m in top(10))
    def body(k):
        """Properties of node k without the leading ';' and without children: (move or setup + PL, text, AI text, AN)."""
        n=N[k];s=''
        if n['mv']:s+='%s[%s]'%(n['mv'][1],sg(n['mv'][0]))
        elif k:
            st={'B':[],'W':[],'E':[]}
            own={int(t_[1:]):t_[0] for t_ in re.findall(r'[BW]\d+',n['pos'])}
            up={} if n['par'] in (0,None) else {int(t_[1:]):t_[0] for t_ in re.findall(r'[BW]\d+',N[n['par']]['pos'])}   # below a move: only the difference (AE takes stones away)
            for q,c in own.items():
                if up.get(q)!=c:st[c].append(sg(q))
            st['E']=[sg(q) for q in up if q not in own]
            s+=''.join('A%s'%c+''.join('[%s]'%p for p in v) for c,v in st.items() if v)
        t,f=teacher(k);txt=''
        aitxt,an=ai(k) if k else ('','')   # node 0 is the empty board: a local search there only compares empty corners (目外 showed "R15 best"), so no AI text
        aa=A.get('%d'%k)
        if k and aa and 'turn' in aa:s+='PL[%s]'%aa['turn']
        if n.get('label'):s+='N[%s]'%esc(n['label'])
        if not n['mv'] and k and n['par']==0:
            stt=re.findall(r'([BW])(\d+)',n['pos']);txt+='【起手局面】'+' '.join(('黑' if c=='B' else '白')+gtp(int(q)) for c,q in stt)+chr(10)
        if t and len(t)>=60:
            pth=[];q=k
            while q:
                if N[q]['mv']:pth.append(N[q]['mv'][1]+gtp(N[q]['mv'][0]))
                q=N[q]['par']
            DUMP.append({'id':k,'path':' '.join(reversed(pth)),'text':t,'nch':len(live(k))})
        if k==0 and summ:txt+=summ+'\n'
        if t:txt+='【老师讲解 %s】%s\n'%(mm(*f),t)
        elif n['mv'] and n['v']:txt+=mm(n['v'][0][2],n['v'][0][0])+'\n'
        if KP.get(str(k)):txt+='【要点与考量】'+fix(KP[str(k)])+chr(10)
        return s,txt,aitxt,an
    def start_desc(c):   # one start of the group, for the overview on the empty root
        if N[c].get('label'):return N[c]['label']
        if N[c]['mv']:return '空棋盘起 %s%s'%(CN[N[c]['mv'][1]],gtp(N[c]['mv'][0]))
        stt=re.findall(r'([BW])\d+',N[c]['pos']);nb=stt.count('B')
        return '摆好的局面(黑%d子 白%d子)'%(nb,len(stt)-nb)
    def node(k,head=False,pre=''):
        s,txt,aitxt,an=body(k)
        if pre:   # text of the empty root folded into its only child: after the start position line, before the child's own text
            i=txt.find('\n')+1 if txt.startswith('【起手局面】') else 0
            txt=txt[:i]+pre+txt[i:]
        ch=live(k)
        if k==0 and len(ch)>=2:txt+='【本组起手】视频里有%d个起手,在右侧"变化"列表里选择进入: '%len(ch)+' / '.join('%d. %s'%(i+1,start_desc(c)) for i,c in enumerate(ch))+'\n'
        txt+=aitxt
        s=('' if head else ';')+s
        if txt.strip():s+='C[%s]'%esc(txt.strip())
        if an:s+='AN[%s]'%an
        if len(ch)==1:return s+node(ch[0])
        return s+''.join('('+node(c)+')' for c in ch)
    ch0=live(0)
    if len(ch0)==1 and not N[ch0[0]]['mv']:   # a single start position goes into the root node itself, so a viewer opens on it instead of on an empty board whose only "move" is a setup
        top=node(ch0[0],head=True,pre=body(0)[1])
    else:top=node(0,head=True)
    return '(;GM[1]FF[4]CA[UTF-8]SZ[19]KM[6.5]GN[%s]PC[%s]%s%s)'%(esc(name),esc((PLAN.get('name') or SOURCE)+' '+' '.join(vid[i]['bvid'] for i in vids)),credit_props(),top)   # GN/PC are escaped like every other text value; credit_props() escapes its own values
# ---- 阶段B: 分组 ----
def sgf_path(name):   # data/sgf/<uploader>/<series>/<group>.sgf; the series folder name comes from plan.json
    return os.path.join(PROJ,'data','sgf',SOURCE,PLAN['series'][str(SEASON)],name+'.sgf')
def validate_plan():
    """Problems in index.json / plan.json that would otherwise show up much later as a KeyError or a stray file. Every new uploader brings its own pair of files."""
    ser=str(SEASON);bad=[]
    merge_=PLAN.get('merge',{}).get(ser)
    if merge_ is None:return ['plan.json has no merge list for season %s'%ser]
    if ser not in PLAN.get('series',{}):bad.append('plan.json has no series name for season %s'%ser)
    names={}
    n_idx=sum(1 for x in IDX if x['season']==SEASON)
    if n_idx!=len(vid):bad.append('index.json has %d entries for season %s but only %d different idx values'%(n_idx,ser,len(vid)))
    for name,idxs in merge_:
        if safe_name(name)!=name or not name.strip():bad.append('group name %r is not a usable file name (these characters are not allowed: \\ / : * ? " < > |)'%name)
        if name in names:bad.append('group name %r appears twice'%name)
        names[name]=1
        for i in idxs:
            if i not in vid:bad.append('group %r: video %s is not in index.json for season %s'%(name,i,ser))
            elif not vid[i].get('bvid'):bad.append('video %s has no bvid in index.json'%i)
    return bad
def groups():
    if SRC_ERR:raise RuntimeError('cannot read index.json/plan.json: '+SRC_ERR)
    bad=validate_plan()
    if bad:raise RuntimeError('plan.json does not fit index.json:\n  '+'\n  '.join(bad))
    out,skipped=[],[]
    for name,idxs in PLAN['merge'][str(SEASON)]:
        if any(x>MAXIDX for x in idxs):skipped.append(name);continue
        out.append((name,idxs))
    if skipped:log('groups left out because they contain a video above WEIQI_MAX_IDX=%d: %s'%(MAXIDX,', '.join(skipped)))   # silent before
    return out
def sgf_decision(path,sgf,force=False):
    """May sgf replace the file at path? Not when it is invalid or poorer than the file already there (fewer nodes, less AI data or notes). Returns (ok, reasons)."""
    bad=sgfcheck.validate(sgf)
    if bad:return False,['new sgf is invalid: '+'; '.join(bad[:3])]
    if not os.path.isdir(os.path.dirname(path)):return False,['target folder does not exist: '+os.path.dirname(path)]   # a wrong path must not create stray files
    if os.path.exists(path) and not force:
        with open(path,encoding='utf-8-sig') as f:old=f.read()
        if not sgfcheck.validate(old):   # a damaged old file may be replaced, a good one only by an equal or richer one
            why=sgfcheck.worse(sgfcheck.metrics(sgf),sgfcheck.metrics(old))
            if why:return False,['would lose data: '+', '.join(why)]
    return True,[]
def write_sgf(path,sgf,force=False):
    """sgf_decision, then an atomic write when it says yes. Returns (written, reasons)."""
    ok,why=sgf_decision(path,sgf,force)
    if ok:atomic_write_text(path,sgf)
    return ok,why
ANALYZE_TIMEOUT=float(os.environ.get('WEIQI_ANALYZE_TIMEOUT','21600'))   # seconds; a hung analysis must not block the pipeline for ever
def run_analysis(base,a2,safe):
    """Run analyze2.py for one group. Its output goes to W/logs/analyze_<group>.log (it used to be captured and thrown away, so progress was invisible)
    and a failure is reported. Progress with ETA is also in <a2>.progress.log; an interrupted run resumes from <a2>.part next time."""
    lp=os.path.join(W,'logs','analyze_%s.log'%safe);os.makedirs(os.path.dirname(lp),exist_ok=True)
    try:
        with open(lp,'ab') as lf:
            r=subprocess.run([PY,os.path.join(HERE,'analyze2.py'),base+'.n.json',a2,'220','100'],stdout=lf,stderr=subprocess.STDOUT,env=ENV,timeout=ANALYZE_TIMEOUT)
        if r.returncode:log('B WARN analyze2 exit code',r.returncode,'- see',lp)
    except subprocess.TimeoutExpired:log('B WARN analyze2 timed out after',ANALYZE_TIMEOUT,'s, the checkpoint is kept and the next run continues')
    except OSError as e:log('B WARN cannot run analyze2:',e)
def safe_name(name):return re.sub(r'[\\/:*?"<>|]','',name)   # group name -> file name part
def _pos_play(pos,p,col):
    """Position string (as in the tree) after col plays point p, captures included. None for an occupied point or a suicide."""
    bd={int(t[1:]):t[0] for t in re.findall(r'[BW]\d+',pos)}
    if p in bd:return None
    bd[p]=col
    nbs=lambda q:[kidx(a,b) for a,b in ((xy(q)[0]+1,xy(q)[1]),(xy(q)[0]-1,xy(q)[1]),(xy(q)[0],xy(q)[1]+1),(xy(q)[0],xy(q)[1]-1)) if 0<=a<=18 and 0<=b<19]
    def libs(q):
        c,seen,st,lib=bd[q],{q},[q],False
        while st:
            u=st.pop()
            for v in nbs(u):
                if v not in bd:lib=True
                elif bd[v]==c and v not in seen:seen.add(v);st.append(v)
        return seen,lib
    for v in nbs(p):
        if bd.get(v) not in (None,col):
            g,l=libs(v)
            if not l:
                for u in g:del bd[u]
    if not libs(p)[1]:return None
    return ''.join(sorted('%s%d'%(c,q) for q,c in bd.items()))
def apply_treefix(N,name,idxs):
    """Corrections found by checking the SGF against the video (W/treefix_<group>.json), applied to the tree build_tree made.
    Every op names a node id and the pos key that node had when the op was written. The pos key decides: a position is
    one node of the tree, so when the id now holds another position (the group got other videos, other build code) the
    op goes to the node with that pos key, and an op whose position is gone is skipped with a warning. Ops:
      dead     the node and everything below it is not part of the lesson (junk start position, misread branch)
      move     the move of the node is wrong: mv=[point, colour]; the positions below it are replayed
      text_to  the teacher text that lands on node id belongs to node 'to' (returned for merge)
      append   moves the board reader missed after node id: moves=[[point, colour, video idx (index.json), seconds], ...]
      graft    node id (a start position the reader set up by mistake, e.g. two stones placed between two frames) is
               really the position after node 'under' plus the optional moves: its continuation is hung there.
               Only done when the positions are equal (t=true: equal except on the T line, for a video read without it); video spans of node id move along, so its teacher text follows.
      label    name of the variation that starts at node id (text), written as SGF N[] and listed by the viewer
      insert   moves the board reader missed just BEFORE node id (e.g. a throw-in captured at once): they go between its
               parent and it, and the positions below are replayed
      reparent node id and everything below it hang under node 'under' (a reply that belongs to another move); replayed
      time     the video moment of node id is t seconds (video idx vi): a span read in the wrong part of the video
      fold     the moves from node 'into' (a start position) down to node id were the teacher arranging the board: 'into'
               gets the position of id, the children of id hang under it, the nodes in between are dropped
      setup    node id is a position the teacher arranged (a hypothetical swap), not a move: it is written as a set-up
               (AB/AW/AE against its parent) and the next move may be of either colour
    Ops are applied in file order and each is located just before it is applied, so an op may name a node an earlier op
    made (by its pos key); append/graft add nodes at the end of N, so earlier ids never change."""
    F=read_json(os.path.join(W,'treefix_'+safe_name(name)+'.json'),default=None)
    if not isinstance(F,dict):return {}
    OPS=('dead','move','text_to','append','graft','label','insert','reparent','time','fold','setup')
    def where(i,g):   # node id for (id, guard): the id itself while it still holds that position, else the node that does
        if isinstance(i,int) and 0<=i<len(N) and not N[i]['dead'] and pos_key(N[i])==g:return i
        return next((n['id'] for n in N if not n['dead'] and pos_key(n)==g),None)
    def resolve(o):   # the op with its node ids located in the tree as it is now; None when it does not fit
        if not isinstance(o,dict) or o.get('op') not in OPS:
            log('B WARN',name,'treefix op unknown, skipped:',o);return None
        o=dict(o,id=where(o.get('id'),o.get('guard')))
        for k in ('under','to','into'):
            if k in o or 'guard_'+k in o:o[k]=where(o.get(k),o.get('guard_'+k))
        if o['op'] in ('append','graft','insert'):
            if any(m[2] not in idxs for m in o.get('moves',[])):
                log('B WARN',name,'treefix op names a video that is not in this group, skipped:',o);return None
            o['moves']=[[m[0],m[1],idxs.index(m[2]),m[3]] for m in o.get('moves',[])]
        if o['op']=='time' and o.get('vi',idxs[0]) not in idxs:
            log('B WARN',name,'treefix op names a video that is not in this group, skipped:',o);return None
        need={'graft':'under','reparent':'under','text_to':'to','fold':'into'}.get(o['op'])
        if o['id'] is None or (need and o.get(need) is None):
            log('B WARN',name,'treefix op does not fit the tree, skipped:',o);return None
        return o
    good=0
    tm={}
    def below(k):
        st,out=[k],[]
        while st:u=st.pop();out.append(u);st.extend(N[u]['ch'])
        return out
    def extend(par,moves):   # play moves after par, reusing a child that already has the move; None if a move is illegal
        for p,col,vi,t in moves:
            nxt=next((c for c in N[par]['ch'] if not N[c]['dead'] and N[c]['mv'] and list(N[c]['mv'])==[p,col]),None)
            if nxt is None:
                pos=_pos_play(N[par]['pos'],p,col)
                if pos is None:return None
                nxt=len(N);N.append({'id':nxt,'par':par,'mv':[p,col],'v':[[t,t+DT,vi]],'ch':[],'dead':False,'setup':False,'n':len(re.findall(r'[BW]',pos)),'pos':pos})
                N[par]['ch'].append(nxt)
            par=nxt
        return par
    def replay(k):   # positions of k and everything below it after a change above them; an illegal move drops its subtree
        for u in below(k):
            if N[u]['dead'] or not N[u]['mv']:continue
            np_=_pos_play(N[N[u]['par']]['pos'],*N[u]['mv'])
            if np_ is None:
                log('B WARN',name,'treefix: the move of node',u,'is illegal after the correction, its subtree is dropped')
                for w in below(u):N[w]['dead']=True
                continue
            N[u]['pos']=np_
    for o in F.get('ops',[]):
        o=resolve(o)
        if o is None:continue
        good+=1;k=o['id']
        if o['op']=='dead':
            for u in below(k):N[u]['dead']=True   # the whole subtree: region() and branch_nodes() look at each node's own flag
        elif o['op']=='text_to':tm[k]=o['to']
        elif o['op']=='label':N[k]['label']=str(o.get('text',''))[:24]   # name of the variation (SGF N[]); not part of the fingerprint, so no new analysis
        elif o['op']=='append':
            if extend(k,o.get('moves',[])) is None:log('B WARN',name,'treefix append after node',k,'has an illegal move, stopped there')
        elif o['op']=='graft':
            last=extend(o['under'],o.get('moves',[]))
            noT=lambda s:[q for q in re.findall(r'[BW]\d+',s) if int(q[1:])<342]
            same=last is not None and (N[last]['pos']==N[k]['pos'] or bool(o.get('t')) and noT(N[last]['pos'])==noT(N[k]['pos']))   # a video read without the T line lacks those stones in its start positions
            if not same:
                log('B WARN',name,'treefix graft of node',k,'under',o['under'],'skipped: the positions differ');continue
            for c in N[k]['ch']:N[c]['par']=last;N[last]['ch'].append(c)
            if N[last]['pos']!=N[k]['pos']:
                for c in N[k]['ch']:replay(c)   # give the T line stones to the continuation
            N[last]['v']=sorted(N[last]['v']+N[k]['v']);N[k]['ch']=[];N[k]['v']=[];N[k]['dead']=True
        elif o['op']=='insert':
            par=N[k]['par'];last=par
            for p,col,vi,t in o.get('moves',[]):
                pos=_pos_play(N[last]['pos'],p,col)
                if pos is None:last=None;break
                nn=len(N);N.append({'id':nn,'par':last,'mv':[p,col],'v':[[t,t+DT,vi]],'ch':[],'dead':False,'setup':False,'n':len(re.findall(r'[BW]',pos)),'pos':pos})
                N[last]['ch'].append(nn);last=nn
            if last is None or last==par:
                log('B WARN',name,'treefix insert before node',k,'has an illegal move, skipped');continue
            N[par]['ch'].remove(k);N[last]['ch'].append(k);N[k]['par']=last
            replay(k)
        elif o['op']=='reparent':
            u=o['under']
            if u in below(k):log('B WARN',name,'treefix reparent of node',k,'under its own subtree, skipped');continue
            N[N[k]['par']]['ch'].remove(k);N[u]['ch'].append(k);N[k]['par']=u
            replay(k)
        elif o['op']=='time':
            N[k]['v']=[[float(o['t']),float(o['t'])+DT,idxs.index(o.get('vi',idxs[0]))]]
        elif o['op']=='fold':
            s_=o['into'];path=[];q=k
            while q is not None and q!=s_:path.append(q);q=N[q]['par']
            if q!=s_:log('B WARN',name,'treefix fold: node',s_,'is not above node',k,'- skipped');continue
            N[s_]['pos']=N[k]['pos']
            for q in path:N[q]['dead']=True;N[s_]['v']=sorted(N[s_]['v']+N[q]['v'])
            N[s_]['ch']=[c for c in N[s_]['ch'] if c not in path]
            for c in N[k]['ch']:N[c]['par']=s_;N[s_]['ch'].append(c);N[c]['dead']=False
            N[k]['ch']=[]
            for c in list(N[s_]['ch']):replay(c)
        elif o['op']=='setup':
            N[k]['mv']=None;N[k]['setup']=True
        else:
            N[k]['mv']=[int(o['mv'][0]),o['mv'][1]]
            replay(k)
    if good:log('B',name,'treefix applied:',good,'of',len(F.get('ops',[])),'ops')
    return tm
def stageB(name,idxs,visits=150,force=False,planned=None,dry=False):
    """Build one group. dry=True does everything in memory and writes nothing (not even caches): it only says what would happen to the SGF."""
    safe=safe_name(name);base=os.path.join(W,'g_'+safe)
    put=lambda f,*a,**k:None if dry else f(*a,**k)   # every write goes through this
    rep={'group':name,'videos':list(idxs),'time':time.strftime('%Y-%m-%d %H:%M:%S')}   # one status record per group: status_<group>.json
    if planned and set(planned)-set(idxs):   # some videos of the group failed: the SGF is built from the rest and rebuilt when they arrive
        rep['missing_videos']=sorted(set(planned)-set(idxs));log('B WARN',name,'is partial, missing videos',rep['missing_videos'])
    N=build_tree(idxs);tmove=apply_treefix(N,name,list(idxs));fp=tree_fingerprint(N);put(atomic_write_json,base+'.n.json',N)
    rep.update(tree_fp=fp,nodes=sum(1 for n in N if not n['dead']))
    # --- analysis: it must belong to exactly this tree, otherwise redo it (or leave the AI part out); never merge a mismatch
    a2=base+'.a2.json'
    A=read_json(a2,default=None);st,msg=check_analysis(N,A)   # explicit utf-8; a damaged file reads as missing
    if st not in USABLE and not os.environ.get('NOAN') and not dry:
        if st!='missing':log('B',name,'analysis is',st,'-',msg,'-> running it again');os.replace(a2,a2+'.stale')   # keep the old file for inspection, it is never merged
        run_analysis(base,a2,safe)
        A=read_json(a2,default=None);st,msg=check_analysis(N,A)
    if st not in USABLE:
        if st!='missing':log('B WARN',name,'analysis not used:',st,msg)
        A={}
    elif st=='legacy':log('B WARN',name,msg)
    rep['analysis']={'status':st,'message':msg}
    bad=wrong_turns(N,A) if st in USABLE else []   # incident 12: a set-up position analysed for the other side would show candidates of the wrong colour
    if bad:rep['analysis']['wrong_turns']=bad;log('B WARN',name,'analysis of',len(bad),'set-up node entries is for the wrong side to move',bad[:8],'- run wq.py fix-setup-turns')
    # --- key point notes (kp): same rule. A kp file without _meta that is newer than the last kpin dump was written from that dump.
    sp=os.path.join(W,'summary_%s.md'%safe);summ=open(sp,encoding='utf-8').read() if os.path.exists(sp) else ''
    kp=os.path.join(W,'kp_'+safe+'.json');side=os.path.join(W,'kpin_'+safe+'.meta.json')
    KPraw=read_json(kp,default=None);sc=read_json(side,default=None)
    ident=sc if isinstance(KPraw,dict) and '_meta' not in KPraw and isinstance(sc,dict) and os.path.getmtime(kp)>=os.path.getmtime(side) else None
    KP,kst,kmsg,stamp=check_kp(N,KPraw,ident,strict=bool(os.environ.get('WEIQI_STRICT')))
    if stamp:KPraw['_meta']=stamp;put(atomic_write_json,kp,KPraw,ensure_ascii=False)   # remember which tree the notes were written for
    if kst not in ('ok','missing'):log('B WARN',name,'key points:',kst,kmsg)
    rep['key_points']={'status':kst,'message':kmsg,'notes':len(KP)}
    if not os.path.exists(os.path.join(W,'fixdict.json')):log('B WARN',name,'no fixdict.json in',W,'- only the built in typo rules are used')
    sgf=merge(N,A,idxs,name,summ,KP,tmove)
    # per move notes in our own words and the start position folded into the root (startnotes.py, user demand 2026-12-05)
    sgf=startnotes.finish(sgf,startnotes.load_notes(startnotes.notes_path(PROJ,SOURCE,PLAN['series'][str(SEASON)],safe)),log=lambda *a:log('B',name,*a))
    rep['key_points']['wanted']=len(DUMP)   # nodes with enough teacher text to deserve a note (the kpin dump)
    if len(DUMP) and len(KP)<0.5*len(DUMP):log('B WARN',name,'only',len(KP),'key point notes for',len(DUMP),'nodes that have teacher text - was the kp file written?')
    if isinstance(A.get('_meta'),dict) and A['_meta'].get('errors'):rep['analysis']['errors']=A['_meta']['errors'];log('B WARN',name,A['_meta']['errors'],'analysis queries returned an error')
    put(atomic_write_json,os.path.join(W,'fixlog_'+safe+'.json'),dict(FIRED.most_common()),ensure_ascii=False,indent=1)   # which typo rules fired, for review
    log('B typo rules fired',sum(FIRED.values()),'times; most used:',fixtext.top(FIRED));FIRED.clear()
    put(atomic_write_json,os.path.join(W,'kpin_'+safe+'.json'),DUMP[:],ensure_ascii=False);DUMP.clear()
    put(atomic_write_json,side,kp_ident(N))   # which tree this kpin dump describes (used to place the kp notes written from it)
    force=force or bool(os.environ.get('WEIQI_FORCE'))
    if dry:
        done,why=sgf_decision(sgf_path(name),sgf,force)
        log('DRY RUN',name,'-> would',('write' if done else 'REFUSE'),sgf_path(name),'| new',sgfcheck.metrics(sgf),'|','; '.join(why))
        return done
    done,why=write_sgf(sgf_path(name),sgf,force=force)
    if not done:   # keep the candidate so the work is not lost, and say loudly why the old file stays
        os.makedirs(os.path.join(W,'rejected'),exist_ok=True);atomic_write_text(os.path.join(W,'rejected',safe+'.sgf'),sgf)
        log('B REFUSED',name,'; '.join(why),'| existing SGF kept, candidate saved in',os.path.join(W,'rejected'),'| WEIQI_FORCE=1 overrides')
    rep['sgf']=dict(sgfcheck.metrics(sgf),written=done,reasons=why)
    atomic_write_json(os.path.join(W,'status_'+safe+'.json'),rep,ensure_ascii=False,indent=1)
    log('B done' if done else 'B NOT written',name,rep['nodes'],'nodes',len(sgf),'chars; analysis',st,'; key points',kst)
    return done
def run_pipeline(workers=2):
    G=groups()
    dur={x['idx']:x.get('sec',0) for x in IDX if x['season']==SEASON}   # a missing length must not stop the run
    gp=sorted(G,key=lambda g:(g[0]!='小目-小飞挂-二间高夹',-sum(dur[i] for i in g[1])))   # 总时长长的优先
    order=[i for _,ix in gp for i in ix]
    ready={};ev=threading.Condition();built={}
    def runA(i):
        ok=False
        try:ok=process_video(i)
        finally:   # always report back, whatever happened, or stageB would wait for this video for ever
            with ev:ready[i]=int(ok);ev.notify_all()
    pool=ThreadPoolExecutor(workers)
    for i in order:pool.submit(runA,i)
    def build(name,idxs):
        use=[i for i in idxs if ready.get(i)]
        if not use:log('B skip',name,': no video of this group is ready');return
        if tuple(use)==built.get(name):return   # nothing new since the last build
        try:stageB(name,use,planned=idxs);built[name]=tuple(use)
        except Exception:log('B FAIL',name,traceback.format_exc()[-300:])
    for name,idxs in gp:
        with ev:
            while not all(i in ready for i in idxs):ev.wait(30)
        build(name,idxs)
    for rd in range(RETRY_ROUNDS):   # throttling usually clears: failed videos get another go after a pause, then their groups are rebuilt
        bad=[i for i in order if not ready.get(i)]
        if not bad:break
        log('retry round',rd+1,':',len(bad),'videos failed, waiting',RETRY_WAIT,'s');SLEEP(RETRY_WAIT)
        for i in bad:ready[i]=int(process_video(i))
        for name,idxs in gp:build(name,idxs)
    pool.shutdown()
    left=[i for i in order if not ready.get(i)]
    log('ALL DONE'+(' - videos still failing: %s, see %s'%(left,os.path.join(W,'failed_videos.json')) if left else ''))
    return built
if __name__=='__main__':
    setup_stdio()
    lock=None if os.environ.get('WEIQI_NO_LOCK') else single_instance(os.path.join(W,'orch2.lock'))   # held until the process ends
    if not os.environ.get('WEIQI_NO_LOCK') and lock is None:
        log('another orch2.py is already running (lock',os.path.join(W,'orch2.lock'),'), not starting a second one. WEIQI_NO_LOCK=1 skips this check.');sys.exit(1)
    run_pipeline()
