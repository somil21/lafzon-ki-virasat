import os,requests,json,time,subprocess,re
from pathlib import Path
T=os.environ["META_PAGE_TOKEN"]; ig=os.environ["IG_USER_ID"]; V="v26.0"; G=f"https://graph.facebook.com/{V}"
IDS="2558053764283667 568078901613288 776168433866270 731673250968790 307701300163557 188875724302808 649135317201397 823145229909724 2477944699150252 296861997666070 1865075520297369 939717763698418 2642477249306453 5513486825393122 1734047013607812 280826401324037 316845951227069 422257070044002 1085899805683756 969464239907446 660422822215819 2901292166597584 1021797429437962 682087063881321 1229430497490737 1003020765592419".split()
for i in IDS:
    j=requests.get(f"{G}/{i}",params={"user_id":ig,"access_token":T},timeout=60).json()
    a=j.get("audio",j); a=a[0] if isinstance(a,list) else a
    u=a.get("download_url"); lv=[]
    if u:
        open("/tmp/x","wb").write(requests.get(u,timeout=60).content)
        for s in range(0,9,1):
            o=subprocess.run(["ffmpeg","-ss",str(s),"-t","1","-i","/tmp/x","-af","volumedetect","-f","null","-"],capture_output=True,text=True).stderr
            m=re.search(r"mean_volume: (\S+)",o); lv.append(round(float(m[1])) if m else None)
    print("Q|",i,a.get("title"),"|",a.get("display_artist"),"|",lv, "" if a.get("title") else str(j)[:200])
v=requests.get("https://github.com/somil21/lafzon-ki-virasat/releases/download/media/dagh-001_yt.mp4",timeout=120).content
def cont(extra):
    r=requests.post(f"{G}/{ig}/media",data={"media_type":"REELS","caption":"test","upload_type":"resumable","access_token":T,**extra},timeout=100).json()
    if "id" not in r: return r
    u=requests.post(f"https://rupload.facebook.com/ig-api-upload/{V}/{r['id']}",headers={"Authorization":f"OAuth {T}","offset":"0","file_size":str(len(v)),"Content-Type":"application/octet-stream"},data=v,timeout=300)
    for _ in range(20):
        s=requests.get(f"{G}/{r['id']}",params={"fields":"status_code,status","access_token":T},timeout=60).json()
        if s.get("status_code") in("FINISHED","ERROR"): break
        time.sleep(6)
    return u.status_code,s
ac=json.dumps({"audio_id":"2558053764283667","audio_volume":100,"video_volume":1})
print("Q| audio",cont({"audio_configuration":ac,"is_ai_generated":"true"}))
print("Q| collab",cont({"collaborators":json.dumps(["somil_saxena_100"])}))
print("Q| both",cont({"audio_configuration":ac,"collaborators":json.dumps(["somil_saxena_100"]),"is_ai_generated":"true","share_to_feed":"true","thumb_offset":"3000"}))
kids=[]
for n in("paper_cream_post","paper_rose_post"):
    r=requests.post(f"{G}/{ig}/media",data={"image_url":f"https://raw.githubusercontent.com/somil21/lafzon-ki-virasat/main/assets/khat/{n}.jpg","is_carousel_item":"true","access_token":T},timeout=100).json(); print("Q| kid",r); kids.append(r.get("id"))
r=requests.post(f"{G}/{ig}/media",data={"media_type":"CAROUSEL","children":",".join(k for k in kids if k),"caption":"t","collaborators":json.dumps(["somil_saxena_100"]),"is_ai_generated":"true","access_token":T},timeout=100).json(); print("Q| car",r)
if "id" in r: print("Q| car",requests.get(f"{G}/{r['id']}",params={"fields":"status_code,status","access_token":T}).json())
p=requests.get(f"{G}/me/permissions",params={"access_token":T}).json(); print("Q| perm",str(p)[:300])
