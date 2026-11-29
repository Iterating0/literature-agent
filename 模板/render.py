"""把领域历史数据渲染为离线可读的 HTML。用法见同目录的使用说明。"""
import argparse
import base64
from collections import defaultdict
from html import escape
from html.parser import HTMLParser
import json
import mimetypes
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote, urlsplit

HERE = Path(__file__).resolve().parent


def h(value):
    return escape(str(value), quote=True)


class Report:
    def __init__(self, data, source, dest, single_file=False, assets=None):
        self.data = data
        self.source = source
        self.dest = dest
        self.single_file = single_file
        self.assets = assets
        self.pdfs = {}
        self.papers = data["library"]["papers"]
        self.ids = [p["id"] for p in self.papers]
        if any(type(n) is not int or n < 1 for n in self.ids) or len(set(self.ids)) != len(self.ids):
            raise ValueError("论文编号须为唯一正整数")

    def encoded_file(self, path):
        if self.assets is not None:
            return self.assets[path]
        return base64.b64encode((self.source / path).read_bytes()).decode("ascii")

    def href(self, path):
        parsed = urlsplit(path)
        if parsed.scheme in {"https", "http"} and parsed.netloc:
            return h(path)
        if parsed.scheme or parsed.netloc or not path:
            raise ValueError(f"来源地址无效 {path}")
        if self.single_file:
            if Path(path).suffix.lower() != ".pdf":
                raise ValueError(f"单文件报告的本地原文链接须指向 PDF：{path}")
            if path not in self.pdfs:
                self.pdfs[path] = {"id": f"history-pdf-{len(self.pdfs)+1}", "data": self.encoded_file(path)}
            return "#" + self.pdfs[path]["id"]
        target = (self.source / path).resolve(strict=True)
        return h(quote(Path(os.path.relpath(target,self.dest.parent)).as_posix()))

    def links(self, items):
        return " · ".join(f'<a href="{self.href(i["url"])}">{h(i["label"])} ↗</a>' for i in items)

    def image(self, info):
        path = self.source / info["path"]
        mime = mimetypes.guess_type(path.name)[0]
        if mime not in {"image/png","image/jpeg","image/webp"}:
            raise ValueError(f"书影与插图须为 PNG、JPEG 或 WebP：{path}")
        payload = self.encoded_file(info["path"])
        filename = f' data-file="{h(info["path"])}"' if self.single_file else ""
        return f'<img{filename} alt="{h(info["alt"])}" src="data:{mime};base64,{payload}">'

    def cites(self, numbers):
        if any(type(n) is not int or n not in self.ids for n in numbers):
            raise ValueError(f"引用编号无对应论文 {numbers}")
        return " ".join(f'<a class="cite" href="#ref-{n}" aria-label="查看文献 {n} 的概要">[{n}]</a>' for n in numbers)

    def claim(self, obj, field="text"):
        return (h(obj[field])+" "+self.cites(obj.get("refs",[]))).rstrip()

    def cover(self):
        c = self.data["cover"]
        meta = self.links(c.get("links",[]))
        if c.get("image"):
            im = self.image(c["image"])
            if c["image"].get("url"):
                im = f'<a href="{self.href(c["image"]["url"])}">{im}</a>'
            visual = f'<figure class="facsimile">{im}<figcaption>{h(c["image"]["caption"])}</figcaption></figure>'
        else:
            visual = ""
        fields = " · ".join(h(x) for x in [c.get("byline"),self.data["range"]] if x)
        note = f'<p class="hook">{self.claim(c["hook"])}</p>' if c.get("hook") else ""
        return f'''<section id="A" data-design="A3"><div class="archive-cover {"text-cover" if not visual else ""}">{visual}<div>
<p class="kicker">{h(c["field"])}</p><h1>{h(c["title"])}</h1><p class="stamp">{h(c.get("stamp",""))}</p>
<p class="lead">{h(c["lead"])}</p><p class="source">{fields}{("<br>"+meta) if meta else ""}</p></div></div>{note}</section>'''

    @staticmethod
    def section(key, design, spec, body):
        intro = f'<p class="intro">{h(spec["intro"])}</p>' if spec.get("intro") else ""
        if key not in {"A", "B", "F"}:
            heading = f'<h2><span class="kicker">{h(spec["label"])}</span><span>{h(spec["title"])}</span></h2>'
            return (f'<details class="section supplement" id="{key}" data-design="{design}">'
                    f'<summary>{heading}</summary><div class="supplement-body">{intro}{body}</div></details>')
        return f'<section class="section" id="{key}" data-design="{design}"><header><p class="kicker">{h(spec["label"])}</p><h2>{h(spec["title"])}</h2>{intro}</header>{body}</section>'

    def history(self):
        spec = self.data["history"]
        years = defaultdict(list)
        for event in spec["events"]:
            yr=event["year"]
            if type(yr) is not int:
                raise ValueError("时间线年份须为整数")
            years[yr].append(event)
        if not years: raise ValueError("应至少有一条历史节点")
        focus = spec.get("focus")
        if focus is not None and focus not in years: raise ValueError("默认年份缺少节点")
        buttons=[]; folds=[]
        for yr,events in sorted(years.items()):
            buttons.append(f'<a href="#year-{yr}">{yr}</a>')
            labels=[h(e["short"]) for e in events]
            excerpt="、".join(labels[:2])+(f" 等 {len(labels)} 项" if len(labels)>2 else "")
            body="".join(f'<article><h3>{h(e["short"])}</h3><p>{self.claim(e)}</p></article>' for e in events)
            folds.append(f'<details id="year-{yr}" class="year" {"open" if yr==focus else ""}><summary><b>{yr}</b><span>{excerpt}</span></summary><div class="inset">{body}</div></details>')
        return self.section("B","B4",spec,'<nav class="index" aria-label="按年份定位">'+"".join(buttons)+'</nav>'+"".join(folds))

    def compare(self):
        spec=self.data["compare"]
        items=spec["items"]
        focus=spec.get("focus",1)
        if not 1<=focus<=len(items): raise ValueError("默认对照对象越界")
        buttons=[]; records=[]
        for n,item in enumerate(items,1):
            uid=f'case-{n}'
            buttons.append(f'<a href="#{uid}">{h(item["label"])}</a>')
            img=self.image(item["image"]) if item.get("image") else ""
            value=f'<p class="value">{h(item["value"])}</p><small>{h(item["meaning"])}</small>' if "value" in item else ""
            records.append(f'<article id="{uid}" class="panel case {"illustrated" if img else ""}">{img}<div><h3>{h(item["title"])}</h3>{value}<p>{self.claim(item)}</p></div></article>')
        nav='<nav class="picker" aria-label="选择对照对象">'+"".join(buttons)+'</nav>' if len(items)>1 else ""
        body=f'<div class="switch" data-focus="case-{focus}">{nav}{"".join(records)}</div>'
        if spec.get("note"): body+=f'<p class="note">{h(spec["note"])}</p>'
        return self.section("C","C4",spec,body)

    def position(self):
        spec=self.data["position"]
        body=f'<p class="stamp">{h(spec["stamp"])}　{self.links(spec.get("links",[]))}</p>'
        for t in spec["items"]:
            body+=f'<details><summary>{h(t["question"])}</summary><div class="inset"><p>{self.claim(t)}</p></div></details>'
        body+="".join(f'<p class="note">{h(t)}</p>' for t in spec.get("notes",[]))
        return self.section("D","D4",spec,body)

    def evidence(self):
        spec=self.data["evidence"]
        rows=""
        for r in spec["rows"]:
            rows+=f'<tr><th scope="row">{h(r["topic"])}</th><td data-label="研究依据">{self.claim(r,"observation")}</td><td data-label="解释的边界">{h(r["limit"])}</td></tr>'
        table='<table><thead><tr><th scope="col">问题</th><th scope="col">研究依据</th><th scope="col">解释的边界</th></tr></thead><tbody>'+rows+'</tbody></table>'
        methods="".join(f'<div><dt>{h(m["label"])}</dt><dd>{h(m["text"])}</dd></div>' for m in spec.get("methods",[]))
        if methods: table+='<details class="methods"><summary>检索范围与材料</summary><dl class="inset">'+methods+'</dl></details>'
        return self.section("E","E2",spec,table)

    def library(self):
        spec=self.data["library"]
        paths=""
        for route in spec.get("routes",[]):
            paths+=f'<div><b>{h(route["label"])}</b><p>{self.claim(route)} {self.links(route.get("links",[]))}</p></div>'
        body=f'<div class="routes">{paths}</div>' if paths else ""
        if self.papers:
            idx=[]; panels=[]
            focus=spec.get("focus",self.ids[0])
            if focus not in self.ids: raise ValueError("默认论文缺少条目")
            for p in self.papers:
                n=p["id"]
                idx.append(f'<a href="#ref-{n}"><b>{n:02}</b><span>{h(p["short"])}</span></a>')
                blocks="".join(f'<div><dt>{h(q["label"])}</dt><dd>{h(q["text"])}</dd></div>' for q in p.get("notes",[]))
                detail=f'<details class="interpret"><summary>详细解读</summary><dl class="inset">{blocks}</dl></details>' if blocks else ""
                urls=self.links([{"label":"原文","url":p["url"]},*p.get("links",[])])
                panels.append(f'<article class="paper panel" id="ref-{n}" tabindex="-1"><span class="kicker">文献 [{n:02}]</span><h3>{h(p["title"])}</h3><p class="bibliog">{h(p["meta"])}</p><p class="paper-summary">{h(p["summary"])}</p><p>{urls}</p>{detail}</article>')
            body+=f'<details class="shelf"><summary>选读论文 <small>{len(self.papers)} 篇</small></summary><div class="reader switch" data-focus="ref-{focus}"><nav class="picker" aria-label="选择论文">{"".join(idx)}</nav><div>{"".join(panels)}</div></div></details>'
        return self.section("F","F3",spec,body)

    def page(self):
        d=self.data
        parts=[("A","报告导读",self.cover()),("B",d["history"]["label"],self.history())]
        for key,name,fn in [("C","compare",self.compare),("D","position",self.position),("E","evidence",self.evidence),("F","library",self.library)]:
            spec = d.get(name)
            if not spec or (name == "compare" and not spec.get("items")):
                continue
            parts.append((key,spec["label"],fn()))
        nav="".join(f'<a href="#{k}">{h(label)}</a>' for k,label,_ in parts)
        css=(HERE/"style.css").read_text(encoding="utf-8"); js=(HERE/"reader.js").read_text(encoding="utf-8")
        source_block = ""
        if self.single_file:
            package = json.dumps({"report": d, "pdfs": self.pdfs}, ensure_ascii=False).replace("<", "\\u003c")
            source_block = f'<script type="application/json" id="history-source">{package}</script>'
        return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{h(d["cover"]["title"])} · 文献发展史</title><style>{css}</style></head>
<body><a class="skip" href="#B">跳至研究历程</a><header class="mast"><a class="brand" href="#A">科研文献发展史</a><span>{h(d["topic"])}</span></header>
<nav class="contents" aria-label="报告章节">{nav}</nav><main>{"".join(html for _,_,html in parts)}</main>
<footer><span>{h(d["date_note"])}</span><a href="#A">返回开头 ↑</a></footer>{source_block}<script>{js}</script></body></html>
'''


class PublishedReport(HTMLParser):
    """Read the editable report and its files directly from a published HTML."""
    def __init__(self):
        super().__init__()
        self.in_source = False
        self.data = None
        self.assets = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "img" and "data-file" in attrs:
            self.assets[attrs["data-file"]] = attrs["src"].split(";base64,", 1)[1]
        if tag == "script":
            self.in_source = attrs.get("id") == "history-source"

    def handle_data(self, text):
        if self.in_source:
            package = json.loads(text)
            self.data = package["report"]
            self.assets.update((name, pdf["data"]) for name, pdf in package["pdfs"].items())

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_source = False


def render(source, dest, single_file=False):
    source=Path(source).resolve(); dest=Path(dest).resolve()
    if source==dest or dest.suffix.lower() not in {".html",".htm"}: raise ValueError("输出应为独立 HTML 文件")
    content = source.read_text(encoding="utf-8-sig")
    assets = None
    if source.suffix.lower() in {".html", ".htm"}:
        published = PublishedReport()
        published.feed(content)
        published.close()
        if published.data is None:
            raise ValueError("HTML 中缺少单文件模板的源数据")
        data, assets, single_file = published.data, published.assets, True
    else:
        data = json.loads(content)
    output=Report(data,source.parent,dest,single_file,assets).page()
    dest.parent.mkdir(exist_ok=True,parents=True)
    with NamedTemporaryFile(dir=dest.parent,suffix=".tmp",delete=False) as tmp:
        name=Path(tmp.name)
    try:
        name.write_text(output,encoding="utf-8")
        name.replace(dest)
    finally:
        name.unlink(missing_ok=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--single-file",action="store_true",help="将本地 PDF、图像和报告数据一起嵌入 HTML")
    args=parser.parse_args()
    render(args.source,args.dest,args.single_file)
