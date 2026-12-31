"""Prepare a reviewable token inventory, then assemble an offline design-system page."""
import argparse
import json
import re
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / 'assets'
META = {'name','version','description','title','schema','$schema','metadata','license','author'}
ROLES = ('canvas','surface','ink','muted','primary','onPrimary','line')
CSS_NAME = re.compile(r'^--[\w-]+$')
HEX = re.compile(r'^#(?:[\da-fA-F]{3,4}|[\da-fA-F]{6}|[\da-fA-F]{8})$')

def text(path):
    return Path(path).read_text(encoding='utf-8-sig')

def kind(key, value):
    k = key.lower()
    if k.startswith(('colors.','color.','palette.')): return 'color'
    # Text tracking and word spacing are not steps of the layout scale.
    if k.startswith(('typography.', 'type.')) or re.search(r'(letter|word)[-_. ]?spacing|字距|词距',k):
        return 'type'
    for group, pat in [
        ('shadow', 'shadow|elevation|阴影'),('radius','radius|rounded|圆角'),
        ('motion','motion|easing|duration|transition|动效'),('space',r'(?:^|[._/-])spac(?:ing|e)(?:[._/-]|$)|间距'),
        ('type',r'font|typography|line-height|tracking|weight|字体|排版'),
        ('color',r'colou?r|palette|色彩|颜色')]:
        if re.search(pat,k): return group
    if HEX.match(value) or re.match(r'(rgb|hsl|oklch|oklab|hwb|lab|lch|light-dark|color)[a-z-]*\(', value):
        return 'color'
    return 'other'

def frontmatter(doc):
    m = re.match(r'^---[ \t]*\n(.*?)\n(?:---|\.\.\.)[ \t]*(?:\n|$)',doc,re.S)
    if not m:
        if doc.startswith('---\n'): raise ValueError('Unclosed YAML front matter')
        return {}
    try:
        import yaml
    except ImportError:
        raise ValueError('For YAML use a Python environment with PyYAML, or prepare JSON manually.')
    class Loader(yaml.SafeLoader):
        def construct_mapping(self,node,deep=False):
            obj = {}
            for k,v in node.value:
                name = str(k.value)
                if name in obj: raise ValueError('Duplicate YAML key: '+name)
                obj[name] = self.construct_object(v,deep=deep)
            return obj
    try:
        result = yaml.load(m[1],Loader=Loader) or {}
    except yaml.YAMLError as e:
        raise ValueError('Check YAML (quote #hex colors and {refs}): '+str(e))
    if not isinstance(result,dict): raise ValueError('Expected a YAML mapping')
    return result

def flatten(obj, path='', ancestors=()):
    if isinstance(obj,dict):
        if id(obj) in ancestors: raise ValueError('Recursive mapping '+path)
        if '$value' in obj:
            yield from flatten(obj['$value'],path,ancestors+(id(obj),))
            return
        for k,v in obj.items():
            if not path and k in META: continue
            yield from flatten(v,(path+'.' if path else '')+k,ancestors+(id(obj),))
    elif obj is None:
        print('Missing value (quote hex literals): '+path,file=sys.stderr)
    else:
        yield path, obj if isinstance(obj,str) else json.dumps(obj,ensure_ascii=False)

def extract(args):
    if not args.design and not args.css:
        raise ValueError('Provide DESIGN.md or --css')
    doc=text(args.design) if args.design else ''
    meta=frontmatter(doc)
    heading=re.search(r'^#\s+(.+)$',doc,re.M)
    title=meta.get('name') or meta.get('title') or (heading[1] if heading else '')
    data={'name':title,'intro':meta.get('description',''),'tokens':{},'roles':{},'usage':{},
          'pairs':[],'types':[],'themes':[],'scene':{}}
    data['source'] = ('DESIGN.md + CSS' if args.css else 'DESIGN.md') if args.design else '从实现提取 · CSS'
    entries=data['tokens']
    for path,val in flatten(meta):
        key=path.split('.')[-1]
        if not CSS_NAME.match(key) or key in entries: key=path
        if key in entries: raise ValueError('Duplicate path: '+key)
        entries[key]=[kind(path,val),val]
    if args.css:
        from check_page import read_css
        css=read_css([text(f) for f in args.css],args.selector)
        if not css: raise ValueError('No CSS variables for the exact selector. Check --selector.')
        for key,raw in css.items():
            group=entries[key][0] if key in entries else kind(key,raw)
            if key in entries and entries[key][1]!=raw:
                data.setdefault('documented',{})[key]=entries[key][1]
            entries[key]=[group,raw]
    print('Review body, token groups, CSS aliases, actual themes, semantic roles and scene before build.')
    if not entries: print('No structured tokens. Populate from prose, tables or referenced CSS.',file=sys.stderr)
    return data

def expand(tokens):
    # Only exact aliases and simple embedded references. Keep CSS calculations for the browser.
    cache={}
    ref=re.compile(r'\{([-\w./]+)\}|var\(\s*(--[\w-]+)\s*\)')
    def resolve(key,stack=()):
        if key in cache: return cache[key]
        if key in stack: raise ValueError('Cyclic alias: '+' -> '.join((*stack,key)))
        if key not in tokens:
            if any(k.startswith(key+'.') for k in tokens): return '{'+key+'}'
            raise ValueError('Unknown reference: '+key+' in '+str(stack))
        value=tokens[key][1]
        cache[key]=ref.sub(lambda m:resolve(m[1] or m[2],(*stack,key)),value)
        return cache[key]
    return {key:resolve(key) for key in tokens}

def validate(data):
    for key in ['name','intro']:
        if not isinstance(data.get(key),str) or not data[key].strip(): raise ValueError('Provide '+key)
    tokens=data['tokens']
    if not isinstance(tokens,dict) or not tokens: raise ValueError('Supply tokens first')
    for key,item in tokens.items():
        if not key or not isinstance(item,list) or len(item)!=2 or not all(isinstance(v,str) and v.strip() for v in item):
            raise ValueError('Expected [group, raw string] for '+key)
        # Previously extracted inventories may still put letterSpacing under space.
        if item[0]=='space' and kind(key,item[1])=='type':
            item[0]='type'
    def check(key):
        if key not in tokens: raise ValueError('Unknown token ID: '+str(key))
    for role in ROLES:
        if not data['roles'].get(role): raise ValueError('Map semantic role '+role)
    for role,key in data['roles'].items(): check(key)
    for label,ramp in data.get('ramps',[]):
        for key in ramp: check(key)
    for key in data.get('usage',{}): check(key)
    for label,bg,fg in data.get('pairs',[]): check(bg); check(fg)
    for row in data.get('types',[]):
        if not 3<=len(row)<=7: raise ValueError('Type row needs 3-7 items')
        for key in row[2:]:
            if key: check(key)
    scene=data['scene']
    if not all(scene.get(k) for k in ('title','action','items')) or any(len(row)!=3 for row in scene['items']):
        raise ValueError('Provide scene.title, scene.action and scene.items containing [name, category, description]')
    for t in data.get('themes',[]):
        if not t.get('name') or not t.get('values'): raise ValueError('Provide theme name and values')
        for key,value in t['values'].items():
            check(key)
            if not isinstance(value,str) or not value.strip(): raise ValueError('Invalid override '+key)
    for theme in [{'values':{}},*data.get('themes',[])]:
        variant={k:[g,theme['values'].get(k,v)] for k,(g,v) in tokens.items()}
        theme_values=expand(variant)
        if 'name' in theme: theme['resolved']=theme_values
        else: data['resolved']=theme_values
    return data

def build(args):
    data=validate(json.loads(text(args.model)))
    tpl=text(args.template or ASSETS/'page.html')
    if tpl.count('@@MODEL@@')!=1: raise ValueError('Expected exactly one @@MODEL@@')
    encoded=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c').replace('&',r'\u0026')
    return tpl.replace('@@MODEL@@',encoded),data

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    cmds=parser.add_subparsers(dest='cmd',required=True)
    ex=cmds.add_parser('extract')
    ex.add_argument('design',type=Path,nargs='?')
    ex.add_argument('--css',type=Path,action='append')
    ex.add_argument('--selector',default=':root')
    gen=cmds.add_parser('build')
    gen.add_argument('model',type=Path)
    gen.add_argument('--template',type=Path)
    for cmd in (gen,ex):
        cmd.add_argument('-o','--out',type=Path,required=True)
        cmd.add_argument('--replace',action='store_true',help='Refresh a known generated file')
    args=parser.parse_args()
    inputs=[getattr(args,'design',None),getattr(args,'model',None),getattr(args,'template',None),*(getattr(args,'css',None) or [])]
    if any(f and f.resolve()==args.out.resolve() for f in inputs): raise ValueError('Output must differ from inputs')
    if args.cmd=='extract':
        data=extract(args)
        output=json.dumps(data,indent=2,ensure_ascii=False)+'\n'
    else:
        output,data=build(args)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('w' if args.replace else 'x',encoding='utf-8') as f: f.write(output)
    print(args.out, len(data['tokens']), 'entries')
if __name__=='__main__':
    try: main()
    except (OSError,ValueError,KeyError,TypeError,ImportError) as e: sys.exit(str(e))
