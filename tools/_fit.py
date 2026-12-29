# -*- coding: utf-8 -*-
"""床に物を並べて入るかを調べる（products/fit.html の表と、ツールの検算に使う）。2026-12-29

items = [(奥へ向かう長さa, 幅b)]。90度の回転あり、重なり・はみ出しなし。左上の角から順に置く総当たり。
items の3つめが真なら、入口から入れて向きを変えられるかも見る（ow=入口の幅、full=すきまを引く前の奥行）。
JS 側（build-fit.py の中の pack）と同じ手順にしてあるので、直すときは両方を直す。
"""
import math

LIMIT = 6000


def turn_ok(w, a, b, ow, W, D):
    """間口の向きに w を取って置けるか。入口より長い辺を横向きにするには、中で向きを変えられる広さが要る
    （物の対角線が、内寸の短いほうに収まること）。入口の幅が公式に無いときは見ない"""
    return not ow or w <= ow or math.hypot(a, b) <= min(W, D)


def pack(W, D, items, ow=0, full=None):
    its = sorted((tuple(t) + (False,))[:3] for t in items)
    its.sort(key=lambda t: (-t[0] * t[1], -max(t[0], t[1])))
    full = full or D
    if sum(a * b for a, b, _ in its) > W * D + 1:
        return None
    n = [0]

    def rec(i, placed, pts):
        if i == len(its):
            return placed
        n[0] += 1
        if n[0] > LIMIT:
            return None
        a, b, big = its[i]
        dirs = ((a, b), (b, a)) if a != b else ((a, b),)
        for x, y in pts:
            for w, d in dirs:
                if big and not turn_ok(w, a, b, ow, W, full):
                    continue
                if x + w > W + .5 or y + d > D + .5:
                    continue
                if any(x < px + pw - .5 and px < x + w - .5 and y < py + pd - .5 and py < y + d - .5 for px, py, pw, pd, _ in placed):
                    continue
                np = sorted(set(q for q in pts if q != (x, y)) | {(x + w, y), (x, y + d)} | {(x + w, 0), (0, y + d)}, key=lambda q: (q[1], q[0]))
                r = rec(i + 1, placed + [(x, y, w, d, i)], np)
                if r:
                    return r
        return None
    r = rec(0, [], [(0, 0)])
    return r
