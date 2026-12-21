"""Check the six generated pages and their local links in the target site checkout."""
import argparse
from html.parser import HTMLParser
import json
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
    files=[f"{app}{suffix}.html" for app in ["TLaser","TLaser3D","TLaser1D"] for suffix in ["","_CN"]]
    checked=0
    errors=[]
    for file in files:
        try:
            text=(root/file).read_text(encoding="utf-8")
            parser=Links()
            parser.feed(text)
            expected="zh-CN" if "_CN" in file else "en"
            if parser.language!=expected or parser.titles!=1 or "\ufffd" in text:
                errors.append(file+": language/title/encoding error")
            for url in parser.links:
                part=urlsplit(url)
                if part.scheme or part.netloc or not part.path:
                    continue
                target=(root/unquote(part.path)).resolve()
                if not target.is_relative_to(root) or not target.is_file():
                    errors.append(file+": missing local asset "+url)
                checked+=1
        except OSError as e:
            errors.append(str(e))
    return {"pages":len(files),"local_links_checked":checked,"passed":not errors,"errors":errors}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-root",type=Path,required=True)
    result=check(parser.parse_args().site_root)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result["passed"] else 1)
