"""Converteix el banc d'Explora (src/temes) en un fitxer per curs per a El Gran Repte: bank/cN.js
Ús: python3 tools/build_bank.py <carpeta src/temes d'Explora> <carpeta de sortida>"""
import json, os, re, sys, random, glob
SRC, OUT = sys.argv[1], sys.argv[2]
random.seed(7)
DIRS = {1: 'c1', 2: '.', 3: 'c3', 4: 'c4', 5: 'c5', 6: 'c6', 7: 'eso/c7', 8: 'eso/c8'}
LANG = {'ca': 'ca', 'ma': 'ca', 'bi': 'ca', 'hi': 'ca', 'es': 'es', 'en': 'en'}
TF = {'ca': ('Cert', 'Fals'), 'es': ('Verdadero', 'Falso'), 'en': ('True', 'False')}
ERRQ = {'ca': 'Quina paraula està malament?', 'es': '¿Qué palabra está mal escrita?', 'en': 'Which word is wrong?'}
TFQ = {'ca': 'Cert o fals?', 'es': '¿Verdadero o falso?', 'en': 'True or false?'}
DEF = {'ca': r"^(com s'anomena|com es diu|com en diem|com anomenem|quin nom rep|què és|qui és|com es diuen|quin és el nom)",
       'es': r"^¿?(cómo se llama|cómo se dice|qué es|quién es|qué nombre recibe|cómo se denomina|cómo llamamos)",
       'en': r"^(what do you call|what do we call|what is the name|what's the name|who is|what is a|what is an)"}
BAD = {'ca': r"(quants|quantes|quina|quin |quines|quins|tria|escull|marca|correcta|ben escrita|mal escrita|completa|ordena|llegeix|frase|opció|sinònim|antònim|plural|singular|femení|masculí)", 'es': r"(cuántos|cuántas|cuál|qué palabra|elige|marca|correcta|bien escrita|completa|ordena|lee|frase|opción|sinónimo|antónimo|plural|singular|femenino|masculino)", 'en': r"(how many|which|choose|correct|complete|order|read|sentence|opposite|plural|spell|word)"}
CLOCK = {h: chr(0x1F550 + h - 1) for h in range(1, 13)}; CLOCKH = {h: chr(0x1F55C + h - 1) for h in range(1, 13)}

def opt(x):
    x = str(x)
    if '|' in x: e, t = x.split('|', 1); return f'{e} {t}'.strip()
    return x
def fmt(v, lang):
    if isinstance(v, float) and not v.is_integer(): s = ('%g' % v)
    else: s = str(int(v))
    return s.replace('.', ',') if lang in ('ca', 'es') else s
def num_opts(a, lang):
    try: a = float(str(a).replace(',', '.'))
    except Exception: return None
    cands = [a + 1, a - 1, a + 2, a - 2, a + 10, a - 10, a * 2, round(a / 2, 2), a + 5, a - 5]
    if not a.is_integer(): cands = [round(a + d, 2) for d in (0.1, -0.1, 1, -1, 0.5, -0.5, 10)] + [round(a * 10, 2), round(a / 10, 3)]
    cands = [c for c in cands if c != a and (a < 0 or c >= 0)]
    seen, out = set(), []
    for c in cands:
        k = fmt(c, lang)
        if k in seen or k == fmt(a, lang): continue
        seen.add(k); out.append(k)
    random.shuffle(out)
    return [fmt(a, lang)] + out[:3] if len(out) >= 2 else None
def words_of(s): return [w for w in re.findall(r"[\w·'’-]+", s, re.U) if not w.isdigit()]
def single_word(a): return bool(re.fullmatch(r"[^\W\d_]{3,14}", a, re.U))

def build(course):
    base = os.path.join(SRC, DIRS[course])
    files = sorted(glob.glob(os.path.join(base, '*_*.json')), key=lambda f: (os.path.basename(f).split('_')[0], int(re.findall(r'_(\d+)', f)[-1])))
    subj = {}
    for f in files:
        sid, num = os.path.basename(f)[:-5].split('_'); num = int(num)
        if sid not in LANG: continue
        try: d = json.load(open(f, encoding='utf-8'))
        except Exception as e: print('skip', f, e); continue
        lang = LANG[sid]
        S = subj.setdefault(sid, {'lang': lang, 'units': [], 'q': [], 'pa': [], 'ord': [], 'cls': [], 'words': [], 'rw': []})
        u = len(S['units'])
        S['units'].append([d.get('t', f'Tema {num}'), d.get('i', '📘'), d.get('d', '')])
        for st in d.get('st', []):
            lv = int(st.get('lvl', 2) or 2)
            for e in st.get('ex', []):
                k = e.get('k')
                why = e.get('why', '')
                if k == 'ch' and e.get('a') and e.get('w'):
                    x = {}
                    if e.get('e'): x['e'] = e['e']
                    if e.get('tb'): x['tb'] = e['tb']
                    S['q'].append([u, lv, e['q'], [opt(e['a'])] + [opt(w) for w in e['w']], why, x])
                    a = str(e['a'])
                    if '|' not in a and single_word(a) and len(e['q']) >= 18 and not re.search(BAD[lang], e['q'].lower()):
                        S['rw'].append([e['q'], a, u, 1 if re.search(DEF[lang], e['q'].strip().lower()) else 2])
                elif k == 'n' and 'a' in e:
                    o = num_opts(e['a'], lang)
                    if o: S['q'].append([u, lv, e['q'], o, why, {'e': e['e']} if e.get('e') else {}])
                elif k == 'wr' and re.fullmatch(r'-?\d+([.,]\d+)?', str(e.get('a', '')).strip()):
                    o = num_opts(str(e['a']).strip(), lang)
                    if o: S['q'].append([u, lv, e['q'] + (f" ({e['u']})" if e.get('u') else ''), o, why, {}])
                elif k in ('rd', 'ls'):
                    for qq in e.get('qs', []):
                        if qq.get('a') and qq.get('w'): S['q'].append([u, lv, qq['q'], [opt(qq['a'])] + [opt(w) for w in qq['w']], qq.get('why', ''), {'tx': e.get('tx', '')}])
                elif k == 'ps':
                    for qq in e.get('qs', []):
                        if qq.get('a') is None: continue
                        o = [opt(qq['a'])] + [opt(w) for w in qq['w']] if qq.get('w') else num_opts(qq['a'], lang)
                        if o: S['q'].append([u, max(lv, 2), qq['q'], o, qq.get('why', ''), {'tx': e.get('tx', '')}])
                elif k == 'vf' and 's' in e:
                    t, f_ = TF[lang]
                    S['q'].append([u, lv, TFQ[lang], [t, f_] if e.get('v') else [f_, t], why, {'tx': e['s'], 'vf': 1}])
                elif k == 'cloze' and len(e.get('a', [])) == 1 and e.get('w'):
                    S['q'].append([u, lv, e.get('q') or e['tx'].replace('___', '_____'), [e['a'][0]] + list(e['w']), why, {'tx': e['tx'].replace('___', '_____')} if e.get('q') else {}])
                elif k == 'err' and e.get('bad'):
                    others = [w for w in words_of(e['s']) if w.lower() != e['bad'].lower() and len(w) > 2]
                    random.shuffle(others); others = list(dict.fromkeys(others))[:3]
                    if len(others) >= 2: S['q'].append([u, lv, ERRQ[lang], [e['bad']] + others, f"S'escriu «{e.get('fix', '')}». " + why if lang == 'ca' else (f"Se escribe «{e.get('fix', '')}». " + why if lang == 'es' else f"It should be “{e.get('fix', '')}”. " + why), {'tx': e['s']}])
                elif k == 'clock' and e.get('m', 0) in (0, 30) and 1 <= e.get('h', 0) <= 12:
                    h, m = e['h'], e['m']; emo = CLOCK[h] if m == 0 else CLOCKH[h]
                    right = f'{h}:{m:02d}'; wrong = set()
                    while len(wrong) < 3:
                        hh = random.randint(1, 12); mm = random.choice([0, 30]); s = f'{hh}:{mm:02d}'
                        if s != right: wrong.add(s)
                    S['q'].append([u, lv, {'ca': 'Quina hora és?', 'es': '¿Qué hora es?', 'en': 'What time is it?'}[lang], [right] + sorted(wrong), '', {'e': emo}])
                elif k == 'pa' and len(e.get('p', [])) >= 3:
                    S['pa'].append([u, lv, [[opt(a), opt(b)] for a, b in e['p']]])
                    for a, b in e['p']:
                        a, b = str(a), str(b)
                        if single_word(a) and not a.isupper() and len(b) >= 10 and len(b.split()) >= 3 and '|' not in b and re.search(r'[a-z]', b): S['rw'].append([b[0].upper() + b[1:], a, u, 1])
                        elif single_word(b) and not b.isupper() and len(a) >= 10 and len(a.split()) >= 3 and '|' not in a and re.search(r'[a-z]', a): S['rw'].append([a[0].upper() + a[1:], b, u, 1])
                elif k == 'or' and e.get('s'):
                    S['ord'].append([u, lv, '', e['s'].split()])
                elif k == 'seq' and len(e.get('it', [])) >= 3:
                    S['ord'].append([u, lv, e.get('q', ''), [opt(x) for x in e['it']]])
                elif k == 'sort' and e.get('bins') and e.get('it'):
                    S['cls'].append([u, lv, e.get('q', ''), e['bins'], [[opt(a), b] for a, b in e['it']]])
                elif k in ('sp', 'gap') and e.get('w'):
                    S['words'].append([u, lv, e['w'], e.get('e', ''), why])
                    if e.get('e') and single_word(e['w']): S['rw'].append([e['e'], e['w'], u, 3])
    return subj

os.makedirs(OUT, exist_ok=True)
for c in DIRS:
    data = build(c)
    js = 'window.GRBANK = window.GRBANK || {};\nGRBANK[%d] = %s;\n' % (c, json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    open(os.path.join(OUT, f'c{c}.js'), 'w', encoding='utf-8').write(js)
    print(f'c{c}', f'{len(js)/1e6:.2f} MB', {k: (len(v['units']), len(v['q']), len(v['pa']), len(v['ord']), len(v['cls']), len(v['words']), len(v['rw'])) for k, v in data.items()})
