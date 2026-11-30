"""Compile one evidence-backed bilingual style profile into four reusable prompts.

No model calls and no network access. Python 3.10+; standard library only.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path

DIMENSIONS = (
    'style_identity', 'color_system', 'lighting_system', 'composition_system',
    'scale_system', 'painting_language', 'edge_control', 'finish_control',
    'information_density', 'material_texture', 'subject_integration',
    'visual_anchor', 'visual_tension',
)

def fingerprint(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode('utf-8')).hexdigest()

def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def validate_profile(profile):
    if profile.get('schema_version') != '1.0':
        raise ValueError('unsupported schema_version')
    fixed = profile['fixed_style']
    if set(fixed['dimensions']) != set(DIMENSIONS):
        raise ValueError('fixed_style must contain exactly the 13 base dimensions')
    for key, rule in {**fixed['dimensions'], **fixed['extensions']}.items():
        for field in ('zh', 'en', 'short_zh', 'evidence', 'confidence'):
            if not rule.get(field):
                raise ValueError(f'{key}: missing {field}')
        if rule['confidence'] not in ('observed', 'estimated', 'proposed'):
            raise ValueError(f'{key}: invalid confidence')
    palette = fixed['tokens']['palette']
    if not palette or abs(sum(item['ratio'] for item in palette)-1) > 1e-6:
        raise ValueError('palette ratios must sum to 1')
    for item in palette:
        color=item['hex']
        if len(color)!=7 or not color.startswith('#'):
            raise ValueError('palette hex must use #RRGGBB')
        int(color[1:],16)
        if not 0 <= item['ratio'] <= 1:
            raise ValueError('invalid palette ratio')
    if len({item['role'] for item in palette}) != len(palette):
        raise ValueError('duplicate palette roles')
    if set(profile['adaptation_policy']['allowed_subject_fields']) != {
        'topic', 'category', 'objects', 'data_reference', 'text', 'aspect_ratio'
    }:
        raise ValueError('subject allowlist changed')

def validate_subject(subject):
    expected={'subject_id','topic','category','objects','data_reference','text',
              'aspect_ratio','adaptation'}
    if set(subject)!=expected:
        raise ValueError('subject must use the explicit subject schema; style overrides forbidden')
    for field in ('topic','category','objects','data_reference','text'):
        if set(subject[field]) != {'zh','en'}:
            raise ValueError(f'{field}: both zh and en are required')
    if set(subject['adaptation']) != {'zh','en'}:
        raise ValueError('adaptation must have zh/en')
    for lang in ('zh','en'):
        if set(subject['adaptation'][lang]) != {'color_projection','material_translation',
                                               'layout_reflow','focus_mapping'}:
            raise ValueError('all four adaptation decisions are required')
    parts=subject['aspect_ratio'].split(':')
    if len(parts)!=2 or any(not s.isdigit() or int(s)<=0 for s in parts):
        raise ValueError('aspect_ratio must contain two positive integers')

def compile_bundle(profile, subject):
    validate_profile(profile)
    validate_subject(subject)
    fixed=copy.deepcopy(profile['fixed_style'])
    before=fingerprint(fixed)
    docs={}
    for lang in ('zh','en'):
        rules={k:v[lang] for k,v in fixed['dimensions'].items()}
        extensions={k:v[lang] for k,v in fixed['extensions'].items()}
        docs[lang]={
            'metadata':{'style_id':profile['style_id'], 'profile_version':profile['profile_version'],
                        'style_fingerprint':before, 'subject_id':subject['subject_id'],
                        'language':lang, 'generation_status':'prompt_only_not_image_validated'},
            'fixed_style':{'dimensions':rules,'extensions':extensions,
                           'tokens':copy.deepcopy(fixed['tokens'])},
            'adaptation':copy.deepcopy(subject['adaptation'][lang]),
            'subject':{k:subject[k][lang] for k in ('topic','category','objects','data_reference','text')},
            'output':{'aspect_ratio':subject['aspect_ratio']},
            'constraints':profile['constraints'][lang],
        }
    palette='；'.join(f'{x["role"]}={x["hex"]}，目标占比{x["ratio"]:.0%}' for x in fixed['tokens']['palette'])
    tokens=json.dumps(fixed['tokens'],ensure_ascii=False,sort_keys=True)
    subject_text='；'.join(f'{k}：{v}' for k,v in docs['zh']['subject'].items())
    adapted='；'.join(docs['zh']['adaptation'].values())
    short='；'.join(v['short_zh'] for v in fixed['dimensions'].values())
    short_ext='；'.join(v['short_zh'] for v in fixed['extensions'].values())
    simple=(f'风格{profile["style_id"]} v{profile["profile_version"]}。固定：{short}；{short_ext}。'
            f'色彩：{palette}。完整数值参数：{tokens}。主题：{subject_text}。画幅{subject["aspect_ratio"]}。转译：{adapted}。'
            + '；'.join(profile['constraints']['zh']))
    full='\n'.join(v['zh'] for v in fixed['dimensions'].values())
    full_ext='\n'.join(v['zh'] for v in fixed['extensions'].values())
    natural=(f'使用已提取的{profile["style_id"]}风格，版本{profile["profile_version"]}。\n\n'
             f'固定风格段：\n{full}\n{full_ext}\n统一参数：{tokens}\n\n'
             f'主题与转译段：\n{subject_text}。画幅为{subject["aspect_ratio"]}。{adapted}\n\n'
             + '。'.join(profile['constraints']['zh'])+'。')
    if fingerprint(profile['fixed_style'])!=before:
        raise RuntimeError('compiler mutated the fixed style')
    return {'01-中文JSON.json':json.dumps(docs['zh'],ensure_ascii=False,indent=2)+'\n',
            '02-English-JSON.json':json.dumps(docs['en'],ensure_ascii=False,indent=2)+'\n',
            '03-中文简易提示词.txt':simple+'\n',
            '04-自然语言提示词.txt':natural+'\n'}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile',required=True,type=Path)
    parser.add_argument('--subject',required=True,type=Path)
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args()
    bundle=compile_bundle(load_json(args.profile),load_json(args.subject))
    args.out.mkdir(parents=True,exist_ok=True)
    for name,text in bundle.items(): (args.out/name).write_text(text,encoding='utf-8')
    print(f'Wrote four prompts to {args.out}')

if __name__=='__main__': main()

