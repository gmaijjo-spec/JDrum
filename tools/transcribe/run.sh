#!/usr/bin/env bash
# JDrum GitHub Actions 자동 채보 — 실행 진입점
#   워크플로(.github/workflows/transcribe.yml)가 이 스크립트를 부릅니다.
#   환경변수: VIDEO_ID · TITLE · ARTIST · CHANNEL · GEMINI_API_KEY(시크릿) · GITHUB_TOKEN(자동)
set -euo pipefail
REPO="${GITHUB_WORKSPACE:-$(pwd)}"
cd "$REPO"

echo "== [1] Python 패키지 설치 (reportlab · pymupdf · pillow) =="
python3 -m pip install --quiet --no-cache-dir --disable-pip-version-check "reportlab>=4.2" "pymupdf>=1.24" "pillow>=10"

# build_pwa.py 는 /workspace 기준 경로를 쓴다 → 러너 작업공간에 같은 모양의 /workspace 를 만든다(저장소 밖 임시 폴더).
echo "== [2] /workspace 작업 레이아웃 준비 =="
sudo mkdir -p /workspace/work/abcdrump-miniapp/data /workspace/mini-apps/abcdrum-practice /workspace/documents/drum-standard
sudo ln -sfn "$REPO" /workspace/work/jdrum-pwa
sudo cp "$REPO/tools/transcribe/data/songs.json" /workspace/work/abcdrump-miniapp/songs.json
sudo cp "$REPO/tools/transcribe/data/channels_full.json" "$REPO/tools/transcribe/data/pad_videos.json" /workspace/work/abcdrump-miniapp/data/
sudo cp "$REPO/songs-data.js" /workspace/mini-apps/abcdrum-practice/songs-data.js
sudo cp -r "$REPO/scores" /workspace/mini-apps/abcdrum-practice/scores
sudo chown -R "$(id -un)":"$(id -gn)" /workspace

echo "== [3] 자동 채보 파이프라인 =="
python3 tools/transcribe/pipeline.py
