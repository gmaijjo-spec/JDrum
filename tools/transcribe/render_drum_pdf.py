#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_drum_pdf.py — PAS 표준 드럼 악보 → A4 벡터 PDF 조판 엔진 (v1.0)

  JSON(drum-score/v1 또는 drum-book/v1) → 출판용 A4 세로 벡터 PDF

  · 표기 기준: PAS Drumset Notation Standard (Norman Weinberg)
      - 중립 퍼커션 클레프(두 세로 막대)
      - 손 파트(심벌·하이햇·스네어·탐) = 기둥 위(↑) / 발 파트(킥·하이햇 페달) = 기둥 아래(↓)
      - 5선지 위치·음표머리 종류는 아래 INSTRUMENTS 표에 고정
  · 모든 선·음표머리·빔·꼬리·기호를 ReportLab 벡터 명령으로 직접 그린다(래스터 없음, 300dpi+ 인쇄 등급).

사용 예:
  python3 render_drum_pdf.py samples/sample1_basic_etude.json -o out.pdf
  python3 render_drum_pdf.py book.json -o book.pdf --png-prefix preview --dpi 150
  python3 build_sample.py          # 3쪽 샘플(기준표 + 악보 2종) + PNG 미리보기

의존: reportlab, Noto Serif/Sans KR(work/pdf-fonts), Liberation Serif(시스템), (선택) PyMuPDF/Pillow 미리보기
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

from reportlab.lib.colors import HexColor, white
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas

# --------------------------------------------------------------------------
# 0. 기본 상수 · 폰트 · 색
# --------------------------------------------------------------------------
PAGE_W_MM, PAGE_H_MM = 210.0, 297.0
HERE = os.path.dirname(os.path.abspath(__file__))

# 색 (인쇄용: 먹색 + 네이비 포인트 + 앰버 보조)
INK = HexColor('#14181d')
INK_SOFT = HexColor('#3a444f')
GREY = HexColor('#6b7480')
GREY_L = HexColor('#98a1ac')
RULE = HexColor('#c3ccd7')
NAVY = HexColor('#1c3a5a')
NAVY_SOFT = HexColor('#3d6b96')
NAVY_TINT = HexColor('#e9eff5')
NAVY_TINT2 = HexColor('#f3f6fa')
GOLD = HexColor('#a8691a')
GOLD_TINT = HexColor('#f7eedf')
WHITE = white

# GitHub Actions용 사본: 폰트를 tools/transcribe/fonts/ 에 함께 넣어 두므로
# Liberation Serif도 상대 이름을 먼저 찾는다(로컬 작업실에서는 지금까지와 동일하게 동작).
_FONT_FILES = {
    'Sans':    ['NotoSansKR-Regular.ttf', '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'],
    'SansB':   ['NotoSansKR-Bold.ttf'],
    'Serif':   ['NotoSerifKR-Regular.ttf', '/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf'],
    'SerifSB': ['NotoSerifKR-SemiBold.ttf'],
    'MusI':    ['LiberationSerif-BoldItalic.ttf', '/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf'],
    'MusB':    ['LiberationSerif-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'],
    'MusR':    ['LiberationSerif-Regular.ttf', '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf'],
    'MusIt':   ['LiberationSerif-Italic.ttf', '/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf'],
}
_FONT_DIRS = [os.path.join(HERE, 'fonts'), os.path.join(HERE, '..', 'pdf-fonts'),
              '/workspace/work/pdf-fonts', '/usr/share/fonts/pickle-hwp']
_FONTS_READY = False
TEXT_AUDIT = None      # list로 두면 T()가 그린 모든 글자의 경계상자(mm)를 기록한다(겹침 검사용)
CURRENT_PAGE = 1


def register_fonts():
    global _FONTS_READY
    if _FONTS_READY:
        return
    for name, cands in _FONT_FILES.items():
        path = None
        for cand in cands:
            if os.path.isabs(cand):
                if os.path.exists(cand):
                    path = cand
                    break
                continue
            for d in _FONT_DIRS:
                p = os.path.join(d, cand)
                if os.path.exists(p):
                    path = p
                    break
            if path:
                break
        if path is None:
            raise FileNotFoundError('폰트를 찾을 수 없습니다: %s (%s)' % (name, cands[0]))
        pdfmetrics.registerFont(TTFont(name, path))
    pdfmetrics.registerFontFamily('Sans', normal='Sans', bold='SansB', italic='Sans', boldItalic='SansB')
    pdfmetrics.registerFontFamily('Serif', normal='Serif', bold='SerifSB', italic='Serif', boldItalic='SerifSB')
    _FONTS_READY = True


# top-down(mm) → reportlab pt 좌표
def Y(y_mm):
    return (PAGE_H_MM - y_mm) * mm


def tw(s, font, size, cs=0.0):
    """문자열 폭(mm)."""
    return (pdfmetrics.stringWidth(s, font, size) + cs * max(0, len(s) - 1)) / mm


def T(c, x, y, s, font='Sans', size=8.0, color=None, align='left', cs=0.0):
    """top-down mm 좌표에 글자 그리기. (x, y)는 baseline. 반환: 폭(mm)"""
    if color is None:
        color = INK
    c.saveState()
    w = tw(s, font, size, cs)
    X = x * mm
    if align == 'center':
        X -= w * mm / 2
    elif align == 'right':
        X -= w * mm
    if cs:
        to = c.beginText(X, Y(y))
        to.setFont(font, size)
        to.setCharSpace(cs)
        to.setFillColor(color)
        to.textOut(s)
        c.drawText(to)
    else:
        c.setFont(font, size)
        c.setFillColor(color)
        c.drawString(X, Y(y), s)
    c.restoreState()
    if TEXT_AUDIT is not None and s.strip():
        mmpt = 0.3528
        TEXT_AUDIT.append(dict(page=CURRENT_PAGE, x0=X / mm, x1=X / mm + w, y0=y - size * mmpt * 0.80,
                               y1=y + size * mmpt * 0.20, text=s, font=font, size=size))
    return w


def wrap_lines(s, font, size, max_w_mm):
    """한글·라틴 혼용 간단 줄바꿈(공백 우선, 필요 시 글자 단위)."""
    if not s:
        return []
    out = []
    for para in str(s).split('\n'):
        words = para.split(' ')
        line = ''
        for wd in words:
            cand = wd if not line else line + ' ' + wd
            if tw(cand, font, size) <= max_w_mm:
                line = cand
                continue
            if line:
                out.append(line)
                line = ''
            cur = ''
            for ch in wd:
                if tw(cur + ch, font, size) <= max_w_mm:
                    cur += ch
                else:
                    if cur:
                        out.append(cur)
                    cur = ch
            line = cur
        out.append(line)
    return out


def T_wrap(c, x, y, s, max_w, font='Sans', size=7.0, color=None, leading=1.42):
    """줄바꿈 텍스트. 반환: 다음 baseline y(mm)"""
    lines = wrap_lines(s, font, size, max_w)
    lh = size * 0.3528 * leading
    yy = y
    for ln in lines:
        T(c, x, yy, ln, font, size, color)
        yy += lh
    return yy


def rrect(c, x, y, w, h, r=1.5, fill=None, stroke=None, lw=0.6):
    """top-down mm 둥근 사각형."""
    c.saveState()
    if fill is not None:
        c.setFillColor(fill)
    if stroke is not None:
        c.setStrokeColor(stroke)
        c.setLineWidth(lw)
    c.roundRect(x * mm, Y(y + h), w * mm, h * mm, r * mm,
                stroke=1 if stroke is not None else 0, fill=1 if fill is not None else 0)
    c.restoreState()


def box(c, x, y, w, h, fill=None, stroke=None, lw=0.6):
    c.saveState()
    if fill is not None:
        c.setFillColor(fill)
    if stroke is not None:
        c.setStrokeColor(stroke)
        c.setLineWidth(lw)
    c.rect(x * mm, Y(y + h), w * mm, h * mm,
           stroke=1 if stroke is not None else 0, fill=1 if fill is not None else 0)
    c.restoreState()


def hline(c, x0, x1, y, color=RULE, lw=0.6, dash=None):
    c.saveState()
    c.setStrokeColor(color)
    c.setLineWidth(lw)
    if dash:
        c.setDash(dash)
    c.line(x0 * mm, Y(y), x1 * mm, Y(y))
    c.restoreState()


def vline(c, x, y0, y1, color=RULE, lw=0.6, dash=None):
    c.saveState()
    c.setStrokeColor(color)
    c.setLineWidth(lw)
    if dash:
        c.setDash(dash)
    c.line(x * mm, Y(y0), x * mm, Y(y1))
    c.restoreState()


# --------------------------------------------------------------------------
# 1. PAS 표준 악기 표 (단일 기준 — 코드·문서 공통)
#    step: 5선지 위치(0 = 제1선 E4, 2 = 제2선 G4, 4 = 제3선 B4, 6 = 제4선 D5, 8 = 제5선 F5, 10 = 위 덧줄 A5)
#    kind: 'normal' | 'x' | 'x_circle' | 'diamond' | 'ghost'
#    voice: 'up' = 손 파트(기둥 위) / 'down' = 발 파트(기둥 아래)
# --------------------------------------------------------------------------
INSTRUMENTS = {
    'crash1':      dict(step=10, kind='x_circle', voice='up',   kr='크래시 심벌 1', en='Crash Cymbal 1', pos='A5 · 위 덧줄 1개 · x + 원'),
    'crash2':      dict(step=12, kind='x_circle', voice='up',   kr='크래시 심벌 2', en='Crash Cymbal 2', pos='C6 · 위 덧줄 2개 · x + 원'),
    'ride':        dict(step=8,  kind='x',        voice='up',   kr='라이드 심벌', en='Ride Cymbal', pos='F5 · 제5선 · x'),
    'ride_bell':   dict(step=8,  kind='diamond',  voice='up',   kr='라이드 벨', en='Ride Bell', pos='F5 · 다이아몬드 머리'),
    'hh_closed':   dict(step=9,  kind='x',        voice='up',   sign='+', kr='하이햇 닫힘', en='Closed Hi-Hat', pos='G5 · 제5선 위 칸 · x'),
    'hh_half':     dict(step=9,  kind='x',        voice='up',   sign='ø', kr='하이햇 반열림', en='Half-Open Hi-Hat', pos='G5 · x + ø'),
    'hh_open':     dict(step=9,  kind='x',        voice='up',   sign='o', kr='하이햇 열림', en='Open Hi-Hat', pos='G5 · x + o'),
    'high_tom':    dict(step=7,  kind='normal',   voice='up',   kr='하이 탐 (탐 1)', en='High Tom', pos='E5 · 제4칸'),
    'mid_tom':     dict(step=6,  kind='normal',   voice='up',   kr='미드 탐 (탐 2)', en='Mid Tom', pos='D5 · 제4선'),
    'snare':       dict(step=5,  kind='normal',   voice='up',   kr='스네어 드럼', en='Snare Drum', pos='C5 · 제3칸'),
    'cross_stick': dict(step=5,  kind='x',        voice='up',   kr='크로스 스틱', en='Cross-Stick', pos='C5 · 제3칸 · x (림 클릭)'),
    'ghost':       dict(step=5,  kind='ghost',    voice='up',   kr='고스트 노트', en='Ghost Note', pos='C5 · (●) 괄호 음표'),
    'floor_tom':   dict(step=3,  kind='normal',   voice='up',   kr='플로어 탐', en='Floor Tom', pos='A4 · 제2칸'),
    'kick':        dict(step=1,  kind='normal',   voice='down', kr='베이스 드럼 (킥)', en='Bass Drum (Kick)', pos='F4 · 제1칸 · 기둥 아래'),
    'hh_pedal':    dict(step=-1, kind='x',        voice='down', kr='하이햇 페달', en='Hi-Hat Pedal (Chick)', pos='D4 · 제1선 아래 칸 · 기둥 아래'),
}

_INST_ALIASES = {
    'crash': 'crash1', 'crash_1': 'crash1', 'crash_cymbal_1': 'crash1', 'c1': 'crash1',
    'crash_2': 'crash2', 'crash_cymbal_2': 'crash2', 'c2': 'crash2',
    'ride_cymbal': 'ride', 'rc': 'ride', 'bell': 'ride_bell', 'ride_cymbal_bell': 'ride_bell', 'ridebell': 'ride_bell',
    'hh': 'hh_closed', 'hihat': 'hh_closed', 'hihat_closed': 'hh_closed', 'closed_hihat': 'hh_closed', 'closed_hi_hat': 'hh_closed',
    'hihat_open': 'hh_open', 'open_hihat': 'hh_open', 'open_hi_hat': 'hh_open', 'hh_o': 'hh_open',
    'hihat_half': 'hh_half', 'half_open_hihat': 'hh_half', 'half_open': 'hh_half', 'hh_pedal_open': 'hh_half',
    'tom1': 'high_tom', 'tom_1': 'high_tom', 'high': 'high_tom', 'tom_high': 'high_tom', 'hi_tom': 'high_tom',
    'tom2': 'mid_tom', 'tom_2': 'mid_tom', 'mid': 'mid_tom', 'tom_mid': 'mid_tom', 'mid_tom2': 'mid_tom',
    'sn': 'snare', 'sd': 'snare', 'snare_drum': 'snare',
    'snare_ghost': 'ghost', 'ghost_note': 'ghost', 'ghostnote': 'ghost', 'snare_ghost_note': 'ghost', 'ghost_snare': 'ghost',
    'crossstick': 'cross_stick', 'rim_click': 'cross_stick', 'rimclick': 'cross_stick', 'cross': 'cross_stick',
    'floor': 'floor_tom', 'low_tom': 'floor_tom', 'tom3': 'floor_tom', 'tom_3': 'floor_tom',
    'bd': 'kick', 'bass_drum': 'kick', 'kick_drum': 'kick', 'bass': 'kick', 'kd': 'kick',
    'hh_ped': 'hh_pedal', 'hihat_pedal': 'hh_pedal', 'hi_hat_pedal': 'hh_pedal', 'hh_foot': 'hh_pedal', 'hihat_foot': 'hh_pedal',
}

# 음표 값 (tick: 1/96 whole = 1/24 quarter)
NOTE_VALUES = {
    'whole':           dict(ticks=96, levels=0, stem=False, open=True),
    'half':            dict(ticks=48, levels=0, stem=True,  open=True),
    'quarter':         dict(ticks=24, levels=0, stem=True,  open=False),
    'eighth':          dict(ticks=12, levels=1, stem=True,  open=False),
    '16th':            dict(ticks=6,  levels=2, stem=True,  open=False),
    '32nd':            dict(ticks=3,  levels=3, stem=True,  open=False),
    'half_triplet':    dict(ticks=32, levels=0, stem=True,  open=True,  triplet=True),
    'quarter_triplet': dict(ticks=16, levels=0, stem=True,  open=False, triplet=True),
    'eighth_triplet':  dict(ticks=8,  levels=1, stem=True,  open=False, triplet=True),
    '16th_triplet':    dict(ticks=4,  levels=2, stem=True,  open=False, triplet=True),
}

_DUR_NAMES = {
    'whole': 96, 'half': 48, 'quarter': 24, 'eighth': 12, '16th': 6, '32nd': 3,
    'dotted_half': 72, 'dotted_quarter': 36, 'dotted_eighth': 18, 'dotted_16th': 9,
    'half_triplet': 32, 'quarter_triplet': 16, 'eighth_triplet': 8, '16th_triplet': 4,
    'w': 'whole', 'h': 'half', 'q': 'quarter', 'e': 'eighth', '8': 'eighth', 's': '16th',
    '16': '16th', '32': '32nd', '8t': 'eighth_triplet', '4t': 'quarter_triplet',
    'qt': 'quarter_triplet', 'et': 'eighth_triplet', 'hq': 'half_triplet',
    '1': 'whole', '2': 'half', '4': 'quarter',
}

# tick → (value, dots) 후보 (내림차순)
_CANDS_STRAIGHT = [(96, 'whole', 0), (72, 'half', 1), (48, 'half', 0), (36, 'quarter', 1),
                   (24, 'quarter', 0), (18, 'eighth', 1), (12, 'eighth', 0), (9, '16th', 1),
                   (6, '16th', 0), (3, '32nd', 0)]
_CANDS_TRIPLET = [(96, 'whole', 0), (48, 'half', 0), (32, 'half_triplet', 0), (24, 'quarter', 0),
                  (16, 'quarter_triplet', 0), (12, 'eighth', 0), (8, 'eighth_triplet', 0),
                  (6, '16th', 0), (4, '16th_triplet', 0), (3, '32nd', 0)]


def norm_inst(name):
    k = str(name).strip().lower().replace('-', '_').replace(' ', '_')
    k = _INST_ALIASES.get(k, k)
    if k not in INSTRUMENTS:
        raise KeyError('알 수 없는 악기 이름: %r (SCHEMA.md의 악기 표 참고)' % name)
    return k


def parse_beat(b):
    """beat 문자열('1', '2&', '3e', '4a', '1.5') 또는 숫자(1-기준 박) → tick."""
    if isinstance(b, (int, float)):
        return int(round((float(b) - 1.0) * 24.0))
    s = str(b).strip()
    try:
        return int(round((float(s) - 1.0) * 24.0))
    except ValueError:
        pass
    num = ''
    i = 0
    while i < len(s) and (s[i].isdigit() or s[i] == '.'):
        num += s[i]
        i += 1
    base = float(num) if num else 1.0
    suf = s[i:].strip()
    off = {'': 0.0, 'e': 0.25, '&': 0.5, 'a': 0.75, 't': 1.0 / 3.0, 'u': 2.0 / 3.0}[suf.lower()]
    return int(round((base - 1.0 + off) * 24.0))


def quantize_dur(ticks, triplet_feel):
    cands = _CANDS_TRIPLET if triplet_feel else _CANDS_STRAIGHT
    for tk, val, dots in cands:
        if tk <= ticks + 0.51:
            return val, dots
    return '32nd', 0


class Head:
    __slots__ = ('inst', 'step', 'kind', 'accent', 'sign', 'flam', 'fermata', 'stick', 'ghost')

    def __init__(self, inst, info, accent=False, sign=None, flam=False, fermata=False, stick=None, ghost=False):
        self.inst = inst
        self.step = info['step']
        self.kind = 'ghost' if (ghost or info['kind'] == 'ghost') else info['kind']
        self.accent = accent
        self.sign = sign if sign is not None else info.get('sign')
        self.flam = flam
        self.fermata = fermata
        self.stick = stick
        self.ghost = self.kind == 'ghost'


class Slot:
    __slots__ = ('tick', 'dur', 'value', 'dots', 'levels', 'stem', 'open', 'heads', 'voice',
                 'x', 'stem_x', 'u_hi', 'u_lo', 'u_top', 'u_bot', 'u_ext', 'u_bext', 'group', 'flags',
                 'triplet', 'beamed')

    def __init__(self, tick, dur, value, dots, heads, voice):
        self.tick = tick
        self.dur = dur
        self.value = value
        self.dots = dots
        nv = NOTE_VALUES[value]
        self.levels = nv['levels']
        self.stem = nv['stem']
        self.open = nv['open']
        self.triplet = nv.get('triplet', False)
        self.heads = heads
        self.voice = voice
        self.x = 0.0
        self.stem_x = 0.0
        self.u_hi = max(h.step for h in heads) / 2.0
        self.u_lo = min(h.step for h in heads) / 2.0
        self.u_top = 0.0
        self.u_bot = 0.0
        self.u_ext = 0.0
        self.u_bext = 0.0
        self.group = None
        self.flags = 0
        self.beamed = False


# --------------------------------------------------------------------------
# 2. 악보 파싱: measure JSON → voice별 Slot 목록
# --------------------------------------------------------------------------
KIND_HALF_WIDTH = {'normal': 0.57, 'ghost': 0.45, 'x': 0.50, 'diamond': 0.60, 'x_circle': 0.70}


def _resolve_collisions(heads):
    """같은 onset·같은 성부에서 머리가 겹치는 조합 정리 (PAS 관례)."""
    has_crash = any(h.kind == 'x_circle' for h in heads)
    has_bell = any(h.kind == 'diamond' for h in heads)
    out = []
    seen = set()
    for h in heads:
        # 같은 박에서 크래시(위 덧줄 원-x)가 있으면 하이햇(G5)·라이드(F5) x 머리는 생략 (PAS 관례)
        if has_crash and h.kind == 'x' and h.step in (8, 9):
            continue
        if has_bell and h.kind == 'x' and h.step == 8:
            continue
        key = h.step
        if key in seen and h.kind != 'x_circle':
            continue
        seen.add(key)
        out.append(h)
    return out


def parse_voice(events, voice, T, triplet_feel, beat_ticks):
    """이벤트 목록(전체) 중 voice에 해당하는 것만 모아 Slot 목록으로."""
    by_tick = {}
    for e in events:
        inst = norm_inst(e['inst'])
        info = INSTRUMENTS[inst]
        if info['voice'] != voice:
            continue
        if 'tick' in e:
            tk = int(round(float(e['tick'])))
        else:
            tk = parse_beat(e.get('beat', 1))
        tk = max(0, min(T - 1, tk))
        head = Head(inst, info,
                    accent=bool(e.get('accent', False)),
                    sign=e.get('sign', e.get('art')),
                    flam=bool(e.get('flam', False)),
                    fermata=bool(e.get('fermata', False)),
                    stick=e.get('stick'),
                    ghost=bool(e.get('ghost', False)))
        by_tick.setdefault(tk, []).append((head, e))
    ticks = sorted(by_tick)
    slots = []
    for i, tk in enumerate(ticks):
        nxt = ticks[i + 1] if i + 1 < len(ticks) else T
        gap = nxt - tk
        heads = []
        explicit = []
        for head, e in by_tick[tk]:
            heads.append(head)
            if 'dur' in e and e['dur'] is not None:
                d = e['dur']
                if isinstance(d, (int, float)):
                    explicit.append(float(d))
                else:
                    dk = str(d).strip().lower().replace('-', '_').replace(' ', '_')
                    if dk not in _DUR_NAMES:
                        raise KeyError('알 수 없는 dur: %r' % d)
                    dv = _DUR_NAMES[dk]
                    explicit.append(float(dv if not isinstance(dv, str) else NOTE_VALUES[dv]['ticks']))
        heads = _resolve_collisions(heads)
        if not heads:
            continue
        beat_rem = beat_ticks - (tk % beat_ticks)
        if explicit:
            dur = min(gap, min(explicit))
        elif gap <= beat_rem and gap <= 24:
            dur = gap
        else:
            dur = min(gap, beat_rem)
        dur = max(3, int(round(dur)))
        val, dots = quantize_dur(dur, triplet_feel)
        slots.append(Slot(tk, dur, val, dots, heads, voice))
    return slots


def parse_measure(measure, num, den, triplet_feel=False):
    T = int(round(num * 96.0 / den))
    if den == 8 and num % 3 == 0:
        beat_ticks = 36            # 6/8, 12/8 → 점사분음표(8분 3개) 단위 빔
    else:
        beat_ticks = 24            # 4/4, 3/4, 2/4 → 4분음표 단위 빔
    events = measure.get('events', [])
    hands = parse_voice(events, 'up', T, triplet_feel, beat_ticks)
    feet = parse_voice(events, 'down', T, triplet_feel, beat_ticks)
    return T, beat_ticks, hands, feet


# --------------------------------------------------------------------------
# 3. 조판 엔진 (벡터 그리기 기본요소)
# --------------------------------------------------------------------------
class Engraver:
    """ls = 5선지 줄 간격(pt). u = ls 단위(0 = 제1선, 4 = 제5선). y-up pt 좌표."""

    LW_STAFF = 0.135   # mm
    LW_BAR = 0.19
    LW_STEM = 0.185
    LW_LEDGER = 0.155
    LW_XHEAD = 0.29
    T_BEAM = 0.42      # 빔 두께 (u)
    G_BEAM = 0.30      # 빔 간격 (u)
    STEM_LEN = 3.5     # 기둥 길이 (u)

    def __init__(self, ls_mm=1.8):
        self.ls_mm = ls_mm
        self.ls = ls_mm * mm
        self._yb = 0.0

    # ---- y 변환 ----
    def y(self, yb, u):
        return yb + u * self.ls

    # ---- 5선지·클레프·박자표 ----
    def staff(self, c, x0, x1, yb):
        c.saveState()
        c.setStrokeColor(INK)
        c.setLineWidth(self.LW_STAFF)
        c.setLineCap(0)
        for i in range(5):
            yy = yb + i * self.ls
            c.line(x0, yy, x1, yy)
        c.restoreState()

    def clef_neutral(self, c, cx, yb):
        """중립 퍼커션 클레프 — 두 세로 막대(5선지 전체 높이)."""
        c.saveState()
        c.setFillColor(INK)
        w = 0.30 * self.ls
        for dx in (-0.47, 0.47):
            c.rect(cx + dx * self.ls - w / 2, yb, w, 4 * self.ls, stroke=0, fill=1)
        c.restoreState()

    def timesig(self, c, cx, yb, num, den):
        size = 2.82 * self.ls
        for digit, uc in ((str(num), 3.0), (str(den), 1.0)):
            c.saveState()
            c.setFont('MusB', size)
            c.setFillColor(INK)
            w = pdfmetrics.stringWidth(digit, 'MusB', size)
            cap = 0.662 * size
            c.drawString(cx - w / 2, yb + uc * self.ls - cap / 2, digit)
            c.restoreState()

    def barline(self, c, x, yb, thick=0.0, lw=None):
        c.saveState()
        c.setStrokeColor(INK)
        c.setLineCap(0)
        if thick > 0:
            c.setFillColor(INK)
            c.rect(x - thick * mm, yb, thick * mm, 4 * self.ls, stroke=0, fill=1)
        else:
            c.setLineWidth(lw if lw else self.LW_BAR)
            c.line(x, yb, x, yb + 4 * self.ls)
        c.restoreState()

    def repeat_dots(self, c, x, yb):
        c.saveState()
        c.setFillColor(INK)
        r = 0.145 * self.ls
        for uc in (1.5, 2.5):
            c.circle(x, yb + uc * self.ls, r, stroke=0, fill=1)
        c.restoreState()

    def repeat_start(self, c, x, yb):
        """||:  x = 마디 왼쪽 경계"""
        self.barline(c, x + 0.28 * mm, yb, thick=0.52)
        self.barline(c, x + 0.84 * mm, yb, lw=self.LW_BAR)
        self.repeat_dots(c, x + 1.58 * mm, yb)

    def repeat_end(self, c, x, yb):
        """:||  x = 마디 오른쪽 경계"""
        self.repeat_dots(c, x - 1.58 * mm, yb)
        self.barline(c, x - 0.84 * mm, yb, lw=self.LW_BAR)
        self.barline(c, x - 0.26 * mm, yb, thick=0.52)

    def final_barline(self, c, x, yb):
        self.barline(c, x - 0.80 * mm, yb, lw=self.LW_BAR)
        self.barline(c, x - 0.26 * mm, yb, thick=0.52)

    def ledger(self, c, x, step, half_u=1.08, lw=None):
        """step가 보표 밖(위: 10,12,... / 아래: -2,-4,...)이면 덧줄."""
        c.saveState()
        c.setStrokeColor(INK)
        c.setLineWidth(lw if lw else self.LW_LEDGER)
        c.setLineCap(0)
        yy = self._yb + step * self.ls / 2.0
        c.line(x - half_u * self.ls, yy, x + half_u * self.ls, yy)
        c.restoreState()

    # ---- 음표머리 ----
    def head(self, c, x, y, kind, filled=True, scale=1.0):
        ls = self.ls
        c.saveState()
        c.setStrokeColor(INK)
        c.setFillColor(INK)
        if kind == 'normal' or kind == 'ghost':
            sc = 0.84 if kind == 'ghost' else 1.0
            w = 1.14 * ls * sc * scale
            h = 0.80 * ls * sc * scale
            c.saveState()
            c.translate(x, y)
            c.rotate(-22)
            p = c.beginPath()
            p.ellipse(-w / 2, -h / 2, w, h)
            if filled:
                c.drawPath(p, stroke=0, fill=1)
            else:
                c.setLineWidth(0.22 * mm)
                c.drawPath(p, stroke=1, fill=0)
            c.restoreState()
            if kind == 'ghost':
                c.setLineWidth(0.145 * mm)
                c.setLineCap(1)
                bul = 0.69 * ls
                xe = 0.55 * ls
                yh = 0.60 * ls * scale
                for sgn in (-1, 1):
                    p2 = c.beginPath()
                    p2.moveTo(x + sgn * xe, y + yh)
                    p2.curveTo(x + sgn * (bul + 0.05 * ls), y + 0.38 * ls, x + sgn * (bul + 0.05 * ls), y - 0.38 * ls,
                               x + sgn * xe, y - yh)
                    c.drawPath(p2, stroke=1, fill=0)
        elif kind == 'x':
            wx, wy = 0.50 * ls * scale, 0.42 * ls * scale
            c.setLineWidth(self.LW_XHEAD * mm)
            c.setLineCap(0)
            c.line(x - wx, y - wy, x + wx, y + wy)
            c.line(x - wx, y + wy, x + wx, y - wy)
        elif kind == 'x_circle':
            r = 0.70 * ls * scale
            c.setFillColor(WHITE)
            c.circle(x, y, r, stroke=0, fill=1)          # 덧줄 가림
            c.setStrokeColor(INK)
            c.setLineWidth(0.225 * mm)
            c.circle(x, y, r, stroke=1, fill=0)
            wx, wy = 0.335 * ls * scale, 0.32 * ls * scale
            c.setLineWidth((self.LW_XHEAD - 0.02) * mm)
            c.line(x - wx, y - wy, x + wx, y + wy)
            c.line(x - wx, y + wy, x + wx, y - wy)
        elif kind == 'diamond':
            wx, wy = 0.60 * ls * scale, 0.66 * ls * scale
            c.setFillColor(WHITE)
            p = c.beginPath()
            p.moveTo(x, y + wy)
            p.lineTo(x + wx, y)
            p.lineTo(x, y - wy)
            p.lineTo(x - wx, y)
            p.close()
            c.drawPath(p, stroke=0, fill=1)
            c.setStrokeColor(INK)
            c.setLineWidth(0.235 * mm)
            c.setLineJoin(1)
            c.drawPath(p, stroke=1, fill=0)
        c.restoreState()

    def head_half_width_u(self, kind):
        return KIND_HALF_WIDTH.get(kind, 0.57)

    # ---- 하이햇 표기 o / + / ø ----
    def hh_sign(self, c, x, y_center, sign):
        ls = self.ls
        cy = y_center + (0.45 + 0.44) * ls
        r = 0.255 * ls
        c.saveState()
        c.setStrokeColor(INK)
        c.setLineWidth(0.17 * mm)
        c.setLineCap(1)
        c.setLineJoin(1)
        if sign == 'o':
            c.circle(x, cy, r, stroke=1, fill=0)
        elif sign == '+':
            c.line(x - r, cy, x + r, cy)
            c.line(x, cy - r, x, cy + r)
        elif sign in ('ø', 'o/', 'half'):
            c.circle(x, cy, r, stroke=1, fill=0)
            d = r * 0.72
            c.line(x - d, cy - d, x + d, cy + d)
        c.restoreState()

    # ---- 악센트 > ----
    def accent(self, c, cx, y_base, up=True):
        ls = self.ls
        w = 0.50 * ls
        h = 0.62 * ls
        c.saveState()
        c.setStrokeColor(INK)
        c.setLineWidth(0.24 * mm)
        c.setLineCap(0)
        c.setLineJoin(1)
        if up:
            c.line(cx - w, y_base, cx + w, y_base + h / 2)
            c.line(cx - w, y_base + h, cx + w, y_base + h / 2)
        else:
            c.line(cx - w, y_base, cx + w, y_base - h / 2)
            c.line(cx - w, y_base - h, cx + w, y_base - h / 2)
        c.restoreState()

    # ---- 꼬리(flag) ----
    def flag(self, c, x, y_tip, up=True, levels=1):
        ls = self.ls
        c.saveState()
        c.setFillColor(INK)
        c.translate(x, y_tip)
        if not up:
            c.scale(1, -1)
        for k in range(levels):
            off = k * 0.58 * ls
            p = c.beginPath()
            p.moveTo(0, -off)
            p.curveTo(0.62 * ls, -off + 0.06 * ls, 1.06 * ls, -off - 0.40 * ls, 0.86 * ls, -off - 1.30 * ls)
            p.curveTo(0.93 * ls, -off - 0.80 * ls, 0.62 * ls, -off - 0.44 * ls, 0, -off - 0.27 * ls)
            p.close()
            c.drawPath(p, stroke=0, fill=1)
        c.restoreState()

    # ---- 페르마타 ----
    def fermata(self, c, cx, y0):
        ls = self.ls
        c.saveState()
        c.setStrokeColor(INK)
        c.setFillColor(INK)
        c.setLineWidth(0.20 * mm)
        c.setLineCap(1)
        p = c.beginPath()
        p.moveTo(cx - 0.66 * ls, y0)
        p.curveTo(cx - 0.46 * ls, y0 + 0.72 * ls, cx + 0.46 * ls, y0 + 0.72 * ls, cx + 0.66 * ls, y0)
        c.drawPath(p, stroke=1, fill=0)
        c.circle(cx, y0 + 0.24 * ls, 0.135 * ls, stroke=0, fill=1)
        c.restoreState()

    # ---- 단품 음표(범례·카드용) ----
    def simple_note(self, c, x, yb, step, kind='normal', dur='quarter', up=True, accent=False,
                    flam=False, fermata=False, sign=None, ghost=False):
        """단품 음표(빔 없음). 범례·아티큘레이션 카드·기호 표에서 사용."""
        self._yb = yb
        yc = yb + step * self.ls / 2.0
        filled = dur not in ('half', 'whole')
        if ghost:
            kind = 'ghost'
        if step >= 10:
            for st in range(10, step + 1, 2):
                hw = 0.95 if (kind == 'x_circle' and st == step) else 1.16
                self.ledger(c, x, st, half_u=hw)
        if step <= -2:
            for st in range(-2, step - 1, -2):
                self.ledger(c, x, st, half_u=1.08)
        if flam:
            gx = x - 1.34 * self.ls
            gyc = yc
            self.head(c, gx, gyc, 'normal', filled=True, scale=0.60)
            sx = gx + 0.37 * self.ls if up else gx - 0.37 * self.ls
            if up:
                y1, y2 = gyc, gyc + 2.05 * self.ls
            else:
                y1, y2 = gyc, gyc - 2.05 * self.ls
            c.saveState()
            c.setStrokeColor(INK)
            c.setLineWidth(self.LW_STEM)
            c.line(sx, y1, sx, y2)
            c.restoreState()
            c.saveState()
            c.setStrokeColor(INK)
            c.setLineWidth(0.19 * mm)
            ym = (y1 + y2) / 2
            c.line(sx - 0.36 * self.ls, ym - 0.28 * self.ls, sx + 0.36 * self.ls, ym + 0.28 * self.ls)
            c.restoreState()
        self.head(c, x, yc, kind, filled=filled)
        if sign:
            self.hh_sign(c, x, yc, sign)
        hw = max(0.57, KIND_HALF_WIDTH.get(kind, 0.57))
        if kind == 'ghost':
            hw = 0.46
        if dur != 'whole':
            lev = NOTE_VALUES.get(dur, {}).get('levels', 0)
            if up:
                sx = x + hw * self.ls
                y1 = yc
                y2 = yc + self.STEM_LEN * self.ls
                if lev > 0:
                    y2 = yc + 3.3 * self.ls
                c.saveState(); c.setStrokeColor(INK); c.setLineWidth(self.LW_STEM); c.line(sx, y1, sx, y2); c.restoreState()
                if lev > 0:
                    self.flag(c, sx, y2, up=True, levels=lev)
            else:
                sx = x - hw * self.ls
                y1 = yc
                y2 = yc - self.STEM_LEN * self.ls
                if lev > 0:
                    y2 = yc - 3.3 * self.ls
                c.saveState(); c.setStrokeColor(INK); c.setLineWidth(self.LW_STEM); c.line(sx, y1, sx, y2); c.restoreState()
                if lev > 0:
                    self.flag(c, sx, y2, up=False, levels=lev)
        if accent:
            if up:
                top = yc + (3.3 if dur != 'whole' else 1.1) * self.ls
                self.accent(c, x, top + 0.34 * self.ls, up=True)
            else:
                bot = yc - 3.3 * self.ls
                self.accent(c, x, bot - 0.34 * self.ls, up=False)
        if fermata:
            self.fermata(c, x, yb + 6.55 * self.ls)

    def rest_whole(self, c, x, yb):
        """온쉼표(제4선에 매답)."""
        ls = self.ls
        c.saveState()
        c.setFillColor(INK)
        w, h = 1.25 * ls, 0.52 * ls
        c.rect(x - w / 2, yb + 3 * ls - h, w, h, stroke=0, fill=1)
        c.restoreState()

    def rest(self, c, x, yb, kind='quarter'):
        """쉼표(벡터) — 'quarter' / 'eighth' / 'dotted_quarter' / 'dotted_eighth' / 'half' / 'whole'.
        12/8 도입부(점4분 쉼표) 등 중간 쉼표 표기에 쓴다. x = 쉼표 중심, yb = 보표 밑(line 1) y(pt)."""
        ls = self.ls
        k = str(kind or 'quarter').strip().lower().replace('-', '_').replace(' ', '_')
        dotted = k.startswith('dotted_') or k == 'dot'
        base = k.replace('dotted_', '') if k.startswith('dotted_') else k
        if base in ('w', 'whole', 'semibreve'):
            self.rest_whole(c, x, yb)
            return
        if base in ('h', 'half', 'minim'):
            # 반쉼표 — 제3선 위 작은 직사각형
            c.saveState(); c.setFillColor(INK)
            w, h = 1.10 * ls, 0.36 * ls
            c.rect(x - w / 2, yb + 2 * ls, w, h, stroke=0, fill=1); c.restoreState()
            return
        c.saveState()
        c.setStrokeColor(INK); c.setFillColor(INK); c.setLineCap(0); c.setLineJoin(0)
        if base in ('e', 'eighth', '8', 'quaver'):
            # 8분 쉼표 — 왼쪽 둥근 점 + 오른쪽 위로 휘는 빗금
            r = 0.205 * ls
            c.circle(x - 0.30 * ls, yb + 2.05 * ls, r, stroke=0, fill=1)
            c.setLineWidth(0.26 * mm)
            p = c.beginPath()
            p.moveTo(x - 0.02 * ls, yb + 3.22 * ls)
            p.curveTo(x + 0.12 * ls, yb + 2.72 * ls, x + 0.22 * ls, yb + 2.30 * ls, x + 0.28 * ls, yb + 1.86 * ls)
            c.drawPath(p, stroke=1, fill=0)
        else:
            # 4분 쉼표 — 지그재그 벡터
            c.setLineWidth(0.30 * mm)
            p = c.beginPath()
            p.moveTo(x - 0.34 * ls, yb + 3.42 * ls)
            p.lineTo(x + 0.34 * ls, yb + 2.66 * ls)
            p.lineTo(x - 0.26 * ls, yb + 1.98 * ls)
            p.lineTo(x + 0.40 * ls, yb + 1.02 * ls)
            p.curveTo(x + 0.10 * ls, yb + 1.30 * ls, x - 0.16 * ls, yb + 1.46 * ls, x - 0.30 * ls, yb + 1.86 * ls)
            c.drawPath(p, stroke=1, fill=0)
        if dotted:
            c.circle(x + 0.86 * ls, yb + 2.36 * ls, 0.165 * ls, stroke=0, fill=1)
        c.restoreState()

    def measure_repeat_sign(self, c, cx, yb, bars=1):
        """1마디(%)·2마디(%) 반복 기호."""
        ls = self.ls
        c.saveState()
        c.setStrokeColor(INK)
        c.setFillColor(INK)
        c.setLineCap(0)
        n = 2 if bars == 2 else 1
        for i in range(n):
            off = (i - (n - 1) / 2.0) * 0.62 * ls
            c.setLineWidth(0.36 * mm)
            c.line(cx + off - 0.52 * ls, yb + 1.35 * ls, cx + off + 0.52 * ls, yb + 3.35 * ls)
            for dx in (-0.62, 0.62):
                c.circle(cx + off + dx * ls, yb + 1.85 * ls, 0.17 * ls, stroke=0, fill=1)
                c.circle(cx + off + dx * ls, yb + 2.95 * ls, 0.17 * ls, stroke=0, fill=1)
        c.restoreState()


# --------------------------------------------------------------------------
# 4. 마디 레이아웃
# --------------------------------------------------------------------------
class SystemPlan:
    def __init__(self):
        self.section = None
        self.measures = []
        self.triplet = False
        self.num = 4
        self.den = 4
        self.mps = 4
        self.first_in_score = False
        self.first_in_section = False
        self.show_ts = False
        self.show_clef = True
        self.count_guide = False
        self.x0 = 0.0
        self.x1 = 0.0
        self.meas_x = []
        self.layouts = []
        self.above_from_content_mm = 0.0
        self.below_from_content_mm = 0.0
        self.band = 0.0
        self.below = 0.0
        self.height_mm = 0.0
        self.measure_start_index = 0


def layout_measure(eng, T, beat_ticks, hands, feet, x_left, x_right, pad_l, pad_r, triplets=False):
    """슬롯 x 좌표·빔 그룹·기둥 높이(u 단위) 계산."""
    xl = x_left + pad_l
    xr = x_right - pad_r
    w = xr - xl
    for voice_slots in (hands, feet):
        for s in voice_slots:
            s.x = xl + w * s.tick / T
        prev = None
        for s in voice_slots:
            if prev is not None and (s.tick - prev.tick) <= 6 and any(h.kind == 'ghost' for h in s.heads):
                s.x += 0.12 * eng.ls
            prev = s
        cur = []
        groups = []
        for s in voice_slots:
            if s.levels >= 1:
                if cur and (s.tick // beat_ticks == cur[-1].tick // beat_ticks) and s.tick == cur[-1].tick + cur[-1].dur:
                    cur.append(s)
                else:
                    if cur:
                        groups.append(cur)
                    cur = [s]
            else:
                if cur:
                    groups.append(cur)
                    cur = []
        if cur:
            groups.append(cur)
        for s in voice_slots:
            s.group = None
            s.beamed = False
            s.flags = 0
            s.u_top = 0.0
            s.u_bot = 0.0
        for g in groups:
            if len(g) >= 2:
                if g[0].voice == 'up':
                    u_beam = max(s.u_hi + eng.STEM_LEN for s in g)
                    for s in g:
                        s.u_top = u_beam
                        s.group = g
                        s.beamed = True
                else:
                    u_beam = min(s.u_lo - eng.STEM_LEN for s in g)
                    for s in g:
                        s.u_bot = u_beam
                        s.group = g
                        s.beamed = True
            else:
                s = g[0]
                s.flags = s.levels
        for s in voice_slots:
            if s.group is None:
                if s.voice == 'up':
                    s.u_top = (s.u_hi + eng.STEM_LEN) if s.stem else (s.u_hi + 0.86)
                else:
                    s.u_bot = (s.u_lo - eng.STEM_LEN) if s.stem else (s.u_lo - 1.1)
        for s in voice_slots:
            if s.voice == 'up':
                ext = s.u_top
                if s.stem and any(h.accent for h in s.heads):
                    ext = max(ext, s.u_top + 0.34 + 0.62)
                if s.stem and any(h.stick for h in s.heads):
                    ext = max(ext, s.u_top + (1.92 if any(h.accent for h in s.heads) else 1.62) + 0.72)
                if any(h.fermata for h in s.heads):
                    ext = max(ext, 7.15 if s.value == 'whole' else s.u_top + 0.62 + 1.0)
                ext = max(ext, s.u_hi + (0.72 if any(h.kind == 'x_circle' for h in s.heads) else 0.62))
                s.u_ext = ext
            else:
                bext = s.u_bot
                if s.stem and any(h.accent for h in s.heads):
                    bext = min(bext, s.u_bot - 0.34 - 0.62)
                s.u_bext = bext
    return {'T': T, 'beat_ticks': beat_ticks, 'hands': hands, 'feet': feet, 'pad_l': pad_l, 'pad_r': pad_r,
            'x_left': x_left, 'x_right': x_right}


def draw_measure_voice(c, eng, yb, slots, voice, triplets_marks=None):
    """한 마디·한 성부(손/발)의 음표·기둥·빔·기호를 그린다. 반환: (max_u, min_u)"""
    ls = eng.ls
    ink = INK
    max_u = -99.0
    min_u = 99.0
    eng._yb = yb
    # 1) 덧줄
    for s in slots:
        for h in s.heads:
            if h.step >= 10:
                for st in range(10, h.step + 1, 2):
                    hw = 0.95 if (h.kind == 'x_circle' and st == h.step) else 1.16
                    eng.ledger(c, s.x, st, half_u=hw)
            if h.step <= -2:
                for st in range(-2, h.step - 1, -2):
                    eng.ledger(c, s.x, st, half_u=1.08)
    # 2) 머리 + 기호
    for s in slots:
        for h in s.heads:
            yc = yb + h.step * ls / 2.0
            filled = not (s.open and s.value in ('half', 'whole'))
            eng.head(c, s.x, yc, h.kind, filled=filled)
            if h.sign:
                eng.hh_sign(c, s.x, yc, h.sign)
        if s.dots:
            hi = max(h.step for h in s.heads)
            yy = yb + (hi / 2.0 + (0.5 if hi % 2 == 0 else 0.0)) * ls
            c.saveState()
            c.setFillColor(ink)
            c.circle(s.x + 0.98 * ls, yy, 0.155 * ls, stroke=0, fill=1)
            c.restoreState()
        for h in s.heads:
            if h.flam:
                gx = s.x - 1.34 * ls
                gyc = yb + h.step * ls / 2.0
                eng.head(c, gx, gyc, 'normal' if h.kind != 'x' else 'x', filled=True, scale=0.60)
                if voice == 'up':
                    sx = gx + 0.37 * ls
                    y1, y2 = gyc, gyc + 2.05 * ls
                else:
                    sx = gx - 0.37 * ls
                    y1, y2 = gyc, gyc - 2.05 * ls
                c.saveState(); c.setStrokeColor(ink); c.setLineWidth(eng.LW_STEM); c.line(sx, y1, sx, y2); c.restoreState()
                c.saveState(); c.setStrokeColor(ink); c.setLineWidth(0.19 * mm); c.setLineCap(0)
                ym = (y1 + y2) / 2.0
                c.line(sx - 0.36 * ls, ym - 0.28 * ls, sx + 0.36 * ls, ym + 0.28 * ls)
                c.restoreState()
    # 3) 기둥·꼬리
    for s in slots:
        if not s.stem:
            max_u = max(max_u, s.u_ext)
            continue
        hw = max([eng.head_half_width_u(h.kind) for h in s.heads] + [0.57])
        if voice == 'up':
            sx = s.x + hw * ls
            y_from = yb + s.u_lo * ls
            y_to = yb + s.u_top * ls
        else:
            sx = s.x - hw * ls
            y_from = yb + s.u_hi * ls
            y_to = yb + s.u_bot * ls
        s.stem_x = sx
        c.saveState()
        c.setStrokeColor(ink)
        c.setLineWidth(eng.LW_STEM)
        c.setLineCap(0)
        c.line(sx, y_from, sx, y_to)
        c.restoreState()
        if not s.beamed and s.flags > 0:
            eng.flag(c, sx, y_to, up=(voice == 'up'), levels=s.flags)
        if voice == 'up':
            max_u = max(max_u, s.u_ext)
        else:
            min_u = min(min_u, s.u_bext)
    # 4) 빔 그룹 그리기
    seen = set()
    for s in slots:
        g = s.group
        if g is None or id(g) in seen:
            continue
        seen.add(id(g))
        t_u, g_u = eng.T_BEAM, eng.G_BEAM
        lw = eng.LW_STEM
        max_lev = max(x.levels for x in g)
        if voice == 'up':
            T_u = g[0].u_top
            def band(k, T_u=T_u):
                lo = T_u - t_u if k == 1 else T_u + g_u + (k - 2) * (t_u + g_u)
                return lo, lo + t_u
        else:
            B_u = g[0].u_bot
            def band(k, B_u=B_u):
                hi = B_u + t_u if k == 1 else B_u - g_u - (k - 2) * (t_u + g_u)
                return hi - t_u, hi
        for k in range(1, max_lev + 1):
            i = 0
            n = len(g)
            while i < n:
                if g[i].levels < k:
                    i += 1
                    continue
                j = i
                while j + 1 < n and g[j + 1].levels >= k:
                    j += 1
                lo_u, hi_u = band(k)
                y_lo = yb + lo_u * ls
                y_hi = yb + hi_u * ls
                if j > i:
                    xa = g[i].stem_x - lw * mm / 2
                    xb = g[j].stem_x + lw * mm / 2
                    c.saveState(); c.setFillColor(ink)
                    c.rect(xa, y_lo, xb - xa, y_hi - y_lo, stroke=0, fill=1)
                    c.restoreState()
                else:
                    s0 = g[i]
                    dirs = []
                    if i == 0 and n > 1:
                        dirs = [1]
                    elif i == n - 1 and n > 1:
                        dirs = [-1]
                    elif n > 1:
                        dirs = [1, -1]
                    for d in dirs:
                        nb = (i + 1) if d == 1 else (i - 1)
                        if nb < 0 or nb >= n:
                            continue
                        dist = abs(g[nb].stem_x - s0.stem_x)
                        ln = min(0.92 * ls, dist * 0.55)
                        if d == 1:
                            xa, xb = s0.stem_x - lw * mm / 2, s0.stem_x + ln
                        else:
                            xa, xb = s0.stem_x - ln, s0.stem_x + lw * mm / 2
                        c.saveState(); c.setFillColor(ink)
                        c.rect(xa, y_lo, xb - xa, y_hi - y_lo, stroke=0, fill=1)
                        c.restoreState()
                i = j + 1
    # 5) 악센트 · 스틱 · 페르마타
    for s in slots:
        for h in s.heads:
            if h.accent:
                if voice == 'up':
                    eng.accent(c, s.x, yb + (s.u_top + 0.34) * ls, up=True)
                else:
                    eng.accent(c, s.x, yb + (s.u_bot - 0.34) * ls, up=False)
            if h.stick and voice == 'up':
                base_u = s.u_top + (1.92 if any(hh.accent for hh in s.heads) else 1.62)
                size = 0.90 * ls
                c.saveState()
                c.setFont('MusB', size)
                c.setFillColor(ink)
                wch = pdfmetrics.stringWidth(h.stick, 'MusB', size)
                c.drawString(s.x - wch / 2, yb + base_u * ls, h.stick)
                c.restoreState()
                max_u = max(max_u, base_u + 0.72)
            if h.fermata:
                if s.value == 'whole':
                    eng.fermata(c, s.x, yb + 6.5 * ls)
                    max_u = max(max_u, 7.15)
                else:
                    eng.fermata(c, s.x, yb + (s.u_top + 0.62) * ls)
                    max_u = max(max_u, s.u_top + 0.62 + 1.0)
    return max_u, min_u


def count_guide_labels(num, den):
    """4/4 등: [(beat, '1'), (beat, 'e'), (beat, '&'), (beat, 'a'), ...]
    6/8·12/8(3의 배수): 점4분 박마다 '1 & a 2 & a …' (8분 3연음)."""
    if den == 8 and num % 3 == 0:
        out = []
        for b in range(1, num // 3 + 1):
            out += [(b, str(b)), (b, '&'), (b, 'a')]
        return out
    if den != 4:
        return None
    out = []
    for b in range(1, num + 1):
        out += [(b, str(b)), (b, 'e'), (b, '&'), (b, 'a')]
    return out


# --------------------------------------------------------------------------
# 5. 점수(score) → 시스템 계획
# --------------------------------------------------------------------------
def get_measures_per_system(score, section):
    return int(section.get('measures_per_system', score.get('measures_per_system', 4)))


def build_system_plans(score):
    sections = score.get('sections', [])
    plans = []
    mi = 0
    first_sys = True
    prev_ts = None
    for si, sec in enumerate(sections):
        ms = sec.get('measures', [])
        mps = get_measures_per_system(score, sec)
        ts = sec.get('time_signature', score.get('time_signature', '4/4'))
        num, den = [int(x) for x in str(ts).split('/')]
        triplet = str(sec.get('feel', score.get('feel', 'straight'))).lower() in ('triplet', 'shuffle', 'swing', 'triplet_feel')
        chunks = [ms[i:i + mps] for i in range(0, len(ms), mps)]
        for ci, ch in enumerate(chunks):
            sp = SystemPlan()
            sp.section = sec
            sp.sec_num = si + 1 if sec.get('heading') else None
            sp.measures = ch
            sp.num, sp.den = num, den
            sp.triplet = triplet
            sp.first_in_score = first_sys
            sp.first_in_section = (ci == 0)
            cur_ts = '%d/%d' % (num, den)
            sp.show_ts = (sp.first_in_score or (prev_ts is not None and cur_ts != prev_ts)
                          or bool(sec.get('restate_time_signature', score.get('restate_time_signature', False))))
            sp.measure_start_index = mi
            mi += len(ch)
            sp.count_guide = bool(sec.get('count_guide', score.get('count_guide', False)))
            plans.append(sp)
            first_sys = False
            prev_ts = cur_ts
    return plans


def prepare_systems(eng, score, plans, x_left_mm, x_right_mm):
    """각 시스템의 마디 폭·슬롯 좌표·위/아래 여유 계산."""
    CLEF_W = 8.0 * mm
    TS_W = 6.4 * mm          # 두 자리 박자표(12/8 · 16분의 …)는 8.4 mm
    x_left = x_left_mm * mm
    x_right = x_right_mm * mm
    for sp in plans:
        sec = sp.section
        sp.x0 = x_left
        sp.x1 = x_right
        cur = x_left
        if sp.show_clef:
            sp.clef_cx = cur + 4.0 * mm
            cur += CLEF_W
        else:
            sp.clef_cx = None
        if sp.show_ts:
            ts_w = 8.4 * mm if sp.num >= 10 else TS_W
            sp.ts_cx = cur + ts_w / 2 - 0.4 * mm
            cur += ts_w
        else:
            sp.ts_cx = None
        n = len(sp.measures)
        w_meas = (x_right - cur) / n
        sp.meas_x = [(cur + i * w_meas, cur + (i + 1) * w_meas) for i in range(n)]
        sp.layouts = []
        max_u = 4.0
        min_u = 0.0
        has_dyn = False
        for k, m in enumerate(sp.measures):
            xl, xr = sp.meas_x[k]
            T, beat_ticks, hands, feet = parse_measure(m, sp.num, sp.den, sp.triplet)
            pad_l = 2.75 * mm
            pad_r = 2.55 * mm
            if m.get('repeat_start'):
                pad_l = 4.55 * mm
            lay = layout_measure(eng, T, beat_ticks, hands, feet, xl, xr, pad_l, pad_r, sp.triplet)
            lay['num'] = sp.num
            lay['den'] = sp.den
            lay['measure'] = m
            lay['number'] = sp.measure_start_index + k + 1
            sp.layouts.append(lay)
            for slots in (hands, feet):
                for s in slots:
                    max_u = max(max_u, s.u_ext)
                    min_u = min(min_u, s.u_bext, s.u_lo - 0.45)
            dyn = m.get('dynamic') or (sec.get('dynamic') if (k == 0 and sp.first_in_section) else None)
            if dyn:
                has_dyn = True
            lay['dynamic'] = dyn
        u_to_mm = eng.ls_mm
        sp.above_from_content_mm = max((max_u - 4.0) * u_to_mm + 0.9, 3.2)
        sp.min_u = min_u
        sp.has_dyn = has_dyn
        sp.below_from_content_mm = max(0.0, (0.0 - min_u) * u_to_mm) + 1.4
    return plans


# --------------------------------------------------------------------------
# 6. Book · 미리보기
# --------------------------------------------------------------------------
class Book:
    def __init__(self, footer=None):
        self.footer = footer or 'Standard Drum Notation Template v1.0 · 존스뮤직라이브카페 (리로디세)'
        self.pages = []
        self.title_meta = None

    def add_page(self, fn):
        self.pages.append(fn)

    def render(self, out_path, png_prefix=None, dpi=150):
        register_fonts()
        c = rl_canvas.Canvas(out_path, pagesize=(PAGE_W_MM * mm, PAGE_H_MM * mm))
        c.setTitle(self.title_meta or 'PAS Standard Drum Notation')
        c.setAuthor('존스뮤직라이브카페 (리로디세)')
        c.setSubject('PAS Drumset Notation Standard · Standard Drum Notation Template v1.0')
        c.setCreator('render_drum_pdf.py v1.0')
        total = len(self.pages)
        global CURRENT_PAGE
        for i, fn in enumerate(self.pages):
            CURRENT_PAGE = i + 1
            fn(c, i + 1, total, self.footer)
            c.showPage()
        c.save()
        if png_prefix:
            render_pngs(out_path, png_prefix, dpi)
        return out_path


def render_pngs(pdf_path, prefix, dpi=150):
    """PDF → PNG 미리보기. PyMuPDF 우선(pdftoppm 대체), 없으면 pypdfium2."""
    out = []
    try:
        import pymupdf
        doc = pymupdf.open(pdf_path)
        for i, page in enumerate(doc):
            pix = page.get_pixmap(dpi=dpi)
            path = '%s_p%d.png' % (prefix, i + 1)
            pix.save(path)
            out.append(path)
        return out
    except Exception:
        pass
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(pdf_path)
    for i in range(len(pdf)):
        img = pdf[i].render(scale=dpi / 72.0).to_pil()
        path = '%s_p%d.png' % (prefix, i + 1)
        img.save(path)
        out.append(path)
    return out


# --------------------------------------------------------------------------
# 7. 머리글 · 꼬리글 (공통)
# --------------------------------------------------------------------------
def draw_footer(c, page_no, total, footer_text, y=287.0):
    hline(c, 12.5, 197.5, y - 4.6, RULE, 0.5)
    T(c, 12.5, y, footer_text, 'Sans', 6.6, GREY)
    T(c, 197.5, y, '%d / %d' % (page_no, total), 'MusB', 7.8, INK_SOFT, align='right')
    c.saveState(); c.setFillColor(NAVY); c.circle(9.6 * mm, Y(y - 0.8) + 0.4 * mm, 0.75 * mm, stroke=0, fill=1); c.restoreState()


def draw_tempo_mark(c, x, y, bpm, size_pt=9.0, color=None, align='left', dotted=False):
    """벡터 4분음표 + '= 92' 템포 표기. (x, y) baseline(mm, top-down). 반환: 폭(mm)
    dotted=True → 점4분음표(♩.) — 12/8·6/8 박의 기준 박(BPM) 표기."""
    if color is None:
        color = INK
    em = size_pt * 0.3528                       # mm
    a = 0.31 * em                               # 머리 반폭
    b = 0.215 * em                              # 머리 반높이
    stem_len = 1.52 * em
    s = '= %s' % (bpm,)
    tw_s = tw(s, 'MusB', size_pt)
    note_w = 2 * a + 0.30 * em + (0.50 * em if dotted else 0.0)
    total = note_w + 1.0 + tw_s
    if align == 'center':
        x -= total / 2
    elif align == 'right':
        x -= total
    cx = x + a + 0.10 * em
    cy = y - 0.30 * em - b                      # 머리 중심 (baseline 위)
    c.saveState()
    c.setFillColor(color)
    c.translate(cx * mm, Y(cy))
    c.rotate(-22)
    c.ellipse(-a * mm, -b * mm, a * mm, b * mm, stroke=0, fill=1)
    c.restoreState()
    c.saveState()
    c.setStrokeColor(color)
    c.setLineWidth(0.155 * mm)
    c.setLineCap(0)
    c.line((cx + a * 0.86) * mm, Y(cy), (cx + a * 0.86) * mm, Y(cy - stem_len))
    c.restoreState()
    if dotted:
        c.saveState()
        c.setFillColor(color)
        c.circle((cx + a * 1.55) * mm, Y(cy), 0.16 * em * mm, stroke=0, fill=1)
        c.restoreState()
    T(c, x + note_w + 1.0, y, s, 'MusB', size_pt, color)
    return total


def section_label_box(c, x, y, label, size_pt=7.8, h=4.5):
    """[Intro] 같은 송폼 박스. (x, y) = 박스 왼쪽 위(mm). 반환: 박스 폭(mm)"""
    w = tw(label, 'SansB', size_pt) + 3.4
    rrect(c, x, y, w, h, 1.1, fill=NAVY)
    T(c, x + w / 2, y + h - 1.42, label, 'SansB', size_pt, WHITE, align='center')
    return w


def clamp(v, a, b):
    return max(a, min(b, v))


# --------------------------------------------------------------------------
# 8. 점수(score) 페이지 렌더러
# --------------------------------------------------------------------------
class ScorePages:
    """하나의 score(dict) → Book용 페이지 콜백 목록."""

    def __init__(self, score, footer=None, ls_mm=None):
        self.score = score
        self.ls_mm = float(ls_mm if ls_mm is not None else score.get('staff_space_mm', 1.8))
        self.eng = Engraver(self.ls_mm)
        self.ML = 12.5
        self.MR = 12.5
        self.X0 = self.ML
        self.X1 = PAGE_W_MM - self.MR
        self.HEADER_TOP = 11.2
        self.HEADER_H = 32.2          # 11.2 → 43.4
        self.BOTTOM_LIMIT = 271.0
        self.SYS_GAP = 9.5
        self.MAX_GAP = 22.0
        self.heading_h = 11.2
        self.label_h = 5.5
        self.memo_h = 0.0
        self.memo = score.get('memo')
        self.compare = score.get('compare_table')
        if self.memo:
            self.memo_h = 28.0
        if self.compare:
            self.compare_h = 12.0 + (len(self.compare.get('rows', [])) + 1) * 10.6 + 6
            self.memo_h = self.compare_h
        self.plans = build_system_plans(score)
        prepare_systems(self.eng, score, self.plans, self.X0, self.X1)
        self._finalize_metrics()
        self.pages = self._paginate()

    # ---- 시스템 높이·여백 확정 ----
    def _finalize_metrics(self):
        u_mm = self.ls_mm
        for sp in self.plans:
            sec = sp.section
            sp.heading = sec.get('heading') if sp.first_in_section else None
            sp.heading_caption = sec.get('heading_caption', '')
            sp.heading_desc = sec.get('heading_desc', '')
            sp.show_label = bool(sec.get('label')) and sp.first_in_section
            sp.label_text = sec.get('label')
            # 내용이 아예 없는 마디(반복기호/쉼표) 처리 재확인
            content_top = sp.above_from_content_mm      # 위 선 위쪽으로 필요한 mm
            has_any_ending = any(m.get('ending') for m in sp.measures)
            if sp.count_guide:
                sp.cg_base = content_top + 2.3
                band = sp.cg_base + 1.9
            else:
                sp.cg_base = None
                band = content_top + 1.2
            band = max(band, 3.0)
            sp.ending_y = None
            if has_any_ending:
                sp.ending_y = band + 0.45
                band += 3.75
            sp.band = band
            sp.staff_h = 4 * u_mm
            # 아래 여유
            below = sp.below_from_content_mm
            sp.dyn_base = max(3.0 * u_mm + 3.6, 7.4)
            if sp.has_dyn:
                below = max(below, sp.dyn_base + 1.2)
            sp.has_lyric = any(bool(m.get('lyric')) for m in sp.measures)
            sp.lyric_base = (sp.dyn_base + 4.4) if sp.has_dyn else max(3.0 * u_mm + 4.0, 8.0)
            if sp.has_lyric:
                below = max(below, sp.lyric_base + 2.2)
            sp.below = max(below, 2.6)
            sp.extra_top = (self.heading_h if sp.heading else 0) + (self.label_h if sp.show_label else 0)
            sp.height_mm = sp.extra_top + sp.band + sp.staff_h + sp.below
        self.sys_total = sum(sp.height_mm for sp in self.plans)

    # ---- 페이지 분배 ----
    def _paginate(self):
        first_top = self.HEADER_TOP + self.HEADER_H
        bottom = self.BOTTOM_LIMIT
        pages = []
        cur = []
        y = first_top
        for i, sp in enumerate(self.plans):
            need = sp.height_mm + (self.SYS_GAP if cur else 0)
            if cur and y + need > bottom:
                pages.append(cur)
                cur = []
                y = 16.0
                need = sp.height_mm
            cur.append(sp)
            y += need
        if cur:
            pages.append(cur)
        # 메모/비교표는 마지막 페이지에만
        if self.memo_h and pages:
            last = pages[-1]
            # 마지막 페이지에 여유가 없으면 새 페이지로 —
            # 메모 상자만 덩그러니 남는 쪽을 피하려고, 앞 쪽의 마지막 시스템 2개를 메모와 함께 넘긴다
            yv = self._simulate_y(last, len(pages) == 1)
            if yv + self.memo_h + 4 > 281.0:
                carry = []
                while len(last) > 4 and len(carry) < 2:
                    carry.insert(0, last.pop())
                pages.append(carry)
        return pages

    def _simulate_y(self, sys_list, first_page):
        y = (self.HEADER_TOP + self.HEADER_H) if first_page else 16.0
        for i, sp in enumerate(sys_list):
            y += (self.SYS_GAP if i else 0) + sp.height_mm
        return y

    # ---- 페이지 그리기 ----
    def make_callbacks(self, book=None):
        cbs = []
        n = len(self.pages)
        for pi, page in enumerate(self.pages):
            first = (pi == 0)
            last = (pi == n - 1)
            cbs.append(self._make_page_cb(page, first, last))
        return cbs

    def _make_page_cb(self, sys_list, first, last):
        def cb(c, page_no, total, footer):
            register_fonts()
            eng = self.eng
            y = self.HEADER_TOP
            if first:
                self._draw_header(c)
                y = self.HEADER_TOP + self.HEADER_H
            else:
                self._draw_running_head(c)
                y = 16.0
            # 시스템 세로 배치: 남는 공간을 간격에 분배
            memo_top = None
            if last and self.memo_h:
                memo_top = 281.0 - self.memo_h
                bottom = memo_top - 4.5
            else:
                bottom = self.BOTTOM_LIMIT
            n = len(sys_list)
            if n:
                used = sum(sp.height_mm for sp in sys_list)
                slack = max(0.0, bottom - y - used)
                gap = self.SYS_GAP
                if n > 1:
                    gap = max(4.0, min(self.MAX_GAP, slack / (n - 1)))
                    rest = slack - gap * (n - 1)
                    y += min(6.0, max(0.0, rest) * 0.30)
                y_cur = y
                for i, sp in enumerate(sys_list):
                    self._draw_system(c, sp, y_cur, last_system=(last and i == n - 1))
                    y_cur += sp.height_mm + gap
            if last and self.memo_h and memo_top is not None:
                if self.memo:
                    self._draw_memo(c, memo_top)
                if self.compare:
                    self._draw_compare(c, memo_top)
            draw_footer(c, page_no, total, footer)
        return cb

    # ---- 머리글 ----
    def _draw_header(self, c):
        sc = self.score
        x0, x1 = self.X0, self.X1
        top = self.HEADER_TOP
        kicker = sc.get('kicker', 'PAS STANDARD DRUM NOTATION')
        T(c, x0, top + 2.3, kicker, 'SansB', 6.3, NAVY, cs=1.1)
        # 배지 (오른쪽)
        badges = []
        tempo_dotted = str(sc.get('tempo_unit', '')).strip().lower() in ('dotted_quarter', 'dotted', 'dotted-quarter', 'dottedquarter')
        if sc.get('bpm'):
            badges.append(('tempo', sc['bpm']))
        if sc.get('time_signature'):
            badges.append(('ts', sc['time_signature']))
        if sc.get('badge_bars'):
            badges.append(('text', sc['badge_bars']))
        bx = x1
        for kind, val in reversed(badges):
            if kind == 'tempo':
                w = 27.2 if tempo_dotted else 23.5
            elif kind == 'ts':
                w = 13.0
            else:
                w = tw(str(val), 'SansB', 8.2) + 7.0
            bx -= w
            rrect(c, bx, top + 3.2, w, 8.6, 1.6, fill=NAVY_TINT2, stroke=RULE, lw=0.5)
            if kind == 'tempo':
                draw_tempo_mark(c, bx + w / 2, top + 9.3, val, size_pt=8.6, color=NAVY, align='center', dotted=tempo_dotted)
            elif kind == 'ts':
                T(c, bx + w / 2, top + 9.5, str(val), 'MusB', 10.5, NAVY, align='center')
            else:
                T(c, bx + w / 2, top + 9.45, str(val), 'SansB', 8.2, NAVY, align='center')
            bx -= 2.4
        # 제목
        title = sc.get('title', '제목 없음')
        size = 21.5
        max_w = x1 - x0 - (x1 - bx) - 2
        while tw(title, 'SerifSB', size) > max_w and size > 13:
            size -= 0.5
        T(c, x0, top + 14.9, title, 'SerifSB', size, INK)
        if sc.get('subtitle'):
            T(c, x0, top + 20.9, sc['subtitle'], 'Sans', 8.9, GREY)
        # 메타 줄
        parts = []
        if sc.get('composer'):
            parts.append(('작곡  ', sc['composer']))
        if sc.get('arranger'):
            parts.append(('편곡·조판  ', sc['arranger']))
        mx = x0
        for lab, val in parts:
            w1 = T(c, mx, top + 26.9, lab, 'SansB', 6.9, NAVY)
            w2 = T(c, mx + w1, top + 26.9, val, 'Sans', 7.9, INK_SOFT)
            mx += w1 + w2 + 5.0
        if sc.get('key_note'):
            T(c, x1, top + 26.9, sc['key_note'], 'Sans', 6.8, GREY, align='right')
        # 구분선
        hline(c, x0, x1, top + 29.9, RULE, 0.6)
        c.saveState(); c.setFillColor(NAVY); c.rect(x0 * mm, Y(top + 30.25), 16 * mm, 0.7 * mm, stroke=0, fill=1); c.restoreState()

    def _draw_running_head(self, c):
        sc = self.score
        T(c, self.X0, 11.2, sc.get('title', ''), 'SerifSB', 9.5, INK_SOFT)
        T(c, self.X1, 11.2, sc.get('kicker', ''), 'SansB', 5.8, GREY, align='right', cs=0.8)
        hline(c, self.X0, self.X1, 13.4, RULE, 0.5)

    # ---- 시스템 하나 ----
    def _draw_system(self, c, sp, sys_top, last_system=False):
        eng = self.eng
        ls = eng.ls
        u_mm = self.ls_mm
        x0, x1 = self.X0, self.X1
        yc = sys_top
        # --- 섹션 헤딩(스타일 페이지) ---
        if sp.heading:
            self._draw_heading(c, sp, yc, getattr(sp, 'sec_num', None))
            yc += self.heading_h
        # --- 송폼 박스 라벨 ---
        if sp.show_label:
            self._draw_section_label(c, sp.label_text, x0, yc + 0.5)
            yc += self.label_h
        top_line = yc + sp.band
        bottom_line = top_line + sp.staff_h
        yb = Y(bottom_line)
        eng._yb = yb
        # 5선지
        eng.staff(c, x0 * mm, x1 * mm, yb)
        # 시작 마디선
        eng.barline(c, x0 * mm, yb, lw=eng.LW_BAR)
        # 클레프·박자표
        if sp.clef_cx is not None:
            eng.clef_neutral(c, sp.clef_cx, yb)
        if sp.ts_cx is not None:
            eng.timesig(c, sp.ts_cx, yb, sp.num, sp.den)
        # 마디 번호(시스템 첫 마디 왼쪽 위 = 클레프 위)
        if self.score.get('show_bar_numbers', True) and sp.layouts:
            n = sp.layouts[0]['number']
            T(c, x0 + 0.35, top_line - 1.15, str(n), 'SansB', 6.1, NAVY_SOFT)
        # 엔딩 브래킷
        self._draw_endings(c, sp, top_line)
        # 마디별 내용
        max_top_u = 4.0
        min_u = 0.0
        for k, lay in enumerate(sp.layouts):
            xl, xr = sp.meas_x[k]
            m = lay['measure']
            slots_h, slots_f = lay['hands'], lay['feet']
            # 내용
            if m.get('measure_repeat'):
                eng.measure_repeat_sign(c, (xl + xr) / 2, yb, bars=2 if m.get('measure_repeat') == 2 else 1)
            elif not slots_h and not slots_f and not m.get('rests'):
                eng.rest_whole(c, (xl + xr) / 2, yb)
            else:
                mt1, mn1 = draw_measure_voice(c, eng, yb, slots_h, 'up', None)
                mt2, mn2 = draw_measure_voice(c, eng, yb, slots_f, 'down', None)
                max_top_u = max(max_top_u, mt1, mt2)
                min_u = min(min_u, mn1, mn2)
            # 중간 쉼표(선택) — measure.rests: [{"tick": 0, "dur": "dotted_quarter"}, …]
            for rs in (m.get('rests') or []):
                rt = float(rs.get('tick', 0))
                kind = rs.get('dur') or rs.get('kind') or 'quarter'
                xl0 = xl + lay['pad_l']
                xr0 = xr - lay['pad_r']
                rx = xl0 + (xr0 - xl0) * rt / lay['T']
                if rt <= 0:
                    rx += 0.55 * eng.ls          # 마디 첫 쉼표가 박자표·클레프에 붙지 않게
                eng.rest(c, rx, yb, kind)
                if rs.get('fermata'):
                    # 쉼표 페르마타(끝마디 온쉼표 등) — 보표 위 아치
                    eng.fermata(c, rx + 0.40 * eng.ls, yb + 6.5 * eng.ls)
                    max_top_u = max(max_top_u, 7.2)
            # 트리플렛 "3"
            if sp.triplet:
                self._draw_triplet_marks(c, sp, lay, yb)
            # 카운트 가이드
            if sp.count_guide and sp.cg_base is not None:
                self._draw_count_guide(c, lay, top_line - sp.cg_base)
            # 다이나믹
            if lay.get('dynamic'):
                dx = xl / mm + lay['pad_l'] / mm - 1.0
                T(c, dx, bottom_line + sp.dyn_base, str(lay['dynamic']), 'MusI', 9.4, INK)
            # 가사 큐 (마디 아래)
            if m.get('lyric'):
                lx = xl / mm + max(lay['pad_l'] / mm - 0.5, 1.5)
                T(c, lx, bottom_line + sp.lyric_base, str(m['lyric'])[:42], 'Sans', 7.2, NAVY)
            # 마디 오른쪽 마디선
            is_last_bar_of_score = (k == len(sp.layouts) - 1) and last_system
            if is_last_bar_of_score:
                eng.final_barline(c, xr, yb)
            elif m.get('repeat_end'):
                eng.repeat_end(c, xr, yb)
            else:
                eng.barline(c, xr, yb, lw=eng.LW_BAR)
            # 마디 왼쪽 도돌이표
            if m.get('repeat_start'):
                eng.repeat_start(c, xl, yb)

    def _draw_heading(self, c, sp, y, sec_num=None):
        sec = sp.section
        x0, x1 = self.X0, self.X1
        # 번호 배지
        if sec_num is not None:
            c.saveState(); c.setFillColor(NAVY)
            c.circle((x0 + 2.2) * mm, Y(y + 2.4), 2.2 * mm, stroke=0, fill=1)
            c.restoreState()
            T(c, x0 + 2.2, y + 3.35, str(sec_num), 'MusB', 9.2, WHITE, align='center')
        tx = x0 + (6.0 if sec_num is not None else 0.0)
        w = T(c, tx, y + 3.4, sp.heading, 'SansB', 11.3, INK)
        if sp.heading_caption:
            T(c, x1, y + 3.4, sp.heading_caption, 'Sans', 7.6, GREY, align='right')
        if sp.heading_desc:
            T(c, tx, y + 7.9, sp.heading_desc, 'Sans', 7.0, GREY)
        hline(c, x0, x1, y + 9.9, RULE, 0.5)

    def _draw_section_label(self, c, label, x, y):
        section_label_box(c, x, y, label, size_pt=7.7, h=4.4)

    def _draw_endings(self, c, sp, top_line):
        k = 0
        n = len(sp.layouts)
        while k < n:
            m = sp.layouts[k]['measure']
            e = m.get('ending')
            if not e:
                k += 1
                continue
            j = k
            while j + 1 < n and sp.layouts[j + 1]['measure'].get('ending') == e:
                j += 1
            x0 = sp.meas_x[k][0]
            x1 = sp.meas_x[j][1]
            ey = sp.ending_y if sp.ending_y is not None else (sp.band - 3.0)
            y_top = Y(top_line - ey)
            c.saveState()
            c.setStrokeColor(INK); c.setLineWidth(0.17 * mm); c.setLineCap(0)
            c.line(x0, y_top, x1, y_top)
            c.line(x0, y_top, x0, y_top - 0.85 * self.eng.ls)
            c.line(x1, y_top, x1, y_top - 0.85 * self.eng.ls)
            c.setFont('MusB', 1.65 * self.eng.ls); c.setFillColor(INK)
            c.drawString(x0 + 0.5 * mm, y_top + 0.32 * self.eng.ls, str(e) + '.')
            c.restoreState()
            k = j + 1

    def _draw_triplet_marks(self, c, sp, lay, yb):
        """트리플렛(셔플) '3' 표시 — 트리플렛 박마다."""
        eng = self.eng
        ls = eng.ls
        T_ = lay['T']
        num = lay['num']
        beat = 24
        for b in range(num):
            lo, hi = b * beat, (b + 1) * beat
            has_trip = any((lo <= s.tick < hi) and s.triplet for s in lay['hands'] + lay['feet'])
            if not has_trip:
                continue
            tops = []
            for s in lay['hands'] + lay['feet']:
                if lo <= s.tick < hi:
                    if s.voice == 'up':
                        tops.append(s.u_top)
            u = max(tops) if tops else 4.5
            u3 = u + 0.52
            xl, xr = lay['x_left'], lay['x_right']
            xc = xl + (xr - xl) * (lo + beat * 0.40) / T_
            c.saveState()
            c.setFont('MusIt', 1.45 * ls)
            c.setFillColor(INK_SOFT)
            wch = pdfmetrics.stringWidth('3', 'MusIt', 1.45 * ls)
            c.drawString(xc - wch / 2, yb + u3 * ls, '3')
            c.restoreState()

    def _draw_count_guide(self, c, lay, y_base_mm):
        num, den = lay['num'], lay['den']
        labels = count_guide_labels(num, den)
        if not labels:
            return
        xl = lay['x_left'] / mm + lay['pad_l'] / mm
        xr = lay['x_right'] / mm - lay['pad_r'] / mm
        T_ = lay['T']
        for i, (b, ch) in enumerate(labels):
            tick = i * (T_ / len(labels))
            x = xl + (xr - xl) * tick / T_
            if ch == str(b):
                T(c, x, y_base_mm, ch, 'SansB', 6.0, GREY, align='center')
            else:
                T(c, x, y_base_mm, ch, 'Sans', 6.0, GREY_L, align='center')

    # ---- 하단 메모 박스 ----
    def _draw_memo(self, c, top):
        memo = self.memo
        x0, x1 = self.X0, self.X1
        h = self.memo_h
        rrect(c, x0, top, x1 - x0, h, 1.8, fill=NAVY_TINT2, stroke=RULE, lw=0.5)
        c.saveState(); c.setFillColor(NAVY); c.rect(x0 * mm, Y(top + h), 1.3 * mm, h * mm, stroke=0, fill=1); c.restoreState()
        T(c, x0 + 4.6, top + 5.6, memo.get('title', '읽는 법'), 'SansB', 8.2, NAVY)
        sub_txt = memo.get('subtitle') or memo.get('right')
        if sub_txt:
            T(c, x1 - 4.0, top + 5.6, sub_txt, 'Sans', 6.4, GREY, align='right')
        items = memo.get('items', [])
        cols = memo.get('cols', 3)
        cx0 = x0 + 4.6
        cw = (x1 - x0 - 9.0) / cols
        for i, it in enumerate(items):
            col = i % cols
            row = i // cols
            x = cx0 + col * cw
            y = top + 12.2 + row * 7.6
            if isinstance(it, dict):
                key = it.get('key') or it.get('head') or ''
                val = it.get('text') or it.get('body') or ''
            else:
                key, val = '', str(it)
            w1 = T(c, x, y, key, 'SansB', 6.8, INK)
            if key and val:
                T(c, x + w1 + 1.2, y, val, 'Sans', 6.8, INK_SOFT)
            elif val:
                T(c, x, y, val, 'Sans', 6.8, INK_SOFT)

    def _draw_compare(self, c, top):
        cmp = self.compare
        x0, x1 = self.X0, self.X1
        headers = cmp['headers']
        rows = cmp['rows']
        h = self.memo_h
        T(c, x0, top + 4.4, cmp.get('title', '비교 요약'), 'SansB', 9.0, NAVY)
        c.saveState(); c.setFillColor(GOLD); c.rect((x0 + tw(cmp.get('title', '비교 요약'), 'SansB', 9.0) + 2.2) * mm, Y(top + 5.0), 12 * mm, 0.8 * mm, stroke=0, fill=1); c.restoreState()
        if cmp.get('subtitle'):
            T(c, x1, top + 4.4, cmp['subtitle'], 'Sans', 6.4, GREY, align='right')
        ty = top + 8.0
        colw = cmp.get('col_widths')
        total = x1 - x0
        if not colw:
            colw = [0.135 * total] + [0.865 * total / (len(headers) - 1)] * (len(headers) - 1)
        else:
            s_ = sum(colw)
            colw = [w / s_ * total for w in colw]
        row_h = 10.6
        nrow = len(rows) + 1
        # 헤더
        xx = x0
        for j, hd in enumerate(headers):
            rrect(c, xx, ty, colw[j], row_h, 0.0, fill=NAVY if j > 0 else NAVY_SOFT)
            T(c, xx + (3.2 if j == 0 else colw[j] / 2), ty + row_h / 2 + 1.25, hd,
              'SansB' if j > 0 else 'SansB', 7.4, WHITE, align='left' if j == 0 else 'center')
            xx += colw[j]
        for i, row in enumerate(rows):
            yy = ty + row_h * (i + 1)
            xx = x0
            for j, cell in enumerate(row):
                fill = NAVY_TINT2 if i % 2 == 0 else WHITE
                if j == 0:
                    fill = NAVY_TINT
                box(c, xx, yy, colw[j], row_h, fill=fill, stroke=RULE, lw=0.45)
                if j == 0:
                    T(c, xx + 3.2, yy + row_h / 2 + 1.15, cell, 'SansB', 7.1, NAVY)
                else:
                    # 긴 글은 두 줄
                    lines = wrap_lines(cell, 'Sans', 7.0, colw[j] - 4.0)
                    if len(lines) == 1:
                        T(c, xx + colw[j] / 2, yy + row_h / 2 + 1.2, lines[0], 'Sans', 7.0, INK_SOFT, align='center')
                    else:
                        yy0 = yy + row_h / 2 - 1.3
                        for ln in lines[:2]:
                            T(c, xx + colw[j] / 2, yy0, ln, 'Sans', 6.6, INK_SOFT, align='center')
                            yy0 += 3.5
                xx += colw[j]


# --------------------------------------------------------------------------
# 9. 1쪽 — PAS 국제 표준 드럼 5선지 기준표 (Legend)
# --------------------------------------------------------------------------
LEGEND_ROWS_A = ['crash1', 'crash2', 'ride', 'ride_bell', 'hh_closed', 'hh_half', 'hh_open']
LEGEND_ROWS_B = ['high_tom', 'mid_tom', 'snare', 'cross_stick', 'ghost', 'floor_tom', 'kick', 'hh_pedal']


def num_badge(c, x, y, num, d=6.0, fill=None, color=WHITE, size=8.4):
    """번호 배지(원형). (x, y) = 중심(mm)."""
    c.saveState(); c.setFillColor(fill if fill is not None else NAVY)
    c.circle(x * mm, Y(y), d / 2 * mm, stroke=0, fill=1)
    c.restoreState()
    T(c, x, y + size * 0.3528 * 0.34, str(num), 'MusB', size, color, align='center')


def sec_heading(c, x, y, num, title, sub=None, right=None, x1=None):
    """기준표 섹션 머리: 번호 배지 + 제목 + (선택) 설명·오른쪽 캡션. 반환: 제목 끝 x(mm)."""
    num_badge(c, x + 3.0, y - 1.05, num, d=6.0, size=8.2)
    tx = x + 8.0
    w = T(c, tx, y, title, 'SansB', 10.6, INK)
    if sub:
        T(c, tx + w + 3.0, y, sub, 'Sans', 7.2, GREY)
    if right and x1 is not None:
        T(c, x1, y, right, 'Sans', 6.8, GREY, align='right')


def mini_staff(c, xl, xr, top_line_mm, ls_mm):
    """top-down mm 기준 5선지. 반환: (yb_pt, bottom_line_mm)."""
    c.saveState()
    c.setStrokeColor(INK); c.setLineWidth(0.125 * mm); c.setLineCap(0)
    for i in range(5):
        y = top_line_mm + i * ls_mm
        c.line(xl * mm, Y(y), xr * mm, Y(y))
    c.restoreState()
    bottom = top_line_mm + 4 * ls_mm
    return Y(bottom), bottom


def legend_staff(c, eng, x0, x1, top_line_mm, items, label_top_mm, mouse_dx=0.0):
    """범례용 5선지 한 줄 + 악기별 단일 음표 + 3줄 라벨."""
    ls = eng.ls
    ls_mm = eng.ls_mm
    yb, bottom = mini_staff(c, x0, x1, top_line_mm, ls_mm)
    eng._yb = yb
    eng.clef_neutral(c, (x0 + 4.3) * mm, yb)
    x_items0 = x0 + 8.8
    cw = (x1 - x_items0) / len(items)
    for i, it in enumerate(items):
        cx = (x_items0 + (i + 0.5) * cw) * mm
        info = INSTRUMENTS[it]
        up = info['voice'] == 'up'
        eng.simple_note(c, cx, yb, info['step'], kind=info['kind'], dur='quarter', up=up, sign=info.get('sign'))
        # 라벨
        cxm = cx / mm
        T(c, cxm, label_top_mm, info['kr'], 'SansB', 7.4, INK, align='center')
        T(c, cxm, label_top_mm + 3.05, info['en'], 'Sans', 6.1, GREY, align='center')
        T(c, cxm, label_top_mm + 6.05, info['pos'], 'Sans', 5.65, NAVY_SOFT, align='center')
    return bottom


def draw_mini_pair(c, eng, yb, x_mm, specs1, specs2, up=True, dx_mm=3.3):
    """2개의 8분음표를 빔으로 이은 미니 예시. specs = [(step, kind, sign), ...]"""
    ls = eng.ls
    xs = [x_mm * mm, (x_mm + dx_mm) * mm]
    heads_all = []
    stems = []
    for x, specs in zip(xs, (specs1, specs2)):
        u_hi = max(sp[0] for sp in specs) / 2.0
        u_lo = min(sp[0] for sp in specs) / 2.0
        hw = max([eng.head_half_width_u(sp[1]) for sp in specs] + [0.57])
        for step, kind, sign in specs:
            eng.ledger(c, x, step) if step >= 10 else None
            for st in range(10, step + 1, 2):
                if step >= 10:
                    eng.ledger(c, x, st, half_u=(0.95 if kind == 'x_circle' else 1.16))
            yc = yb + step * ls / 2.0
            eng.head(c, x, yc, kind, filled=True)
            if sign:
                eng.hh_sign(c, x, yc, sign)
        sx = x + hw * ls if up else x - hw * ls
        stems.append(sx)
        heads_all.append((u_hi, u_lo))
    if up:
        u_b = max(h[0] + 2.8 for h in heads_all)
        y_lo, y_hi = yb + (u_b - eng.T_BEAM) * ls, yb + u_b * ls
        for (u_hi, u_lo), sx in zip(heads_all, stems):
            c.saveState(); c.setStrokeColor(INK); c.setLineWidth(eng.LW_STEM); c.setLineCap(0)
            c.line(sx, yb + u_lo * ls, sx, yb + u_b * ls); c.restoreState()
    else:
        u_b = min(h[1] - 2.8 for h in heads_all)
        y_lo, y_hi = yb + u_b * ls, yb + (u_b + eng.T_BEAM) * ls
        for (u_hi, u_lo), sx in zip(heads_all, stems):
            c.saveState(); c.setStrokeColor(INK); c.setLineWidth(eng.LW_STEM); c.setLineCap(0)
            c.line(sx, yb + u_hi * ls, sx, yb + u_b * ls); c.restoreState()
    lw = eng.LW_STEM * mm
    c.saveState(); c.setFillColor(INK)
    c.rect(stems[0] - lw / 2, y_lo, stems[1] - stems[0] + lw, y_hi - y_lo, stroke=0, fill=1)
    c.restoreState()


class LegendPage:
    """1쪽 기준표 페이지 콜백 생성."""

    def __init__(self, spec=None):
        self.spec = spec or {}

    def make_callback(self):
        spec = self.spec

        def cb(c, page_no, total, footer):
            register_fonts()
            x0, x1 = 12.5, 197.5
            top = 11.2
            # ---------- 머리글 ----------
            T(c, x0, top + 2.4, spec.get('kicker', 'PAS DRUMSET NOTATION STANDARD  ·  LEGEND & READING GUIDE'),
              'SansB', 6.3, NAVY, cs=1.1)
            T(c, x1, top + 2.4, '존스뮤직라이브카페 (리로디세)', 'SansB', 6.6, GREY, align='right')
            title = spec.get('title', 'PAS 국제 표준 드럼 5선지 기준표')
            T(c, x0, top + 14.6, title, 'SerifSB', 22.8, INK)
            T(c, x0, top + 20.8, spec.get('subtitle',
              'PAS Drumset Notation Standard (Norman Weinberg) — 연습실 벽에 붙여 두는 드럼 5선지 한 장 기준표'),
              'Sans', 8.5, GREY)
            # 원칙 칩 3개
            chips = spec.get('chips', ['중립 퍼커션 클레프 (두 세로 막대)', '손 파트 = 기둥 위 (↑)', '발 파트 = 기둥 아래 (↓)'])
            cxr = x1
            for ch in reversed(chips):
                w = tw(ch, 'SansB', 6.9) + 5.2
                cxr -= w
                rrect(c, cxr, top + 22.8, w, 5.4, 1.3, fill=NAVY_TINT2, stroke=RULE, lw=0.45)
                T(c, cxr + w / 2, top + 26.6, ch, 'SansB', 6.8, NAVY, align='center')
                cxr -= 2.0
            hline(c, x0, x1, top + 30.9, RULE, 0.6)
            c.saveState(); c.setFillColor(NAVY); c.rect(x0 * mm, Y(top + 31.25), 16 * mm, 0.7 * mm, stroke=0, fill=1); c.restoreState()

            # ---------- 01 Cymbals ----------
            y = 49.6
            sec_heading(c, x0, y, 1, '심벌 파트 · CYMBALS',
                        '손 파트 — 기둥 위(↑) · x 머리 = 심벌', 'A5 · G5 · F5 · C6', x1)
            engA = Engraver(2.2)
            topA = y + 15.2
            labA = topA + 4 * 2.2 + 4.4
            bottomA = legend_staff(c, engA, x0, x1, topA, LEGEND_ROWS_A, labA)
            yA_end = labA + 6.1 + 1.8

            # ---------- 02 Drums & Feet ----------
            y = yA_end + 7.6
            sec_heading(c, x0, y, 2, '드럼 & 발 파트 · DRUMS & FEET',
                        '드럼 = 손(기둥 ↑) · 킥·하이햇 페달 = 발(기둥 ↓)', None, x1)
            engB = Engraver(2.2)
            lsb = 2.2
            topB = y + 17.0
            ybB, bottomB = mini_staff(c, x0, x1, topB, lsb)
            engB._yb = ybB
            engB.clef_neutral(c, (x0 + 4.3) * mm, ybB)
            xi0 = x0 + 8.8
            itemsB = LEGEND_ROWS_B
            cwB = (x1 - xi0) / len(itemsB)
            # 소제목 캡션 (악기 기둥 위로 안 겹치게 위쪽에)
            T(c, xi0 + cwB * 3.0, topB - 11.2, '드럼 · 손 파트 (Hands — 기둥 ↑)', 'SansB', 6.6, NAVY_SOFT, align='center')
            T(c, xi0 + cwB * 7.0, topB - 11.2, '발 파트 (Feet — 기둥 ↓)', 'SansB', 6.6, GOLD, align='center')
            divx = xi0 + cwB * 6.0
            labB = bottomB + 11.0
            vline(c, divx, topB - 5.4, labB + 7.6, RULE, 0.5, dash=(1.6, 2.0))
            for i, it in enumerate(itemsB):
                cx = (xi0 + (i + 0.5) * cwB) * mm
                info = INSTRUMENTS[it]
                up = info['voice'] == 'up'
                engB.simple_note(c, cx, ybB, info['step'], kind=info['kind'], dur='quarter', up=up, sign=info.get('sign'))
                cxm = cx / mm
                T(c, cxm, labB, info['kr'], 'SansB', 7.3, INK, align='center')
                T(c, cxm, labB + 3.2, info['en'], 'Sans', 5.95, GREY, align='center')
                T(c, cxm, labB + 6.2, info['pos'].replace(' · 기둥 아래', ''), 'Sans', 5.5, NAVY_SOFT, align='center')
            yB_end = labB + 6.2 + 1.8

            # ---------- 03 Stem rules + articulations ----------
            y = yB_end + 7.4
            sec_heading(c, x0, y, 3, '기둥(STEM) 원칙 · 아티큘레이션', '손 = 위(↑) / 발 = 아래(↓) — 한눈에 보는 표기 카드', None, x1)
            py = y + 4.4
            ph = 23.0
            pw = (x1 - x0 - 3.2) / 2
            self._stem_panel(c, x0, py, pw, ph, up=True,
                             title='손 파트 = 기둥 위 (↑)',
                             sub='심벌 · 하이햇 · 스네어 · 탐 (Hands)',
                             specs1=[(9, 'x', '+'), (5, 'normal', None)], specs2=[(5, 'normal', None)])
            self._stem_panel(c, x0 + pw + 3.2, py, pw, ph, up=False,
                             title='발 파트 = 기둥 아래 (↓)',
                             sub='베이스 드럼(킥) · 하이햇 페달 (Feet)',
                             specs1=[(1, 'normal', None), (-1, 'x', None)], specs2=[(1, 'normal', None)])
            cy = py + ph + 2.8
            ch_ = 24.3
            n = 7
            gap = 2.0
            cw = (x1 - x0 - gap * (n - 1)) / n
            cards = [
                dict(step=5, kind='normal', kw=dict(accent=True), kr='악센트', sym='>', sub='강하게'),
                dict(step=5, kind='ghost', kw=dict(), kr='고스트', sym='(●)', sub='약하게'),
                dict(step=5, kind='normal', kw=dict(flam=True), kr='플램', sym='flam', sub='앞꾸밈음'),
                dict(step=9, kind='x', kw=dict(sign='o'), kr='오픈 하이햇', sym='o', sub='열림'),
                dict(step=9, kind='x', kw=dict(sign='+'), kr='클로즈드', sym='+', sub='닫힘'),
                dict(step=9, kind='x', kw=dict(sign='ø'), kr='하프 오픈', sym='ø', sub='반열림'),
                dict(step=5, kind='normal', kw=dict(fermata=True), kr='페르마타', sym='', sub='길게'),
            ]
            engC = Engraver(1.72)
            for i, cd in enumerate(cards):
                cx = x0 + i * (cw + gap)
                rrect(c, cx, cy, cw, ch_, 1.6, fill=WHITE, stroke=RULE, lw=0.5)
                st_l = cx + 2.4
                st_r = cx + cw - 2.4
                top_line = cy + 8.0
                ybm, bm = mini_staff(c, st_l, st_r, top_line, 1.72)
                engC._yb = ybm
                engC.simple_note(c, (cx + cw / 2) * mm, ybm, cd['step'], kind=cd['kind'], dur='quarter',
                                 up=True, **cd['kw'])
                T(c, cx + cw / 2, cy + 19.4, cd['kr'], 'SansB', 6.9, INK, align='center')
                T(c, cx + cw / 2, cy + 22.9, cd['sub'], 'Sans', 6.0, GREY, align='center')
                sym = cd['sym']
                if sym and sym != 'flam':
                    T(c, cx + cw - 1.9, cy + 3.5, sym, 'MusB', 7.2, GOLD, align='right')
                elif sym:
                    T(c, cx + cw - 1.9, cy + 3.5, 'flam', 'MusIt', 6.6, GOLD, align='right')
            yC_end = cy + ch_

            # ---------- 04 송폼 · 반복 · 표기 기호 ----------
            y = yC_end + 6.4
            sec_heading(c, x0, y, 4, '송폼 · 반복 · 표기 기호', 'SYMBOLS & STRUCTURE', None, x1)
            ty = y + 3.8
            row_h = 13.7
            colw = (x1 - x0 - 3.0) / 2
            engS = Engraver(1.55)
            entries = self._symbol_entries()
            for i, en in enumerate(entries):
                col = i % 2
                row = i // 2
                ex = x0 + col * (colw + 3.0)
                ey = ty + row * row_h
                rrect(c, ex, ey, colw, row_h - 1.4, 1.4, fill=WHITE, stroke=RULE, lw=0.45)
                sx = ex + 1.6
                sy = ey + 0.9
                sw = 31.0
                sh = row_h - 1.4 - 1.8
                rrect(c, sx, sy, sw, sh, 1.0, fill=NAVY_TINT2)
                en['draw'](c, engS, sx, sy, sw, sh)
                tx = sx + sw + 3.0
                T(c, tx, ey + 5.3, en['name'], 'SansB', 7.4, INK)
                T_wrap(c, tx, ey + 8.6, en['desc'], colw - sw - 7.0, 'Sans', 6.2, GREY, leading=1.32)
            yD_end = ty + 5 * row_h
            draw_footer(c, page_no, total, footer)
        return cb

    # ---- 기둥 원칙 패널 ----
    def _stem_panel(self, c, x, y, w, h, up, title, sub, specs1, specs2):
        rrect(c, x, y, w, h, 1.6, fill=WHITE, stroke=RULE, lw=0.5)
        eng = Engraver(1.9)
        st_l = x + 4.0
        st_r = x + 36.0
        top_line = y + 9.2
        yb, bm = mini_staff(c, st_l, st_r, top_line, 1.9)
        eng._yb = yb
        draw_mini_pair(c, eng, yb, (x + 12.0), specs1, specs2, up=up, dx_mm=4.6)
        tx = x + 42.0
        col = NAVY if up else GOLD
        T(c, tx, y + 8.0, title, 'SansB', 9.4, col)
        T(c, tx, y + 12.0, sub, 'Sans', 6.7, GREY)
        rule_txt = ('손으로 치는 모든 악기(심벌·하이햇·스네어·탐)는 모두 기둥이 위로 향한다.'
                    if up else '발로 치는 킥과 하이햇 페달은 기둥이 아래로 향한다.')
        T_wrap(c, tx, y + 15.2, rule_txt, w - 45.0, 'Sans', 5.9, INK_SOFT, leading=1.35)

    # ---- 기호 표 항목 ----
    def _symbol_entries(self):
        ent = []

        def e_repeat(c, eng, x, y, w, h):
            ls = 1.55
            top = y + 2.1
            yb, bm = mini_staff(c, x + 2.2, x + w - 2.2, top, ls)
            eng.ls = ls * mm; eng.ls_mm = ls; eng._yb = yb
            eng.repeat_start(c, (x + 5.2) * mm, yb)
            eng.repeat_end(c, (x + w - 5.2) * mm, yb)
            # 사이에 음표 두 개
            eng.simple_note(c, (x + 11.6) * mm, yb, 5, 'normal', 'quarter', up=True)
            eng.simple_note(c, (x + 17.6) * mm, yb, 5, 'normal', 'quarter', up=True)
        ent.append(dict(name='도돌이표 (Repeat)', desc="||: 와 :|| 사이를 반복 — 줄이 바뀌어도 계속", draw=e_repeat))

        def e_ending(c, eng, x, y, w, h):
            ls = 1.4
            top = y + 3.3
            yb, bm = mini_staff(c, x + 2.2, x + w - 2.2, top, ls)
            eng.ls = ls * mm; eng.ls_mm = ls; eng._yb = yb
            midx = (x + w / 2) * mm
            eng.barline(c, midx, yb)
            eng.barline(c, (x + w - 2.2) * mm, yb)
            y_top = yb + 4 * eng.ls + 0.72 * eng.ls
            for (xa, xb, lab) in ((x + 2.2, x + w / 2, '1.'), (x + w / 2, x + w - 2.2, '2.')):
                c.saveState(); c.setStrokeColor(INK); c.setLineWidth(0.16 * mm)
                c.line(xa * mm, y_top, xb * mm, y_top)
                c.line(xa * mm, y_top, xa * mm, y_top - 0.7 * eng.ls)
                c.line(xb * mm, y_top, xb * mm, y_top - 0.7 * eng.ls)
                c.setFont('MusB', 1.5 * eng.ls); c.setFillColor(INK)
                c.drawString(xa * mm + 0.5 * mm, y_top + 0.2 * eng.ls, lab)
                c.restoreState()
            eng.simple_note(c, (x + 8.4) * mm, yb, 5, 'normal', 'quarter', up=True)
            eng.simple_note(c, (x + w / 2 + 6.4) * mm, yb, 5, 'normal', 'quarter', up=True)
        ent.append(dict(name='1·2번 엔딩 (Endings)', desc='1회차는 1번, 반복 2회차는 2번 엔딩으로', draw=e_ending))

        def e_mrep(c, eng, x, y, w, h):
            ls = 1.55
            top = y + 2.1
            yb, bm = mini_staff(c, x + 2.2, x + w - 2.2, top, ls)
            eng.ls = ls * mm; eng.ls_mm = ls; eng._yb = yb
            eng.measure_repeat_sign(c, (x + w / 2) * mm, yb, bars=1)
        ent.append(dict(name='1마디 반복 (%)', desc='앞 마디를 그대로 한 번 더 — 2마디는 % 두 개', draw=e_mrep))

        def e_section(c, eng, x, y, w, h):
            labs = ['[Intro]', '[Verse]', '[Chorus]', '[Fill]', '[Outro]']
            rows = [labs[:3], labs[3:]]
            for ri, rr in enumerate(rows):
                tot = sum(tw(s, 'SansB', 5.0) + 2.4 for s in rr) + 1.2 * (len(rr) - 1)
                cx = x + w / 2 - tot / 2
                yy = y + 1.4 + ri * 4.9
                for s in rr:
                    ww = tw(s, 'SansB', 5.0) + 2.4
                    rrect(c, cx, yy, ww, 3.9, 0.8, fill=NAVY)
                    T(c, cx + ww / 2, yy + 2.95, s, 'SansB', 5.0, WHITE, align='center')
                    cx += ww + 1.2
        ent.append(dict(name='송폼 마커 (Section)', desc='구간 이름을 박스로: [Intro] [Verse] [Chorus] [Fill] [Outro]', draw=e_section))

        def e_count(c, eng, x, y, w, h):
            T(c, x + w / 2, y + h / 2 + 1.0, '1 e & a  2 e & a', 'MusB', 8.2, INK, align='center')
        ent.append(dict(name='카운트 가이드 (Count)', desc="16분 세기: 1 e & a 2 e & a — 8분은 1 & 2 &", draw=e_count))

        def e_stick(c, eng, x, y, w, h):
            T(c, x + w / 2, y + h / 2 + 1.1, 'R  L  R  L  R  L', 'MusB', 8.4, INK, align='center')
        ent.append(dict(name='스틱킹 (Sticking)', desc='R = 오른손, L = 왼손 — 필인 손순서를 음표 위에', draw=e_stick))

        def e_dyn(c, eng, x, y, w, h):
            T(c, x + w / 2, y + h / 2 + 1.4, 'p   mp   mf   f', 'MusI', 11.0, INK, align='center')
        ent.append(dict(name='다이나믹 (Dynamics)', desc='여리게(p) → 세게(f) — p < mp < mf < f', draw=e_dyn))

        def e_tempo(c, eng, x, y, w, h):
            draw_tempo_mark(c, x + w / 2, y + h / 2 + 1.6, 92, size_pt=10.0, color=INK, align='center')
        ent.append(dict(name='템포 · BPM (Tempo)', desc='bpm = 1분에 92개의 4분음표 — 곡의 빠르기', draw=e_tempo))

        def e_bar(c, eng, x, y, w, h):
            ls = 1.45
            top = y + 3.2
            yb, bm = mini_staff(c, x + 2.2, x + w - 2.2, top, ls)
            eng.ls = ls * mm; eng.ls_mm = ls; eng._yb = yb
            eng.barline(c, (x + w * 0.5) * mm, yb)
            T(c, x + 3.0, top - 0.85, '1', 'SansB', 5.8, NAVY_SOFT)
            T(c, x + w * 0.5 + 1.0, top - 0.85, '5', 'SansB', 5.8, NAVY_SOFT)
            eng.simple_note(c, (x + 9.5) * mm, yb, 5, 'normal', 'quarter', up=True)
            eng.simple_note(c, (x + w * 0.5 + 8.0) * mm, yb, 5, 'normal', 'quarter', up=True)
        ent.append(dict(name='마디 번호 (Bar Number)', desc='시스템 첫 마디 왼쪽 위 — 연습 때 위치 짚기', draw=e_bar))

        def e_clef(c, eng, x, y, w, h):
            ls = 1.72
            top = y + 2.0
            yb, bm = mini_staff(c, x + 3.0, x + w - 3.0, top, ls)
            eng.ls = ls * mm; eng.ls_mm = ls; eng._yb = yb
            eng.clef_neutral(c, (x + w / 2 - 5.0) * mm, yb)
            eng.timesig(c, (x + w / 2 + 5.0) * mm, yb, 4, 4)
        ent.append(dict(name='중립 퍼커션 클레프 (Clef)', desc='두 세로 막대 = 음높이 없는 타악기 보표 (박자표와 함께)', draw=e_clef))

        return ent


def bottomA_label(top_line_mm, ls_mm):
    return top_line_mm + 4 * ls_mm


# --------------------------------------------------------------------------
# 10. 책(book) 조립 · CLI
# --------------------------------------------------------------------------
def build_book_from_json(data, footer=None, base_dir=None):
    """book JSON(dict) → Book.  pages 항목의 "source"는 base_dir 기준 상대 경로 JSON 파일."""
    book = Book(footer=footer if footer is not None else data.get('footer'))
    book.title_meta = data.get('title')
    pages = data.get('pages')
    if pages is None:
        # 단일 score JSON
        pages = [{'type': 'score', 'score': data}]
    for entry in pages:
        typ = entry.get('type', 'score')
        if typ == 'legend':
            book.add_page(LegendPage(entry).make_callback())
        elif typ == 'score':
            sc = entry.get('score')
            if sc is None and entry.get('source'):
                src = entry['source']
                if base_dir and not os.path.isabs(src):
                    src = os.path.join(base_dir, src)
                with open(src, encoding='utf-8') as fp:
                    sc = json.load(fp)
            if sc is None:
                sc = entry
            sp = ScorePages(sc)
            for cb in sp.make_callbacks():
                book.add_page(cb)
        else:
            raise ValueError('알 수 없는 page type: %r' % typ)
    return book


def build_book_from_files(files, footer=None, legend_first=False, legend_spec=None):
    """score/book JSON 파일 여러 개 → Book (파일 순서대로 이어 붙임)."""
    book = Book(footer=footer)
    for i, f in enumerate(files):
        with open(f, encoding='utf-8') as fp:
            data = json.load(fp)
        if legend_first and i == 0:
            book.add_page(LegendPage(legend_spec or {}).make_callback())
        if 'pages' in data:
            b2 = build_book_from_json(dict(data, footer=data.get('footer', footer)),
                                      base_dir=os.path.dirname(os.path.abspath(f)))
            if book.title_meta is None:
                book.title_meta = b2.title_meta
            book.pages.extend(b2.pages)
        else:
            for cb in ScorePages(data).make_callbacks():
                book.add_page(cb)
    return book


def main(argv=None):
    ap = argparse.ArgumentParser(description='PAS 표준 드럼 악보 JSON → A4 벡터 PDF 조판 엔진')
    ap.add_argument('inputs', nargs='+', help='score JSON(drum-score/v1) 또는 book JSON(drum-book/v1)')
    ap.add_argument('-o', '--out', required=True, help='출력 PDF 경로')
    ap.add_argument('--footer', default=None, help='꼬리글 문구 (기본: Standard Drum Notation Template v1.0 · 존스뮤직라이브카페 (리로디세))')
    ap.add_argument('--legend-first', action='store_true', help='첫 장에 PAS 5선지 기준표(Legend)를 넣는다')
    ap.add_argument('--png-prefix', default=None, help='PNG 미리보기 경로 접두어 (예: preview → preview_p1.png …)')
    ap.add_argument('--dpi', type=int, default=150, help='PNG 미리보기 해상도 (기본 150)')
    args = ap.parse_args(argv)
    book = build_book_from_files(args.inputs, footer=args.footer, legend_first=args.legend_first)
    out = book.render(args.out, png_prefix=args.png_prefix, dpi=args.dpi)
    print('PDF:', out, '(%d쪽)' % len(book.pages))
    return 0


if __name__ == '__main__':
    sys.exit(main())
