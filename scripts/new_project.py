"""Create a local eight-stage project from the reviewed repository template."""
import argparse
from pathlib import Path
import re
import shutil

ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--topic',required=True)
    p.add_argument('--id',required=True)
    a=p.parse_args()
    if not re.fullmatch(r'PROJECT-[0-9]{4}',a.id):p.error('ID must use PROJECT-0001 format')
    if not a.topic.strip() or re.search(r'[<>:"/\\|?*\x00-\x1f]',a.topic) or a.topic.endswith(('.', ' ')):
        p.error('topic must be a valid single folder name')
    base=ROOT/'99-信息图形设计项目'
    target=base/f'{a.id}-{a.topic}主题信息图形设计'
    if target.exists() or any(base.glob(a.id+'-*')):p.error('project ID or destination already exists')
    shutil.copytree(base/'00-项目模板-XXX主题信息图形设计',target)
    for file in target.rglob('*.md'):
        text=file.read_text(encoding='utf-8').replace('XXX',a.topic)
        text=text.replace('状态：模板未开始','状态：尚未开始')
        if file.name=='00-项目说明.md':
            text=text.replace('状态：模板，尚未立项；'+a.topic+'只是选题槽位，不是已确定主题。此模板按用户要求预建八个阶段，复制并替换项目名称后使用。','状态：项目已建档，研究与设计尚未开始。')
            text=text.replace('项目ID：待定',f'项目ID：{a.id}')
        file.write_text(text,encoding='utf-8')
    index=base/'00-项目索引与建档规范.md'
    current=index.read_text(encoding='utf-8')
    count=len([item for item in base.iterdir() if item.is_dir() and re.match(r'^PROJECT-[0-9]{4}-',item.name)])
    current=re.sub(r'当前正式项目：[0-9]+',f'当前正式项目：{count}',current)
    index.write_text(current,encoding='utf-8')
    with index.open('a',encoding='utf-8') as f:
        f.write(f'\n- [{a.id}｜{a.topic}](./{target.name}/00-项目说明.md)：已建档，阶段01未开始。\n')
    print(target)

if __name__=='__main__':main()
