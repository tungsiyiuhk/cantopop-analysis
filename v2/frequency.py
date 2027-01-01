# -*- coding: utf-8 -*-
"""大語料詞頻計數：對 93k 國語 + 100 粵語語料計每個陳腐詞嘅頻率，
用嚟客觀化「用濫咗」嘅判斷。用法：python3 frequency.py
需要 opencc（簡繁轉換）。"""
import csv, json, sys, os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
MORE = os.path.join(HERE, '..', '..', 'cantopop-analysis-moredata')

try:
    from opencc import OpenCC
    s2t = OpenCC('s2t'); t2s = OpenCC('t2s')
except ImportError:
    sys.exit('需要 opencc：pip install opencc-python-reimplemented')

from terms import CLICHE

def load_terms():
    terms = {}
    for term, cat in CLICHE.items():
        # 每詞兩式（簡/繁）配對
        terms.setdefault(term, cat)
        terms.setdefault(s2t.convert(term), cat)
        terms.setdefault(t2s.convert(term), cat)
    return terms

def main():
    terms = load_terms()
    cats = defaultdict(int)
    for term, cat in terms.items():
        cats[term] = cat

    # ---- mandarin 93k（簡體） ----
    freq_m = defaultdict(int)
    total_m = 0
    with open(os.path.join(MORE, 'mandarin.json'), encoding='utf-8') as f:
        data = json.load(f)
    total_m = len(data)
    term_list = list(terms.keys())
    for rec in data:
        ly = rec.get('lyric', '') or ''
        for t in term_list:
            if t in ly:
                freq_m[t] += 1
    del data

    # ---- cantopop 100 首（繁體），按歌聚合 ----
    rows = list(csv.DictReader(open(os.path.join(MORE, 'cantopop.tsv'), encoding='utf-8'), delimiter='\t'))
    song_lyrics = defaultdict(list)
    for r in rows:
        song_lyrics[r['song ID']].append(r['Lyrics'])
    total_c = len(song_lyrics)
    freq_c = defaultdict(int)
    for sid, lines in song_lyrics.items():
        ly = '\n'.join(lines)
        for t in term_list:
            if t in ly:
                freq_c[t] += 1

    # ---- 輸出：用「原詞」做 key（去重簡繁變體） ----
    # 建立 原詞 -> 所有變體
    origin = {}
    for term, cat in CLICHE.items():
        origin[term] = cat

    out = []
    for term, cat in sorted(origin.items()):
        variants = {term, s2t.convert(term), t2s.convert(term)}
        fm = sum(freq_m[v] for v in variants)
        fc = sum(freq_c[v] for v in variants)
        out.append((term, cat, fm, fc, total_m, total_c))

    with open(os.path.join(HERE, 'term_frequency.tsv'), 'w', encoding='utf-8') as f:
        f.write('term\tcategory\tmandarin_freq\tmandarin_pct\tcantopop_freq\tcantopop_pct\n')
        for term, cat, fm, fc, tm, tc in sorted(out, key=lambda x: -x[2]):
            f.write(f"{term}\t{cat}\t{fm}\t{fm/tm*100:.2f}%\t{fc}\t{fc/tc*100:.0f}%\n")

    # 打印摘要
    print(f'mandarin corpus: {total_m} songs; cantopop corpus: {total_c} songs')
    print('\n=== 高頻詞（mandarin，前 40，＝真係俾人用死） ===')
    for term, cat, fm, fc, tm, tc in sorted(out, key=lambda x: -x[2])[:40]:
        print(f"  {fm:>6} ({fm/tm*100:.1f}%)  [{cat}] {term}")
    print('\n=== 低頻詞（mandarin，<10 首，＝罕見／近期模板） ===')
    for term, cat, fm, fc, tm, tc in sorted(out, key=lambda x: x[2]):
        if 0 < fm < 10:
            print(f"  {fm:>6} ({fm/tm*100:.2f}%)  [{cat}] {term}")

if __name__ == '__main__':
    main()
