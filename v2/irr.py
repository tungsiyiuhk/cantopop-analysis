# -*- coding: utf-8 -*-
import csv
def load(p):
    d = {}
    for r in csv.DictReader(open(p, encoding='utf-8'), delimiter='\t'):
        d[r['id']] = r
    return d
lex = load('irr_lexicon.tsv')
hum = load('irr_coding.tsv')
cols = ['DM','CM','ID','PD','AW','J']
print(f"{'cat':<4}{'agree%':>8}{'kappa':>8}{'prec':>8}{'recall':>8}{'N1(lex)':>8}{'N1(hum)':>8}")
tot_n = len(lex)
for c in cols:
    a = b = c_ = d = 0
    for i in lex:
        x = int(lex[i][c]); y = int(hum[i][c])
        if x == y: a += 1
        if x == 1 and y == 1: b += 1
        if x == 1 and y == 0: c_ += 1
        if x == 0 and y == 1: d += 1
    po = a / tot_n
    p1 = (b + c_) / tot_n; q1 = (b + d) / tot_n
    pe = p1 * q1 + (1 - p1) * (1 - q1)
    kappa = (po - pe) / (1 - pe) if pe != 1 else 0
    prec = b / (b + c_) if (b + c_) else 0
    rec = b / (b + d) if (b + d) else 0
    print(f"{c:<4}{po*100:>7.1f}%{kappa:>8.2f}{prec:>8.2f}{rec:>8.2f}{b+c_:>8}{b+d:>8}")
print(f"\ntotal lines compared: {tot_n}")
