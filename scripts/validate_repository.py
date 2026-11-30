"""Validate local knowledge artifacts; no remote writes or model calls."""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree
from compile_style import load_json,validate_profile,compile_bundle

ROOT=Path(__file__).resolve().parents[1]
def main():
    errors=[];counts=Counter()
    files=[p for p in ROOT.rglob('*') if p.is_file() and not any(x in p.relative_to(ROOT).parts for x in ('.git','.work','__pycache__'))]
    for p in files:
        ext=p.suffix.lower()
        try:
            if ext=='.json':json.loads(p.read_text(encoding='utf-8-sig'));counts['JSON']+=1
            if ext=='.csv':
                with p.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.reader(f))
                if not rows or len(set(rows[0]))!=len(rows[0]):errors.append(f'{p.relative_to(ROOT)}: missing or duplicate headers')
                elif any(len(row)!=len(rows[0]) for row in rows[1:]):errors.append(f'{p.relative_to(ROOT)}: unequal row widths')
                counts['CSV']+=1
            if ext=='.svg':ElementTree.parse(p);counts['SVG']+=1
            if ext=='.md':
                text=p.read_text(encoding='utf-8-sig');counts['Markdown']+=1
                # Remove code fences before checking actual Markdown links.
                text=re.sub(r'```.*?```','',text,flags=re.S)
                for raw in re.findall(r'!?\[[^\]\n]*\]\(([^\n]+?)\)',text):
                    target=raw.strip().strip('<>')
                    if re.match(r'^[a-zA-Z][\w+.-]*:',target) or target.startswith('#'):continue
                    target=unquote(target.split('#',1)[0])
                    if not target:continue
                    if not (p.parent/target).resolve().exists():errors.append(f'{p.relative_to(ROOT)}: broken link {raw}')
        except (ValueError,ElementTree.ParseError,OSError) as e:errors.append(f'{p.relative_to(ROOT)}: {e}')
    definitions=list((ROOT/'01-信息图形数据逻辑').iterdir())
    if len(definitions)!=5 or any(p.suffix!='.md' for p in definitions):errors.append('01 must contain exactly five Markdown documents')
    for p in definitions:
        text=p.read_text(encoding='utf-8')
        if '![' in text:errors.append(f'{p.name}: images forbidden in 01')
        for heading in 'ABCDE':
            if not re.search(r'^##\s*'+heading+r'(?:｜|\s|[、.])',text,re.M):errors.append(f'{p.name}: missing {heading} section')
    records=load_json(ROOT/'00-参考资料/案例清单.json')
    if len({r['id'] for r in records})!=len(records):errors.append('duplicate case IDs')
    coverage={}
    for tag in range(1,18):
        coverage[tag]=len({r.get('parent_artwork') or r['id'] for r in records if tag in r['tags']})
        if coverage[tag]<2:errors.append(f'tag {tag}: fewer than two independent works')
    for r in records:
        p=ROOT/r['path']
        for name in ('分析.md','基础数据集.csv','数据字典.md'):
            if not (p.parent/name).exists():errors.append(f'{r["id"]}: missing {name}')
    gest=load_json(ROOT/'00-参考资料/Gestalt案例清单.json')
    if len(gest)!=24 or any(n!=2 for n in Counter(r['principle'] for r in gest).values()) or len({r['principle'] for r in gest})!=12:errors.append('Gestalt must have 12 principles x 2 records')
    iso=load_json(ROOT/'00-参考资料/ISOTYPE案例清单.json')
    if len(iso)!=5:errors.append('ISOTYPE must have five records')
    for r in gest+iso:
        if not (ROOT/r['path']).exists():errors.append(f'{r["id"]}: missing case document')
    style_base=ROOT/'06-通用视觉风格克隆系统'
    profile=load_json(style_base/'风格库/STYLE-0001/风格档案.json')
    try:
        validate_profile(profile)
        fingerprints=set()
        for subject_file in (style_base/'主题配置').glob('*.json'):
            subject=load_json(subject_file);bundle=compile_bundle(profile,subject)
            for name,expected in bundle.items():
                p=style_base/'提示词输出/STYLE-0001'/subject_file.stem/name
                if not p.exists() or p.read_text(encoding='utf-8')!=expected:errors.append(f'{subject_file.stem}: missing or stale {name}')
            zh=json.loads(bundle['01-中文JSON.json']);en=json.loads(bundle['02-English-JSON.json'])
            if zh['fixed_style']['tokens']!=en['fixed_style']['tokens']:errors.append('bilingual tokens differ')
            fingerprints.add(zh['metadata']['style_fingerprint'])
        if len(fingerprints)!=1:errors.append('fixed style changed across subjects')
    except (ValueError,KeyError) as e:errors.append('style validation: '+str(e))
    template=ROOT/'99-信息图形设计项目/00-项目模板-XXX主题信息图形设计'
    if len([p for p in template.iterdir() if p.is_dir() and re.match(r'^0[1-8]-',p.name)])!=8:errors.append('project template must have eight stages')
    print(json.dumps({'artifact_counts':dict(counts),'tag_coverage':coverage,'case_records':len(records),'gestalt_records':len(gest),'isotype_records':len(iso),'errors':errors},ensure_ascii=False,indent=2))
    return 1 if errors else 0

if __name__=='__main__':sys.exit(main())
