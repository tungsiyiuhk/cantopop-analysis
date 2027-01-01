# -*- coding: utf-8 -*-
"""v2 可復現計分器。用法：python3 score.py"""
import re, csv, glob, json, random, statistics as st
from terms import CLICHE, FRESH, J_TERMS
from lexicon import J_CUES, J_DIRECT, PERSON

random.seed(0)
HERE = __file__.rsplit('/', 1)[0]
CATS = ['DM', 'CM', 'ID', 'PD', 'AW']

# ---------- 1. load lyrics (pre-converted to traditional via opencc) ----------
def parse_lyrics():
    songs = json.load(open(f'{HERE}/lyrics.json', encoding='utf-8'))
    for s in songs:
        if 'lines_t' not in s:
            s['lines_t'] = s['lines']
    return songs

def corrected_group(title):
    if title == '世界贈予我的': return '國語-主流(對照)'
    if title == '玻璃': return '國語-香港歌手'
    if title == '晚風心裡吹': return '粵語-港風(抖音)'
    return None

# ---------- 2. score one line ----------
def score_line(line):
    hits = [(t, c) for t, c in CLICHE.items() if t in line]
    # 最長配對優先：一個詞係另一個命中詞嘅子串就唔重複計（避免「不羈的風」同「不羈」各計一次）
    terms = [h[0] for h in hits]
    hits = [h for h in hits if not any(h[0] != t and h[0] in t for t in terms)]
    d = {c: [] for c in CATS}
    for term, cat in hits:
        d[cat].append(term)
    cliche = d['DM'] + d['CM'] + d['ID'] + d['PD']
    has_person = any(p in line for p in PERSON)
    has_cue = any(c in line for c in J_CUES)
    has_direct = any(c in line for c in J_DIRECT)
    has_jterm = any(t in line for t in J_TERMS)
    J = (has_person and has_cue) or has_direct or has_jterm
    return d, cliche, J

def nchars(line):
    return len(re.sub(r'\s', '', line))

# ---------- 3. aggregate ----------
def analyze(songs):
    rows = []
    for s in songs:
        seen = set()
        for i, (ln, lnt) in enumerate(zip(s['lines'], s['lines_t']), 1):
            d, cliche, J = score_line(lnt)
            cg = corrected_group(s['title']) or s['group']
            rows.append(dict(song=s['title'], group=s['group'], cgroup=cg,
                             lang=s['lang'], channel=s['channel'],
                             line_no=i, line=ln, uniq=ln not in seen,
                             DM=len(d['DM']), CM=len(d['CM']), ID=len(d['ID']),
                             PD=len(d['PD']), AW=len(d['AW']), CLICHE=len(cliche),
                             J=J, terms='|'.join(cliche)))
            seen.add(ln)
    return rows

def song_stats(rows, songs):
    out = []
    for s in songs:
        rr = [r for r in rows if r['song'] == s['title']]
        uniq = [r for r in rr if r['uniq']]
        ssum = lambda key, rs: sum(r[key] for r in rs)
        chars_tok = sum(nchars(r['line']) for r in rr)
        chars_uni = sum(nchars(r['line']) for r in uniq)
        out.append(dict(
            title=s['title'], group=s['group'],
            cgroup=corrected_group(s['title']) or s['group'],
            n_lines=len(rr), n_uniq=len(uniq), chars=chars_tok,
            cliche_tok=ssum('CLICHE', rr), cliche_uniq=ssum('CLICHE', uniq),
            aw_tok=ssum('AW', rr), aw_uniq=ssum('AW', uniq),
            dm=ssum('DM', rr), cm=ssum('CM', rr), idm=ssum('ID', rr), pd=ssum('PD', rr),
            j_uniq=sum(1 for r in uniq if r['J']), j_tok=sum(1 for r in rr if r['J']),
            cliche_per100=ssum('CLICHE', rr) / chars_tok * 100,
            cliche_per100uniq=ssum('CLICHE', uniq) / chars_uni * 100,
            aw_per100=ssum('AW', rr) / chars_tok * 100,
        ))
    return out

# ---------- 4. stats ----------
def mean(xs): return st.mean(xs) if xs else float('nan')

def bootstrap_ci(a, b, key, reps=20000):
    ds = []
    for _ in range(reps):
        sa = [random.choice(a) for _ in a]; sb = [random.choice(b) for _ in b]
        ds.append(mean([x[key] for x in sa]) - mean([x[key] for x in sb]))
    ds.sort(); return ds[int(.025*reps)], ds[int(.975*reps)]

def perm_p(a, b, key, reps=20000):
    obs = mean([x[key] for x in a]) - mean([x[key] for x in b])
    pool = a + b; n1 = len(a); cnt = 0
    for _ in range(reps):
        random.shuffle(pool)
        dd = mean([x[key] for x in pool[:n1]]) - mean([x[key] for x in pool[n1:]])
        if abs(dd) >= abs(obs): cnt += 1
    return obs, cnt / reps

def main():
    songs = parse_lyrics()
    rows = analyze(songs)
    stats = song_stats(rows, songs)

    with open(f'{HERE}/annotations.tsv', 'w', encoding='utf-8') as f:
        f.write('\t'.join(['song', 'cgroup', 'line_no', 'line', 'uniq',
                           'DM', 'CM', 'ID', 'PD', 'AW', 'CLICHE', 'J', 'terms']) + '\n')
        for r in rows:
            f.write('\t'.join(map(str, [r['song'], r['cgroup'], r['line_no'], r['line'],
                                        int(r['uniq']), r['DM'], r['CM'], r['ID'], r['PD'],
                                        r['AW'], r['CLICHE'], int(r['J']), r['terms']])) + '\n')

    cols = ['title', 'group', 'cgroup', 'n_lines', 'n_uniq', 'chars',
            'cliche_tok', 'cliche_uniq', 'dm', 'cm', 'idm', 'pd', 'aw_tok',
            'j_uniq', 'j_tok', 'cliche_per100', 'cliche_per100uniq', 'aw_per100']
    with open(f'{HERE}/scores.csv', 'w', encoding='utf-8') as f:
        f.write(','.join(cols) + '\n')
        for s in stats:
            f.write(','.join(str(s[c]) for c in cols) + '\n')

    groups = {}
    for s in stats:
        groups.setdefault(s['cgroup'], []).append(s)
    print('=== corrected group means (per-100-chars cliché density) ===')
    for g in sorted(groups):
        v = groups[g]
        print(f"{g:<22} k={len(v):>2} mean_cliche/100字={mean([x['cliche_per100'] for x in v]):.2f} "
              f"mean_cliche_uniq={mean([x['cliche_uniq'] for x in v]):.1f} "
              f"mean_AW/100字={mean([x['aw_per100'] for x in v]):.2f} "
              f"J%={mean([x['j_uniq']/x['n_uniq'] for x in v])*100:.0f}")

    print('\n=== key contrasts (bootstrap 95% CI + permutation p, per-100字) ===')
    for a, b in [('國語-抖音', '粵語-經典'), ('國語-抖音', '國語-經典對照'),
                 ('國語-綜藝', '粵語-經典'), ('國語-綜藝', '國語-經典對照')]:
        if a in groups and b in groups:
            ci = bootstrap_ci(groups[a], groups[b], 'cliche_per100')
            obs, p = perm_p(groups[a], groups[b], 'cliche_per100')
            print(f"{a} vs {b}: diff={obs:.3f} 95%CI[{ci[0]:.3f},{ci[1]:.3f}] p≈{p:.3f}")

    hk = [s for s in stats if s['cgroup'] == '粵語-當代']
    wf = [s for s in stats if s['title'] == '晚風心裡吹']
    if hk and wf:
        print(f"\n粵語-香港主流當代 (k={len(hk)}) cliche/100字 = {mean([x['cliche_per100'] for x in hk]):.2f}")
        print(f"晚風心裡吹 (n=1) cliche/100字 = {wf[0]['cliche_per100']:.2f}")

    print('\n=== category composition (token counts, mean per song) ===')
    for g in sorted(groups):
        v = groups[g]
        print(f"{g:<22} DM={mean([x['dm'] for x in v]):.1f} CM={mean([x['cm'] for x in v]):.1f} "
              f"ID={mean([x['idm'] for x in v]):.1f} PD={mean([x['pd'] for x in v]):.1f} "
              f"AW={mean([x['aw_tok'] for x in v]):.1f}")

    with open(f'{HERE}/stats.json', 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print(f"\nwrote annotations.tsv, scores.csv, stats.json ({len(rows)} rows)")

if __name__ == '__main__':
    main()
