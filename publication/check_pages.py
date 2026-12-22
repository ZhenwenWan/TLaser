"""Check bilingual pages, local assets and approved public source links."""
import argparse
from html.parser import HTMLParser
import json
import re
from pathlib import Path
from urllib.parse import urlsplit,unquote


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
        self.language=None
        self.titles=0

    def handle_starttag(self,tag,attributes):
        a=dict(attributes)
        if tag=="html":
            self.language=a.get("lang")
        if tag=="title":
            self.titles+=1
        for key in ("href","src"):
            if key in a:
                self.links.append(a[key])


def check(root):
    root=Path(root).resolve()
    files=[Path(f"{app}{suffix}.html") for app in ["TLaser","TLaser3D","TLaser1D","TLaser3D_User_Guide"] for suffix in ["","_CN"]]
    files += [Path("Projects/TLaser1D")/f"index{suffix}.html" for suffix in ["","_CN"]]
    if (root/"Projects/PDetector/index.html").exists():
        files += [Path("Projects/PDetector")/f"index{suffix}.html" for suffix in ["","_CN"]]
    checked=0
    errors=[]
    for file in files:
        try:
            text=(root/file).read_text(encoding="utf-8")
            parser=Links()
            parser.feed(text)
            expected="zh-CN" if "_CN" in str(file) else "en"
            if parser.language!=expected or parser.titles!=1 or "\ufffd" in text:
                errors.append(str(file)+": language/title/encoding error")
            if re.search(r"request (?:application )?access|申请应用访问权限|source code.{0,40}private",text,re.I):
                errors.append(str(file)+": obsolete restricted-access guidance")
            if re.search(r'Downloads/TLaser[^"<>\s]*\.zip|github\.com/ZhenwenWan/(?:TLaser|PDetector)/archive/|py -3\.12 -m venv',text):
                errors.append(str(file)+": obsolete ZIP download or environment command")
            if 'http-equiv="refresh"' not in text and 'github.com/ZhenwenWan/'+('PDetector' if 'PDetector' in str(file) else 'TLaser') not in text:
                errors.append(str(file)+": missing public source access")
            for url in parser.links:
                part=urlsplit(url)
                if part.scheme or part.netloc or not part.path:
                    continue
                target=(root/file.parent/unquote(part.path)).resolve()
                if not target.is_relative_to(root) or not target.is_file():
                    errors.append(str(file)+": missing local asset "+url)
                checked+=1
        except OSError as e:
            errors.append(str(e))
    guides=list((root/"Projects/TLaser1D").glob("**/*"))
    guides+=list((root/"Projects/PDetector").glob("User_Guide*.md"))
    for guide in guides:
        if guide.suffix=='.md' and 'User_Guide' in guide.name and 'github.com/ZhenwenWan/'+('PDetector' if 'PDetector' in str(guide) else 'TLaser') not in guide.read_text(encoding='utf-8'):
            errors.append(str(guide.relative_to(root))+": missing public source guide")
    for guide in root.glob("TLaser_User_Manual*.md"):
        if 'github.com/ZhenwenWan/TLaser' not in guide.read_text(encoding='utf-8'):
            errors.append(guide.name+": missing public source guide")
    for guide in [*guides,*root.glob('TLaser_User_Manual*.md')]:
        if guide.suffix=='.md' and re.search(r'Downloads/TLaser[^\s]*\.zip|github\.com/ZhenwenWan/(?:TLaser|PDetector)/archive/|py -3\.12 -m venv',guide.read_text(encoding='utf-8')):
            errors.append(str(guide.relative_to(root))+": obsolete ZIP download or environment command")
    return {"pages":len(files),"local_links_checked":checked,"passed":not errors,"errors":errors}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-root",type=Path,required=True)
    result=check(parser.parse_args().site_root)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result["passed"] else 1)
