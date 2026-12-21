"""Check TLaser public pages, nested guides, assets and source-link privacy."""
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
            if re.search(r"github\.com/|git\s+clone",text,re.I):
                errors.append(str(file)+": public source/clone link")
            if re.search(r"source (?:code|downloads)|源代码.{0,30}私有|公开源码",text,re.I):
                errors.append(str(file)+": application guidance discusses source access")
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
        if guide.suffix in (".md",".json") and re.search(r"github\.com/|git\s+clone",guide.read_text(encoding="utf-8"),re.I):
            errors.append(str(guide.relative_to(root))+": public source/clone link")
    for guide in root.glob("TLaser_User_Manual*.md"):
        if re.search(r"github\.com/|git\s+clone",guide.read_text(encoding="utf-8"),re.I):
            errors.append(guide.name+": legacy public source/clone link")
    return {"pages":len(files),"local_links_checked":checked,"passed":not errors,"errors":errors}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-root",type=Path,required=True)
    result=check(parser.parse_args().site_root)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result["passed"] else 1)
