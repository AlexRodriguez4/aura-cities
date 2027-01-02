# Aura: one vertical <city>_v picture is enough; <city>_h (horizontal) is optional
import cv2,numpy as np,json,os,glob,shutil,urllib.request,urllib.parse
def find(city,s):
    for f in glob.glob('*'):
        n,e=os.path.splitext(f)
        if n.lower()==city+'_'+s and e.lower() in('.jpg','.jpeg','.png','.webp'):return f
def crop(i,ratio,cy=.5):
    h,w=i.shape[:2]
    if w/h>ratio:
        nw=int(h*ratio);x=(w-nw)//2;return i[:,x:x+nw]
    nh=int(w/ratio);y=min(max(int(h*cy-nh/2),0),h-nh);return i[y:y+nh]
def layers(a,P):
    a=cv2.resize(crop(a,9/16),(900,1600),interpolation=4)
    e=cv2.Canny(cv2.medianBlur(a,7),60,150).astype(np.float32)/255
    d=cv2.boxFilter(e,-1,(25,41),anchor=(12,0))
    hit=d>.07;hit[:250]=False
    top=np.where(hit.any(0),hit.argmax(0),800).astype(np.float32)
    top=cv2.erode(top[None,:],np.ones((1,61)))[0]
    top=np.clip(top-55,0,1599).astype(int)
    al=np.zeros((1600,900),np.uint8)
    for x,y in enumerate(top):al[y:,x]=255
    al=cv2.GaussianBlur(al,(0,0),9)
    side=lambda i:cv2.copyMakeBorder(i,0,0,94,94,cv2.BORDER_REFLECT)
    full=side(a);al=side(al)
    j=cv2.copyMakeBorder(full,400,0,0,0,cv2.BORDER_REFLECT)
    r=np.clip((460-np.arange(len(j)))/90,0,1)[:,None,None]
    bg=(j*(1-r)+cv2.GaussianBlur(j,(0,0),9)*r).astype(np.uint8)
    A=np.clip(np.arange(len(bg))/300,0,1)[:,None]*np.ones((1,bg.shape[1]))
    fa=np.pad(al,((400,0),(0,0)))
    q=[cv2.IMWRITE_WEBP_QUALITY,80]
    cv2.imwrite(P+'back.webp',np.dstack([bg,(A*255).astype(np.uint8)]),q)
    cv2.imwrite(P+'front.webp',np.dstack([bg,(fa*A).astype(np.uint8)]),q)
    cv2.imwrite(P+'full.jpg',full[400:1500],[1,70])
    c=bg[500:520].mean((0,1));return '#%02x%02x%02x'%(int(c[2]),int(c[1]),int(c[0]))
def widgets(h,P):
    h=crop(h,16/9)
    for n,size,cy in(('s',(400,400),.5),('m',(720,376),.5),('l',(640,640),.5),('w',(720,170),.45),('t',(400,190),.45)):
        cv2.imwrite(P+n+'.jpg',cv2.resize(crop(h,size[0]/size[1],cy),size),[1,88])
def widgets_v(a,P):
    a=crop(a,9/16)
    for n,size,cy in(('s',(400,400),.48),('m',(720,376),.48),('l',(640,640),.5),('t',(400,190),.48)):
        cv2.imwrite(P+n+'.jpg',cv2.resize(crop(a,size[0]/size[1],cy),size),[1,88])
    H=a.shape[0];band=a[int(H*.25):int(H*.68)];w=int(band.shape[1]*170/band.shape[0])
    c=cv2.resize(band,(w,170),interpolation=3).astype(np.float32)
    base=cv2.GaussianBlur(cv2.resize(c,(720,170)),(0,0),16)*.8
    al=np.ones((170,w,1));al[:,:80]=np.linspace(0,1,80)[None,:,None]
    base[:,720-w:]=c*al+base[:,720-w:]*(1-al)
    cv2.imwrite(P+'w.jpg',base.astype(np.uint8),[1,88])
def tall(f):
    i=cv2.imread(f);return i.shape[0]>i.shape[1]
# pictures already in sources with _v and _h swapped: take them back and redo
for f in glob.glob('sources/*_v.*'):
    city=os.path.basename(f).rsplit('_v.',1)[0]
    other=glob.glob('sources/'+city+'_h.*')
    if other and not tall(f) and tall(other[0]):
        for g_ in(f,other[0]):shutil.move(g_,os.path.basename(g_))
L=json.load(open('cities.json',encoding='utf-8'))
names={os.path.splitext(f)[0].lower()[:-2] for f in glob.glob('*') if os.path.splitext(f)[0].lower().endswith(('_v','_h'))}
for city in sorted(names):
    v,h=find(city,'v'),find(city,'h')
    if h and tall(h) and (not v or not tall(v)):v,h=h,v
    if not v:print(city,': need a vertical picture');continue
    name=city.replace('_',' ').title()
    old=[x for x in L if x['id']==city]
    if old:g=[{'latitude':old[0]['ll'][0],'longitude':old[0]['ll'][1]}]
    else:
        g=None
        for attempt in range(3):
            try:g=json.load(urllib.request.urlopen('https://geocoding-api.open-meteo.com/v1/search?count=1&name='+urllib.parse.quote(name),timeout=20)).get('results');break
            except Exception as ex:print(city,': search failed,',ex)
    if not g:print(city,': city not found or no answer, left for next run');continue
    sky=layers(cv2.imread(v),city+'_')
    if h:widgets(cv2.imread(h),city+'_')
    else:widgets_v(cv2.imread(v),city+'_')
    L=[x for x in L if x['id']!=city]+[dict(id=city,n=old[0]['n'] if old else name,ll=[round(g[0]['latitude'],2),round(g[0]['longitude'],2)],sky=sky,bottom=90)]
    os.makedirs('sources',exist_ok=True)
    for f,kind in((v,'v'),(h,'h')):
        if f:shutil.move(f,'sources/'+city+'_'+kind+os.path.splitext(f)[1])
    print('added',name,g[0].get('country'))
json.dump(L,open('cities.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
