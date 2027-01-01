# -*- coding: utf-8 -*-
"""大語料高頻陳腐計分：對 100 首粵語 + 93k 國語歌，用「高頻陳腐詞」計密度分佈。
用法：python3 corpus_score.py（需要 opencc）"""
import csv, json, os, random, statistics as st
from collections import defaultdict
from opencc import OpenCC

HERE = os.path.dirname(os.path.abspath(__file__))
MORE = os.path.join(HERE, '..', '..', 'cantopop-analysis-moredata')
s2t = OpenCC('s2t'); t2s = OpenCC('t2s')

def load_high_freq(min_freq=100):
    freq = {}
    for r in csv.DictReader(open(os.path.join(HERE, 'term_frequency.tsv'), encoding='utf-8'), delimiter='\t'):
        freq[r['term']] = int(r['mandarin_freq'])
    from terms import CLICHE
    terms = set()
    for term, cat in CLICHE.items():
        if cat == 'AW': continue
        f = max(freq.get(term, 0), freq.get(s2t.convert(term), 0), freq.get(t2s.convert(term), 0))
        if f >= min_freq:
            terms.add(term)
            terms.add(s2t.convert(term))
            terms.add(t2s.convert(term))
    return terms

def nchars(s): return len(s.replace(' ', ''))

def score(lyric, terms):
    # 去重：每首歌計「獨特高頻陳腐詞」數
    hits = set()
    for t in terms:
        if t in lyric:
            hits.add(t)
    return len(hits), nchars(lyric)

def main():
    terms = load_high_freq()
    print('high-freq terms (incl variants):', len(terms))

    # ---- 100 粵語歌 ----
    rows = list(csv.DictReader(open(os.path.join(MORE, 'cantopop.tsv'), encoding='utf-8'), delimiter='\t'))
    song_lyrics = defaultdict(list)
    for r in rows:
        song_lyrics[r['song ID']].append(r['Lyrics'])
    canto = []
    for sid, lines in song_lyrics.items():
        ly = '\n'.join(lines)
        h, c = score(ly, terms)
        canto.append(dict(sid=sid, first=lines[0], hits=h, chars=c, d=h/c*100))
    print(f'\n=== 粵語 100 首（{len(canto)}）高頻陳腐密度 ===')
    ds = [s['d'] for s in canto]
    print(f'mean={st.mean(ds):.2f}  median={st.median(ds):.2f}  p25={sorted(ds)[len(ds)//4]:.2f}  p75={sorted(ds)[3*len(ds)//4]:.2f}  max={max(ds):.2f}')

    # ---- 93k 國語歌（全量） ----
    data = json.load(open(os.path.join(MORE, 'mandarin.json'), encoding='utf-8'))
    mand = []
    for rec in data:
        ly = rec.get('lyric', '') or ''
        h, c = score(ly, terms)
        if c > 0:
            mand.append(dict(name=rec.get('name','')[:30], singer=rec.get('singer',''), hits=h, chars=c, d=h/c*100))
    del data
    md = [s['d'] for s in mand]
    print(f'\n=== 國語 {len(mand)} 首高頻陳腐密度 ===')
    print(f'mean={st.mean(md):.2f}  median={st.median(md):.2f}  p25={sorted(md)[len(md)//4]:.2f}  p75={sorted(md)[3*len(md)//4]:.2f}  max={max(md):.2f}')

    # ---- 對比（bootstrap 均值差 + 各分位） ----
    print('\n=== 粵語 vs 國語 對比 ===')
    obs = st.mean(ds) - st.mean(md)
    rnd = random.Random(0)
    diffs = []
    for _ in range(10000):
        a = [rnd.choice(ds) for _ in ds]
        b = [rnd.choice(md) for _ in md]
        diffs.append(st.mean(a) - st.mean(b))
    diffs.sort()
    print(f'均值差 粵-國 = {obs:.2f}  bootstrap95%CI [{diffs[250]:.2f}, {diffs[9750]:.2f}]')

    # ---- 粵語 top / bottom ----
    print('\n=== 粵語 高頻陳腐密度 top15 ===')
    for s in sorted(canto, key=lambda x: -x['d'])[:15]:
        print(f"  {s['d']:5.2f}  {s['sid']:<8} {s['first'][:28]}")
    print('=== 粵語 高頻陳腐密度 bottom15 ===')
    for s in sorted(canto, key=lambda x: x['d'])[:15]:
        print(f"  {s['d']:5.2f}  {s['sid']:<8} {s['first'][:28]}")

    # 保存
    with open(os.path.join(HERE, 'corpus_score.tsv'), 'w', encoding='utf-8') as f:
        f.write('corpus\tsong\tsinger\thits\tchars\tdensity\n')
        for s in sorted(canto, key=lambda x: -x['d']):
            f.write(f"canto\t{s['sid']}\t\t{s['hits']}\t{s['chars']}\t{s['d']:.3f}\n")
        for s in mand:
            f.write(f"mandarin\t{s['name']}\t{s['singer']}\t{s['hits']}\t{s['chars']}\t{s['d']:.3f}\n")
    print('\nwrote corpus_score.tsv')

if __name__ == '__main__':
    main()
