"""Descarga imágenes de Wikimedia Commons y registra atribuciones."""
import json, re
from pathlib import Path
import requests
API="https://commons.wikimedia.org/w/api.php"
HEADERS={"User-Agent":"ShortsFactory-Pi/1.0 (educational video project)"}

def download_scene_image(description, destination):
    words=re.findall(r"[\wáéíóúüñ-]+",description,re.I)[:9]
    params={"action":"query","format":"json","generator":"search","gsrsearch":"filetype:bitmap "+" ".join(words),"gsrnamespace":6,"gsrlimit":10,"prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":1080}
    r=requests.get(API,params=params,headers=HEADERS,timeout=30); r.raise_for_status()
    pages=sorted(r.json().get("query",{}).get("pages",{}).values(),key=lambda p:p.get("index",999))
    for page in pages:
        info=(page.get("imageinfo") or [{}])[0]
        if info.get("mime") not in ("image/jpeg","image/png","image/webp"): continue
        try:
            img=requests.get(info.get("thumburl") or info["url"],headers=HEADERS,timeout=60); img.raise_for_status()
            if len(img.content)<10000: continue
            destination.parent.mkdir(parents=True,exist_ok=True); destination.write_bytes(img.content)
            meta=info.get("extmetadata",{})
            def val(k):
                return re.sub(r"<[^>]+>","",meta.get(k,{}).get("value","")).strip()
            return {"file":page.get("title",""),"source_url":info.get("descriptionurl",""),"artist":val("Artist"),"license":val("LicenseShortName"),"license_url":val("LicenseUrl"),"credit":val("Credit")}
        except (requests.RequestException,KeyError): pass
    raise RuntimeError("Wikimedia Commons no encontró imagen descargable para: "+description[:100])

def download_all_scenes(scenes,assets_dir):
    records=[]
    for i,scene in enumerate(scenes,1):
        target=Path(assets_dir)/"scenes"/f"escena_{i:02d}.jpg"
        print(f"Imagen {i}/7: {scene['visual'][:75]}")
        records.append({"scene":i,"description":scene["visual"],"local_file":str(target),**download_scene_image(scene["visual"],target)})
    manifest=Path(assets_dir)/"scenes"/"atribuciones.json"
    manifest.write_text(json.dumps(records,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return records
