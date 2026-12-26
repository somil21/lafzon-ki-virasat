import os,requests,json
T=os.environ["META_PAGE_TOKEN"]; ig=os.environ["IG_USER_ID"]; G="https://graph.facebook.com/v26.0"
Q=["Tum Hi Ho","Agar Tum Saath Ho","Channa Mereya","Kaun Tujhe","Tera Ban Jaunga","Apna Bana Le","Kesariya","Raataan Lambiyan","Tum Se Hi","Khairiyat","Tujhe Kitna Chahne Lage","Ranjha","Husn Anuv Jain","Baarishein","Jo Tum Mere Ho","Gul Anuv Jain","Aaoge Jab Tum","Iktara","Kabira","Phir Le Aya Dil","Aaj Jaane Ki Zid Na Karo","Hothon Se Chhu Lo Tum","Chupke Chupke Raat Din","Tumhari Yaad","Ghazal","Ghazal instrumental","Sad piano","Emotional flute","Sitar","Sarangi","Sufi","Kun Faya Kun","Arziyan","Zindagi","Luka Chuppi","Ye Honsla","Aashayein","Lofi hindi","Bansuri","Saiyaara","Finding Her","Sahiba","Pal Pal","Dhun","Jagjit Singh","Rahat Fateh Ali Khan","Nusrat","Arijit Singh"]
for q in Q:
    r=requests.get(f"{G}/ig_audio",params={"audio_type":"music","user_id":ig,"search_query":q,"access_token":T},timeout=60)
    try: a=r.json().get("audio",[])
    except Exception: a=[]
    print("Q|",q,"|",r.status_code," ;; ".join(f"{x['audio_id']}~{x['title'][:40]}~{x.get('display_artist','')[:40]}~{x['duration_in_ms']//1000}s~{'D' if x.get('download_url') else '-'}" for x in a[:6]))
