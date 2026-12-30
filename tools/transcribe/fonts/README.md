# 악보 조판용 폰트 (tools/transcribe/fonts)

GitHub Actions 러너에는 한글 폰트가 없어서, 악보 조판 엔진(`render_drum_pdf.py`)이 쓰는
폰트를 저장소에 함께 넣었습니다. 모두 무료 재배포 가능 라이선스입니다.

| 파일 | 원본 | 라이선스 | 비고 |
|---|---|---|---|
| `NotoSansKR-Regular.ttf` · `NotoSansKR-Bold.ttf` | Google Noto Sans KR | SIL Open Font License 1.1 | 용량을 줄이려 **한글 음절 전체(U+AC00–D7A3) + 자모 + 라틴 + 문장부호·기호**만 남긴 서브셋 (원본 6.2MB → 2.9MB) |
| `NotoSerifKR-Regular.ttf` · `NotoSerifKR-SemiBold.ttf` | Google Noto Serif KR | SIL Open Font License 1.1 | 같은 범위 서브셋 (원본 14.1MB → 9.3MB) |
| `LiberationSerif-Regular/Bold/Italic/BoldItalic.ttf` | Liberation Fonts (SIL OFL) | SIL Open Font License 1.1 | 원본 그대로 |

서브셋에 든 문자 범위: U+0020–007E(ASCII), U+00A0–00FF, U+1100–11FF(한글 자모), U+2000–206F,
U+2100–214F, U+2190–21FF(화살표), U+2200–22FF(수학 기호 — ⊗ 크래시 기호 등), U+2300–23FF,
U+2460–24FF, U+2500–25FF, U+2600–27BF(♩♪ 등 음악 기호), U+3000–303F, U+3130–318F,
U+3200–33FF, U+AC00–D7A3(한글 음절 전체), U+FE00–FE0F, U+FF00–FFEF(전각).
**한자·가나는 들어 있지 않습니다** — 악보 문구는 한국어·영어만 씁니다.

폰트를 바꾸려면 `work/pdf-fonts/` 의 원본 TTF 로 같은 서브셋을 만들거나 원본을 그대로 복사하면 됩니다.
