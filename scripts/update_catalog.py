"""Refresh derived case coverage and backlink blocks after reviewed case changes."""
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
START='<!-- case-links:start -->'
END='<!-- case-links:end -->'
def managed(path,body):
    text=path.read_text(encoding='utf-8')
    block=f'{START}\n{body}\n{END}'
    if START in text and END in text:
        before,rest=text.split(START,1);_,after=rest.split(END,1)
        text=before+block+after
    else:text=text.rstrip()+'\n\n'+block+'\n'
    path.write_text(text,encoding='utf-8')

def main():
    records=json.loads((ROOT/'00-参考资料/案例清单.json').read_text(encoding='utf-8'))
    tags=json.loads((ROOT/'02-信息图形类型案例/标签字典.json').read_text(encoding='utf-8'))['presentation_tags']
    output=ROOT/'02-信息图形类型案例/01-覆盖率与维护索引.md'
    text='# 案例覆盖与维护索引\n\n由scripts/update_catalog.py生成；依据清单统计作品引用，图像与业务数据核验状态见逐案记录。不同标签可复用同一作品，母图裁切不重复计数。\n\n| 标签 | 独立作品引用数 | 目标 | 作品入口 |\n|---|---:|---:|---|\n'
    def links(rs,path):
        return '\n'.join(f'- [{r["id"]}｜{r["title"]}]({Path(os.path.relpath(ROOT/r["path"],path.parent)).as_posix().replace(" ","%20")})（{r["evidence_level"]}）' for r in rs)
    for tag in tags:
        rs=[r for r in records if tag['id'] in r['tags'] and not r.get('parent_artwork')]
        refs='；'.join(f'[{r["id"]}]({Path(os.path.relpath(ROOT/r["path"],output.parent)).as_posix().replace(" ","%20")})' for r in rs)
        text+=f'| {tag["name"]} | {len(rs)} | 2 | {refs} |\n'
        p=ROOT/'02-信息图形类型案例'/tag['name']/'00-标签说明.md'
        managed(p,'## 机器维护的案例链接\n\n'+links(rs,p))
    output.write_text(text,encoding='utf-8')
    logic_names=['编年型','层级型','编目型','字母表型','地理图型']
    for p,logic in zip(sorted((ROOT/'01-信息图形数据逻辑').glob('*.md')),logic_names):
        rs=[r for r in records if r['primary_logic']==logic and not r.get('parent_artwork')]
        managed(p,'## 机器维护的案例链接\n\n'+(links(rs,p) or '本批没有已核验的对应作品，保留待补。'))
    main_index=ROOT/'02-信息图形类型案例/案例索引.md'
    main_text='# 02｜案例索引\n\n来自用户PPT、继承仓库与获准补充的官方作品。图像观察、元数据核验、业务数据恢复分别登记；一个作品可以有多个表现标签，裁切不作为独立作品。\n\n'
    for logic in logic_names:
        rs=[r for r in records if r['primary_logic']==logic and not r.get('parent_artwork')]
        main_text+='## '+logic+'\n\n'+(links(rs,main_index) or '本批没有可核验的对应作品，保留待补。')+'\n\n'
    main_text+='## 表现标签覆盖\n\n| 标签 |'+text.split('| 标签 |',1)[1]
    main_index.write_text(main_text,encoding='utf-8')
    print('Refreshed 17 tag blocks, 5 definition blocks and coverage index.')

if __name__=='__main__':main()
