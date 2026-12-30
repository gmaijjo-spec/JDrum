#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_pwa.py 에 [jdrum-actions] 병합 구문을 넣는다(여러 번 실행해도 안전).

build_pwa.py 의 하드코딩 TRANSCRIBED 사전이 끝나는 '}' 바로 뒤에 아래 코드를 삽입한다.

    try:
        _tj = json.loads((Path(__file__).resolve().parent / "transcribed.json").read_text(encoding="utf-8"))
        for _vid, _ent in _tj.get("songs", {}).items():
            TRANSCRIBED[_vid] = _ent
    except FileNotFoundError:
        pass

→ 로컬 작업실에서 매일 채보한 곡은 지금처럼 build_pwa.py 의 TRANSCRIBED 를 직접 고치고,
  GitHub Actions 자동 채보는 transcribed.json 에만 기록한다. build_pwa.py 의 하드코딩 사전에
  없는 곡만 transcribed.json 에서 더한다(하드코딩 사전이 항상 우선).

사용:  python3 tools/transcribe/patch_build.py [build_pwa.py 경로]
반환:  0 = 패치함/이미 패치됨, 2 = TRANSCRIBED 사전을 찾지 못함
"""
import sys
from pathlib import Path

MARK = "# [jdrum-actions] transcribed.json merge"

SNIPPET = """{mark} — GitHub Actions 자동 채보 곡(transcribed.json)을 TRANSCRIBED 에 합칩니다.
# 로컬에서 직접 넣은 곡(위 사전)이 항상 우선이고, 사전에 없는 곡만 transcribed.json 에서 더합니다.
# (매일 5곡 작업이 나중에 같은 곡을 하드코딩 사전에 정식으로 추가하면 그 내용이 이깁니다.)
try:
    _tj = json.loads((Path(__file__).resolve().parent / "transcribed.json").read_text(encoding="utf-8"))
    _old_tr = dict(TRANSCRIBED)
    _added = 0
    for _vid, _ent in _tj.get("songs", {{}}).items():
        if _ent.get("prefix") != f"scores/{{_vid}}":
            raise SystemExit(f"transcribed.json[{{_vid}}]: prefix 는 scores/{{_vid}} 여야 합니다")
        if _vid in TRANSCRIBED:
            continue
        TRANSCRIBED[_vid] = _ent
        _added += 1
    print(f"[transcribed.json] {{_added}}곡 추가 (하드코딩 {{len(_old_tr)}}곡 + JSON, 합계 {{len(TRANSCRIBED)}}곡)")
except FileNotFoundError:
    pass
"""

def find_dict_end(text, start_brace):
    """text[start_brace] == '{' 부터 짝이 맞는 '}' 위치를 돌려준다(문자열·주석 무시)."""
    i = start_brace
    n = len(text)
    depth = 0
    while i < n:
        ch = text[i]
        if ch == "#":
            j = text.find("\n", i)
            i = n if j == -1 else j + 1
            continue
        if ch in ("'", '"') or text.startswith(('"""', "'''"), i):
            if text.startswith(('"""', "'''"), i):
                q = text[i:i + 3]
                j = text.find(q, i + 3)
                i = n if j == -1 else j + 3
                continue
            q = ch
            i += 1
            while i < n and text[i] != q:
                if text[i] == "\\":
                    i += 1
                i += 1
            i += 1
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def patch_file(path):
    p = Path(path)
    s = p.read_text(encoding="utf-8")
    if MARK in s:
        return "already"
    key = "TRANSCRIBED = {"
    k = s.find(key)
    if k == -1:
        return "notfound"
    brace = s.find("{", k)
    end = find_dict_end(s, brace)
    if end == -1:
        return "notfound"
    snippet = SNIPPET.format(mark=MARK)
    s2 = s[:end + 1] + "\n\n" + snippet + s[end + 1:]
    p.write_text(s2, encoding="utf-8")
    return "patched"


def main():
    if len(sys.argv) > 1:
        target = Path(sys.argv[1])
    else:
        target = Path(__file__).resolve().parents[2] / "build_pwa.py"
    res = patch_file(target)
    print(f"[patch_build] {target}: {res}")
    return 0 if res in ("patched", "already") else 2


if __name__ == "__main__":
    raise SystemExit(main())
