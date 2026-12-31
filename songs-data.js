/* ============================================================
   JDrum 연습실 — 곡장 아카이브 데이터 (매일 10곡씩 누적)
   ------------------------------------------------------------
   · 이 파일이 '곡장'(아카이브)의 원본입니다. 매일 10곡씩 아래 배열 끝(또는 앞)에
     새 곡을 추가하고 `work/abcdrump-miniapp/build_miniapp.py`를 실행하면
     index.html(정적 YouTube 링크 포함)과 songs_backlog.json(대기 목록)이 함께 갱신됩니다.
   · 각 곡 필드
       id         : YouTube video_id (예: "dLhU9HIj67w")
       title      : 곡 제목
       artist     : 아티스트
       genre      : "가요" | "트로트" | "팝·록"
       url        : "https://youtu.be/<video_id>"
       added_date : 곡장에 담은 날짜 "YYYY-MM-DD"
       rhythm_key : 탭 1 리듬 악보 10종 중 하나
                    beat8 | beat8_sync | ballad16 | slowrock | shuffle
                    | trot | disco | bossa | rumba | fill8_16
       bpm_est    : 추정 BPM (모르면 null)
       tip        : 한 줄 연습 포인트
       dur        : YouTube 영상 길이(초) — 표시용
   · 원칙: 유튜브 공개 영상 URL만 연결합니다. akbosharp.com 등 유료 악보
     이미지/PDF는 절대 복제·스크랩·임베드하지 않습니다.
   ============================================================ */
window.ABDRUM_META = {
  "archive_title": "JDrum 곡장",
  "updated_at": "2026-12-31",
  "daily_quota": 10,
  "playlist_url": "https://www.youtube.com/playlist?list=PLXX48_TkfOZejqgEbCJer538LZaZ1jQQ1",
  "sheet_shop_url": "https://www.akbosharp.com/sub01/sub01.php?ca_depth1=ABC+Drum&ca_depth2=Featured",
  "total_collected": 643
};

window.ABDRUM_SONGS = [
  {
    "id": "dLhU9HIj67w",
    "title": "Ob-La-Di,Ob-La-Da",
    "artist": "The Beatles",
    "genre": "팝·록",
    "url": "https://youtu.be/dLhU9HIj67w",
    "added_date": "2026-12-27",
    "rhythm_key": "beat8",
    "bpm_est": 113,
    "tip": "스카풍 오프비트 — 하이햇 뒷박을 살짝 강조하고 스네어는 2·4박에 또박또박.",
    "dur": 199
  },
  {
    "id": "jwi9P5NL8rU",
    "title": "사랑이 비를 맞아요",
    "artist": "배금성",
    "genre": "트로트",
    "url": "https://youtu.be/jwi9P5NL8rU",
    "added_date": "2026-12-27",
    "rhythm_key": "trot",
    "bpm_est": 120,
    "tip": "트로트 8비트 — 킥이 1·2&·3으로 굴러가요. 하이햇 8분음표를 고르게, 스네어는 2·4박.",
    "dur": 234
  },
  {
    "id": "XPsVfi_uJ-c",
    "title": "사랑했지만",
    "artist": "김광석",
    "genre": "가요",
    "url": "https://youtu.be/XPsVfi_uJ-c",
    "added_date": "2026-12-27",
    "rhythm_key": "ballad16",
    "bpm_est": 78,
    "tip": "느린 16비트 발라드 — 하이햇을 가늘게 16분음표로 깔고, 후렴에서 크래시로 힘을 빼세요.",
    "dur": 261
  },
  {
    "id": "S9soXN5u-Dk",
    "title": "서울의 달",
    "artist": "김건모",
    "genre": "가요",
    "url": "https://youtu.be/S9soXN5u-Dk",
    "added_date": "2026-12-27",
    "rhythm_key": "slowrock",
    "bpm_est": 82,
    "tip": "12/8 슬로우 — 셋잇단 하이햇을 고르게, 스네어는 2·4박에 묵직하게.",
    "dur": 228
  },
  {
    "id": "oXfl07kBv3w",
    "title": "나는 못난이",
    "artist": "딕훼밀리",
    "genre": "가요",
    "url": "https://youtu.be/oXfl07kBv3w",
    "added_date": "2026-12-27",
    "rhythm_key": "beat8",
    "bpm_est": 118,
    "tip": "경쾌한 8비트 — 라라라 후렴에서 하이햇을 살짝 열어 분위기를 올려 보세요.",
    "dur": 204
  },
  {
    "id": "DfGmAqzeGyo",
    "title": "You Give Love A Bad Name",
    "artist": "Bonjovi",
    "genre": "팝·록",
    "url": "https://youtu.be/DfGmAqzeGyo",
    "added_date": "2026-12-27",
    "rhythm_key": "beat8",
    "bpm_est": 123,
    "tip": "록 8비트 — 2·4박 스네어를 힘 있게, 후렴 끝 필인은 하이탐→미드탐→플로어탐 순서로.",
    "dur": 232
  },
  {
    "id": "SMxbu_5U6S8",
    "title": "달빛 창가에서",
    "artist": "도시아이들",
    "genre": "가요",
    "url": "https://youtu.be/SMxbu_5U6S8",
    "added_date": "2026-12-27",
    "rhythm_key": "disco",
    "bpm_est": 107,
    "tip": "디스코 그루브 — 4박 킥을 고르게, 뒷박에서 오픈 하이햇을 '챠' 하고 열었다 바로 닫으세요.",
    "dur": 211
  },
  {
    "id": "NYYkFP-WF7w",
    "title": "남자의 인생",
    "artist": "나훈아",
    "genre": "트로트",
    "url": "https://youtu.be/NYYkFP-WF7w",
    "added_date": "2026-12-27",
    "rhythm_key": "ballad16",
    "bpm_est": 64,
    "tip": "느린 4/4 발라드 — 16분음표 하이햇을 작게, 2·4박 스네어로 가슴을 울리게.",
    "dur": 226
  },
  {
    "id": "0D8QjtPOJAo",
    "title": "Diana",
    "artist": "Paul anka",
    "genre": "팝·록",
    "url": "https://youtu.be/0D8QjtPOJAo",
    "added_date": "2026-12-27",
    "rhythm_key": "beat8",
    "bpm_est": 143,
    "tip": "옛날 로큰롤 8비트 — 143의 빠른 템포, 스트레이트 8분음표로 가볍게 달려가요.",
    "dur": 148
  },
  {
    "id": "iFXbAJizZeQ",
    "title": "Good Goodbye",
    "artist": "화사(HWASA)",
    "genre": "가요",
    "url": "https://youtu.be/iFXbAJizZeQ",
    "added_date": "2026-12-27",
    "rhythm_key": "beat8_sync",
    "bpm_est": 101,
    "tip": "싱코페이션 킥 — 1·2&·3&로 엇박을 타는 킥을 하이햇으로 박을 잡으며 정확히.",
    "dur": 233
  },
  {
    "id": "C4lvishF9HI",
    "title": "입춘",
    "artist": "한로로",
    "genre": "가요",
    "url": "https://youtu.be/C4lvishF9HI",
    "added_date": "2026-12-27",
    "rhythm_key": "ballad16",
    "bpm_est": 80,
    "tip": "잔잔한 인디 포크 발라드 — 16분음표 하이햇을 가늘게 깔고, 후렴에서 크래시로 감정을 열어 보세요.",
    "dur": 235
  },
  {
    "id": "638BDPkSpf8",
    "title": "빗속의 여인",
    "artist": "김건모",
    "genre": "가요",
    "url": "https://youtu.be/638BDPkSpf8",
    "added_date": "2026-12-27",
    "rhythm_key": "disco",
    "bpm_est": 143,
    "tip": "빠른 디스코 댄스 — 4박 킥을 고르게 밟고, 뒷박 오픈 하이햇을 '챠' 하고 짧게 열었다 닫으세요.",
    "dur": 192
  },
  {
    "id": "fYAehmmuhH4",
    "title": "인생아 고마웠다",
    "artist": "조항조",
    "genre": "트로트",
    "url": "https://youtu.be/fYAehmmuhH4",
    "added_date": "2026-12-27",
    "rhythm_key": "ballad16",
    "bpm_est": 73,
    "tip": "느린 트로트 발라드 — 16분음표 하이햇을 작게, 2·4박 스네어를 묵직하게; 간주에선 하이탐 필인으로 감정을 풀어 보세요.",
    "dur": 274
  },
  {
    "id": "ykgdQ2sLSAM",
    "title": "You Got It",
    "artist": "Roy Orbison",
    "genre": "팝·록",
    "url": "https://youtu.be/ykgdQ2sLSAM",
    "added_date": "2026-12-27",
    "rhythm_key": "beat8",
    "bpm_est": 115,
    "tip": "부드러운 팝록 8비트 — 115 템포에 하이햇을 고르게 깔고, 2·4박 스네어를 살짝 눌러 여유 있게.",
    "dur": 226
  },
  {
    "id": "Bvl8vE6_kag",
    "title": "사랑해요",
    "artist": "고은희,이정란",
    "genre": "가요",
    "url": "https://youtu.be/Bvl8vE6_kag",
    "added_date": "2026-12-27",
    "rhythm_key": "beat8",
    "bpm_est": 72,
    "tip": "1980년대 슬로우 고고 — 느린 템포에 하이햇 8분음표를 고르게, 스네어 2·4박을 부드럽게 뒤로 눌러 주세요.",
    "dur": 252
  },
  {
    "id": "vVx5bvQAnrQ",
    "title": "Losing My Religion",
    "artist": "R.E.M",
    "genre": "팝·록",
    "url": "https://youtu.be/vVx5bvQAnrQ",
    "added_date": "2026-12-27",
    "rhythm_key": "beat8",
    "bpm_est": 126,
    "tip": "만돌린 리프 위 담백한 8비트 — 하이햇은 가볍게, 스네어 2·4박은 반듯하게; 후렴에 들어갈 때만 크래시로 힘을 주세요.",
    "dur": 279
  },
  {
    "id": "jtRWuKXH1V0",
    "title": "꿈속의 사랑",
    "artist": "현인",
    "genre": "트로트",
    "url": "https://youtu.be/jtRWuKXH1V0",
    "added_date": "2026-12-27",
    "rhythm_key": "shuffle",
    "bpm_est": 120,
    "tip": "경쾌한 스윙 풍 셔플 — 하이햇을 셋잇단 1·3번째로 굴리고, 스네어 2·4박에 살짝 스윙을 얹어 보세요.",
    "dur": 259
  },
  {
    "id": "n2gS47XnMBg",
    "title": "I Want to Break Free",
    "artist": "Queen",
    "genre": "팝·록",
    "url": "https://youtu.be/n2gS47XnMBg",
    "added_date": "2026-12-27",
    "rhythm_key": "beat8",
    "bpm_est": 109,
    "tip": "신스팝 록 8비트 — 109 템포에 하이햇 8분음표를 고르게, 후렴에서 스네어 2·4박과 크래시로 힘을 주세요.",
    "dur": 239
  },
  {
    "id": "30HsNvHgyoI",
    "title": "EVERYTHING",
    "artist": "검정치마",
    "genre": "가요",
    "url": "https://youtu.be/30HsNvHgyoI",
    "added_date": "2026-12-27",
    "rhythm_key": "ballad16",
    "bpm_est": 60,
    "tip": "아주 느린 인디 발라드 — 60 템포에 16분음표 하이햇을 가늘게, 2·4박 스네어를 길게 울려 보세요.",
    "dur": 289
  },
  {
    "id": "t0HumHC2C8M",
    "title": "고향역",
    "artist": "나훈아",
    "genre": "트로트",
    "url": "https://youtu.be/t0HumHC2C8M",
    "added_date": "2026-12-27",
    "rhythm_key": "trot",
    "bpm_est": 120,
    "tip": "고고 트로트 8비트 — 쿵작짝자로 굴러가는 킥 1·2·3, 하이햇 8분음표는 고르게, 스네어 2·4박에 마디 끝 필인까지.",
    "dur": 183
  },
  {
    "id": "nCtwN7xubX4",
    "title": "허공",
    "artist": "조용필",
    "genre": "가요",
    "url": "https://youtu.be/nCtwN7xubX4",
    "added_date": "2026-12-28",
    "rhythm_key": "slowrock",
    "bpm_est": 86,
    "tip": "3/4 왈츠 트로트 — 한 마디 '쿵-짝-짝' 세 박을 크게 흔들며 2·3박을 가볍게 밟고, 4마디마다 크래시로 호흡을 이어 보세요.",
    "dur": 197
  },
  {
    "id": "bBY0vWTTKZw",
    "title": "Love Hurts",
    "artist": "Nazareth",
    "genre": "팝·록",
    "url": "https://youtu.be/bBY0vWTTKZw",
    "added_date": "2026-12-28",
    "rhythm_key": "beat8",
    "bpm_est": 80,
    "tip": "느린 파워 발라드 8비트 — 하이햇 8분음표를 가늘게 깔고, 킥 1·2&·3과 2·4박 스네어를 또박또박; 후렴에서 크래시로 크게 울려 보세요.",
    "dur": 242
  },
  {
    "id": "p7txARLADFE",
    "title": "살다보면",
    "artist": "권진원",
    "genre": "가요",
    "url": "https://youtu.be/p7txARLADFE",
    "added_date": "2026-12-28",
    "rhythm_key": "ballad16",
    "bpm_est": 94,
    "tip": "잔잔한 16비트 발라드 — 16분음표 하이햇을 얇게 깔고 2·4박 스네어를 부드럽게; 후렴에서 크래시로 감정을 열어 보세요.",
    "dur": 258
  },
  {
    "id": "yU8VO_ii1e4",
    "title": "고백",
    "artist": "델리스파이스",
    "genre": "가요",
    "url": "https://youtu.be/yU8VO_ii1e4",
    "added_date": "2026-12-28",
    "rhythm_key": "ballad16",
    "bpm_est": 80,
    "tip": "느린 인디 록 발라드 — 16분음표 하이햇을 가늘게, 2·4박 스네어는 묵직하게; 마디 끝 필인은 절제해서 담백하게.",
    "dur": 321
  },
  {
    "id": "eRU0d0gpICU",
    "title": "목포의 눈물",
    "artist": "조용필",
    "genre": "가요",
    "url": "https://youtu.be/eRU0d0gpICU",
    "added_date": "2026-12-28",
    "rhythm_key": "trot",
    "bpm_est": 76,
    "tip": "느린 트로트 — 2/4 박자를 4/4로 여유 있게 세며 '쿵-짝'을 크게, 굴곡마다 스네어 롤·크래시로 한을 실어 보세요.",
    "dur": 173
  },
  {
    "id": "KHAE02wsKmk",
    "title": "Listen",
    "artist": "Beyoncé",
    "genre": "팝·록",
    "url": "https://youtu.be/KHAE02wsKmk",
    "added_date": "2026-12-28",
    "rhythm_key": "ballad16",
    "bpm_est": 61,
    "tip": "아주 느린 R&B 발라드 — 16분음표 하이햇을 고르게, 킥은 1·2&·3에, 스네어는 2·4박에; 4박 끝 오픈 하이햇을 잊지 마세요.",
    "dur": 218
  },
  {
    "id": "k08WaPk7NUs",
    "title": "Sweet Chaos",
    "artist": "DAY6(데이식스)",
    "genre": "가요",
    "url": "https://youtu.be/k08WaPk7NUs",
    "added_date": "2026-12-28",
    "rhythm_key": "shuffle",
    "bpm_est": 100,
    "tip": "빠른 셔플 록 — 셋잇단(3연음) 하이햇을 1·3번째로 굴리고, 간주 업비트 킥도 3연음에 정확히 맞춰 보세요. (원곡 200 BPM)",
    "dur": 235
  },
  {
    "id": "SUFGSmWC7jM",
    "title": "Golden",
    "artist": "HUNTR/X(헌트릭스)",
    "genre": "가요",
    "url": "https://youtu.be/SUFGSmWC7jM",
    "added_date": "2026-12-28",
    "rhythm_key": "disco",
    "bpm_est": 123,
    "tip": "4분음표 킥이 굴러가는 팝 댄스 — 네 박 킥을 고르게 밟고, 뒷박 오픈 하이햇 '챠'와 셋잇단 리듬을 살려 보세요.",
    "dur": 192
  },
  {
    "id": "x0QnnuP1PDE",
    "title": "새벽기차",
    "artist": "다섯손가락",
    "genre": "가요",
    "url": "https://youtu.be/x0QnnuP1PDE",
    "added_date": "2026-12-28",
    "rhythm_key": "ballad16",
    "bpm_est": 68,
    "tip": "느린 16비트 발라드 — 16분음표 하이햇을 아주 가늘게, 2·4박 스네어를 길게 울리고; 후렴에서 크래시로 감정을 이어 보세요.",
    "dur": 243
  },
  {
    "id": "K0gY_WGEu9k",
    "title": "하늘색 꿈",
    "artist": "로커스트",
    "genre": "가요",
    "url": "https://youtu.be/K0gY_WGEu9k",
    "added_date": "2026-12-28",
    "rhythm_key": "beat8_sync",
    "bpm_est": 135,
    "tip": "펑키한 8비트 록 — 싱코페이션 킥(1·2&·3&)을 살리고 2·4박 스네어는 단단하게; 후렴에서 크래시로 힘을 주세요.",
    "dur": 249
  },
  {
    "id": "9xIiaioONIo",
    "title": "Won't Go Home Without You",
    "artist": "Maroon5",
    "genre": "팝·록",
    "url": "https://youtu.be/9xIiaioONIo",
    "added_date": "2026-12-29",
    "rhythm_key": "beat8",
    "bpm_est": 110,
    "tip": "미드템포 팝 발라드 8비트 — 하이햇 8분음표를 고르게 깔고 2·4박 스네어에 여유를 두며, 후렴에서 크래시로 감정을 열어 보세요.",
    "dur": 242
  },
  {
    "id": "jlitkHABQ1I",
    "title": "Congratulations",
    "artist": "DAY6(데이식스)",
    "genre": "가요",
    "url": "https://youtu.be/jlitkHABQ1I",
    "added_date": "2026-12-29",
    "rhythm_key": "beat8_sync",
    "bpm_est": 90,
    "tip": "라이드 8분음표 위에 킥이 1·3&로 엇박을 밟아요. 스네어는 2·4박, 필인은 셋잇단 16분음표로 굴려 보세요.",
    "dur": 239
  },
  {
    "id": "Rb5yqp1b2K0",
    "title": "Livin' On A Prayer",
    "artist": "Bonjovi",
    "genre": "팝·록",
    "url": "https://youtu.be/Rb5yqp1b2K0",
    "added_date": "2026-12-29",
    "rhythm_key": "beat8",
    "bpm_est": 123,
    "tip": "아레나 록 8비트 — 하이햇 8분음표를 끝까지 고르게, 2·4박 스네어를 크게; 필인은 스네어+플로어탐 8분음표 유니즌으로.",
    "dur": 239
  },
  {
    "id": "23w4RxO8-P8",
    "title": "Dreams",
    "artist": "The Cranberries",
    "genre": "팝·록",
    "url": "https://youtu.be/23w4RxO8-P8",
    "added_date": "2026-12-29",
    "rhythm_key": "beat8",
    "bpm_est": 128,
    "tip": "드림팝 8비트 — 하이햇 8분음표를 가볍게 계속 굴리며 2·4박 스네어와 킥을 담백하게; 후렴에서 크래시로 분위기를 올려 보세요.",
    "dur": 262
  },
  {
    "id": "DuxWgyuDMcw",
    "title": "Yellow",
    "artist": "Coldplay",
    "genre": "팝·록",
    "url": "https://youtu.be/DuxWgyuDMcw",
    "added_date": "2026-12-29",
    "rhythm_key": "beat8_sync",
    "bpm_est": 87,
    "tip": "느린 팝록 — 도입은 오픈 하이햇 8분음표, 벌스는 킥을 1·1&·3·3&로 싱코페이션; 후렴은 크래시 8분음표로 넓게 울리세요.",
    "dur": 279
  },
  {
    "id": "p4_ejKpszs8",
    "title": "Don't Look Back In Anger",
    "artist": "Oasis",
    "genre": "팝·록",
    "url": "https://youtu.be/p4_ejKpszs8",
    "added_date": "2026-12-29",
    "rhythm_key": "beat8",
    "bpm_est": 82,
    "tip": "브릿팝 8비트 — 하이햇 8분음표와 2·4박 스네어를 느긋하게; 후렴은 라이드로 바꾸고 아웃트로의 셋잇단 필인을 미리 연습하세요.",
    "dur": 302
  },
  {
    "id": "uyhBmrAc04s",
    "title": "Uptown Funk",
    "artist": "Mark Ronson(ft.Bruno Mars)",
    "genre": "팝·록",
    "url": "https://youtu.be/uyhBmrAc04s",
    "added_date": "2026-12-29",
    "rhythm_key": "beat8_sync",
    "bpm_est": 115,
    "tip": "펑크 그루브 — 하이햇 8분음표 위 2·4박 스네어는 단단하게, 3& 뒤 스네어 고스트 노트는 약하게; 싱코 킥을 정확히 밟으세요.",
    "dur": 284
  },
  {
    "id": "I8q9VMu9fpA",
    "title": "I'm Not The Only One",
    "artist": "Sam Smith",
    "genre": "팝·록",
    "url": "https://youtu.be/I8q9VMu9fpA",
    "added_date": "2026-12-29",
    "rhythm_key": "beat8",
    "bpm_est": 82,
    "tip": "소울 발라드 8비트 — 하이햇 8분음표를 절반 볼륨으로 가늘게, 킥 1·3·스네어 2·4박을 여유 있게; 셈여림을 절제하세요.",
    "dur": 250
  },
  {
    "id": "Z1y5eXzJTiY",
    "title": "Rolling In The Deep",
    "artist": "Adele",
    "genre": "팝·록",
    "url": "https://youtu.be/Z1y5eXzJTiY",
    "added_date": "2026-12-29",
    "rhythm_key": "beat8",
    "bpm_est": 105,
    "tip": "스톰핑 8비트 — 네 박 킥(1·2·3·4)을 단단히 밟고 2·4박 스네어를 크게; 벌스는 절제하고 후렴에서 크래시로 터뜨리세요.",
    "dur": 231
  },
  {
    "id": "JFhtuomfOJM",
    "title": "Beautiful Things",
    "artist": "Benson Boone",
    "genre": "팝·록",
    "url": "https://youtu.be/JFhtuomfOJM",
    "added_date": "2026-12-29",
    "rhythm_key": "slowrock",
    "bpm_est": 70,
    "tip": "4/4로 시작해 1:05부터 6/8로 바뀌는 록 발라드 — 셋잇단 하이햇을 고르게, 후렴은 크래시와 큰 셈여림으로 터뜨리세요.",
    "dur": 177
  },
  {
    "id": "TSZeMHSU8a0",
    "title": "HAPPY",
    "artist": "DAY6(데이식스)",
    "genre": "가요",
    "url": "https://youtu.be/TSZeMHSU8a0",
    "added_date": "2026-12-30",
    "rhythm_key": "beat8_sync",
    "bpm_est": 160,
    "tip": "빠른 록 8비트 — 하이햇 8분음표를 160에서도 고르게 유지하고, 킥은 1·1&·3·3&로 두 번씩 붙여 밟으세요. 필인은 2·4박 스네어 16분음표 넷씩 두 번.",
    "dur": 202
  },
  {
    "id": "PS7m1N0pMGY",
    "title": "나는 반딧불",
    "artist": "황가람",
    "genre": "가요",
    "url": "https://youtu.be/PS7m1N0pMGY",
    "added_date": "2026-12-30",
    "rhythm_key": "ballad16",
    "bpm_est": 74,
    "tip": "어쿠스틱 발라드 — 하이햇 16분음표를 가늘게 깔고 1·3&박 킥, 2·4박 스네어로 차분하게; 후렴에서 셈여림을 조금만 올리세요.",
    "dur": 220
  },
  {
    "id": "xaRFMyPnV8Y",
    "title": "Lose Control(Live)",
    "artist": "Teddy Swims",
    "genre": "팝·록",
    "url": "https://youtu.be/xaRFMyPnV8Y",
    "added_date": "2026-12-30",
    "rhythm_key": "slowrock",
    "bpm_est": 80,
    "tip": "6/8 소울 발라드 라이브 숏클립 — 셋잇단 하이햇을 물결처럼 고르게, 2·4박(셋잇단 4·10번째) 스네어는 부드럽게; 고스트 노트는 약하게.",
    "dur": 59
  },
  {
    "id": "mwW44xT9XXI",
    "title": "예뻤어",
    "artist": "DAY6(데이식스)",
    "genre": "가요",
    "url": "https://youtu.be/mwW44xT9XXI",
    "added_date": "2026-12-30",
    "rhythm_key": "beat8",
    "bpm_est": 84,
    "tip": "기본 8비트 — 크래시와 함께 1박 킥, 하이햇 8분음표·스네어 2·4박·킥 3·3&; 필인은 스네어+플로어탐 동시 치기 4번 뒤 4박 스네어 16분음표 넷.",
    "dur": 282
  },
  {
    "id": "qgCraedAoE8",
    "title": "Drowning",
    "artist": "WOODZ",
    "genre": "팝·록",
    "url": "https://youtu.be/qgCraedAoE8",
    "added_date": "2026-12-30",
    "rhythm_key": "beat8_sync",
    "bpm_est": 111,
    "tip": "록 발라드 8비트 — 하이햇 8분음표 위 킥 1·3&, 스네어 2·4박에 왼손 16분음표 고스트 노트를 약하게; 반복되는 후렴 리듬을 흔들림 없이, 후반부 오른발 8분음표를 일정하게.",
    "dur": 250
  },
  {
    "id": "f3gSg3PkScA",
    "title": "BIRDS OF A FEATHER",
    "artist": "Billie Eilish",
    "genre": "팝·록",
    "url": "https://youtu.be/f3gSg3PkScA",
    "added_date": "2026-12-30",
    "rhythm_key": "beat8_sync",
    "bpm_est": 105,
    "tip": "양손 하이햇 그루브 — 16분음표 하이햇의 엇박 악센트를 살리고 싱코페이션 킥을 정확히; 후렴 앞 필인 두 곳을 먼저 떼어 연습하세요.",
    "dur": 226
  },
  {
    "id": "wpx_MYK4AYU",
    "title": "Lose Control(Live)",
    "artist": "Teddy Swims",
    "genre": "팝·록",
    "url": "https://youtu.be/wpx_MYK4AYU",
    "added_date": "2026-12-30",
    "rhythm_key": "slowrock",
    "bpm_est": 80,
    "tip": "6/8 소울 발라드 라이브 완곡 — 도입은 하이햇과 킥만 가볍게, 후렴에서 크래시로 넓게; 후반 필인의 셋잇단 탐 이동을 미리 연습하세요.",
    "dur": 241
  },
  {
    "id": "w_lkohE05E0",
    "title": "Die With A Smile",
    "artist": "Lady GaGa,Bruno Mars",
    "genre": "팝·록",
    "url": "https://youtu.be/w_lkohE05E0",
    "added_date": "2026-12-30",
    "rhythm_key": "slowrock",
    "bpm_est": 79,
    "tip": "6/8 스윙 발라드 — 셋잇단 하이햇을 고르게 굴리고 2·4박 스네어와 고스트 노트를 부드럽게; 후렴에서 크래시·오픈 하이햇으로 넓게 터뜨리세요.",
    "dur": 249
  },
  {
    "id": "qVP3MUKVcoc",
    "title": "APT.",
    "artist": "ROSÉ & Bruno Mars",
    "genre": "팝·록",
    "url": "https://youtu.be/qVP3MUKVcoc",
    "added_date": "2026-12-30",
    "rhythm_key": "beat8_sync",
    "bpm_est": 149,
    "tip": "빠른 팝록 8비트 — 16분음표 하이햇 위 킥 &2·&3, 스네어 2·4박(가끔 &2); 149에서 팔이 굳지 않게 75% 속도부터 올리세요.",
    "dur": 177
  },
  {
    "id": "ImipZjkK9EA",
    "title": "불꽃처럼",
    "artist": "이선희",
    "genre": "가요",
    "url": "https://youtu.be/ImipZjkK9EA",
    "added_date": "2026-12-30",
    "rhythm_key": "ballad16",
    "bpm_est": 72,
    "tip": "1989년 발라드 — 하이햇 16분음표를 얇게 깔고 1·3&박 킥·2·4박 스네어로 차분하게; 후렴의 감정 고조는 셈여림으로만 표현하고 템포는 그대로.",
    "dur": 224
  }
,
  {
    "id": "nBoZmSfMIt4",
    "title": "슬퍼하지마",
    "artist": "여정인",
    "genre": "가요",
    "url": "https://youtu.be/nBoZmSfMIt4",
    "added_date": "2026-12-31",
    "rhythm_key": "trot",
    "bpm_est": 132,
    "tip": "불후의 명곡 트로트 8비트 — 하이햇 8분음표 위 킥 1·2&·3, 스네어 2·4박; 132에서 8마디씩 끊어 반복하고 둘째 마디 끝 스네어 16분음표로 다음 마디를 부르세요.",
    "dur": 264
  },
  {
    "id": "MkTJOXHPR5E",
    "title": "Wonderful Tonight",
    "artist": "Eric Clapton",
    "genre": "팝·록",
    "url": "https://youtu.be/MkTJOXHPR5E",
    "added_date": "2026-12-31",
    "rhythm_key": "beat8",
    "bpm_est": 96,
    "tip": "4/4 소프트록 발라드 — 하이햇 8분음표를 가볍게, 스네어 2·4박은 여리게, 킥은 최소로; 96에서 한 마디 그루브가 곡의 대부분이라 그 한 마디를 먼저 굳히세요.",
    "dur": 238
  },
  {
    "id": "BRwNSwry-yQ",
    "title": "첨밀밀,甜蜜蜜",
    "artist": "등려군",
    "genre": "가요",
    "url": "https://youtu.be/BRwNSwry-yQ",
    "added_date": "2026-12-31",
    "rhythm_key": "bossa",
    "bpm_est": 128,
    "tip": "가벼운 라틴(보사노바) 풍 — 크로스스틱 3-2 클라베를 여리게, 하이햇 8분음표와 킥 1·2&·3·4&; 128에서 평소의 절반 힘으로 부드럽게 굴리세요.",
    "dur": 223
  },
  {
    "id": "asInwK-VLXA",
    "title": "Karma Chameleon",
    "artist": "Culture Club",
    "genre": "팝·록",
    "url": "https://youtu.be/asInwK-VLXA",
    "added_date": "2026-12-31",
    "rhythm_key": "beat8",
    "bpm_est": 92,
    "tip": "80년대 팝 8비트 — 하이햇 8분음표를 고르게, 스네어 2·4박(손뼉 느낌), 킥 1·3박; 구간 끝 'come and go' 뒤의 드럼 필인과 멈춤을 미리 세어 두세요.",
    "dur": 244
  },
  {
    "id": "54e66Q5w2J8",
    "title": "옛 시인의 노래",
    "artist": "한경애",
    "genre": "가요",
    "url": "https://youtu.be/54e66Q5w2J8",
    "added_date": "2026-12-31",
    "rhythm_key": "ballad16",
    "bpm_est": 76,
    "tip": "1992년 발라드 — 하이햇 16분음표를 얇게 깔고 1·3&박 킥·2·4박 스네어; 76에서 후렴의 셈여림만 올리고 템포는 그대로.",
    "dur": 252
  },
  {
    "id": "dstygM7S4Cs",
    "title": "남남",
    "artist": "최성수",
    "genre": "가요",
    "url": "https://youtu.be/dstygM7S4Cs",
    "added_date": "2026-12-31",
    "rhythm_key": "slowrock",
    "bpm_est": 69,
    "tip": "1987년 12/8 발라드 — 셋잇단 하이햇을 물결처럼 고르게, 2·4박 스네어와 1·3박 킥; 69(점4분음표 기준)에서 셋잇단이 흔들리지 않게 메트로놈으로 먼저 익히세요.",
    "dur": 254
  },
  {
    "id": "fghN9OPEePA",
    "title": "눈이 내리네",
    "artist": "이선희",
    "genre": "가요",
    "url": "https://youtu.be/fghN9OPEePA",
    "added_date": "2026-12-31",
    "rhythm_key": "ballad16",
    "bpm_est": 80,
    "tip": "1988년 겨울 발라드 — 하이햇 16분음표를 가늘게 깔고 1·3&박 킥, 2·4박 스네어; 80 추정 템포에서 원곡의 잔잔한 흐름을 유지하세요.",
    "dur": 221
  },
  {
    "id": "PoOkCwgE8OE",
    "title": "I Want It That Way",
    "artist": "Backstreet Boys",
    "genre": "팝·록",
    "url": "https://youtu.be/PoOkCwgE8OE",
    "added_date": "2026-12-31",
    "rhythm_key": "beat8_sync",
    "bpm_est": 99,
    "tip": "1999년 팝 8비트 — 하이햇 8분음표 위 킥 1·2&·3&, 스네어 2·4박; 99에서 3&박 킥을 놓치지 말고 마지막 마디 스네어→탐 16분음표 필인을 60에서 먼저 연습하세요.",
    "dur": 214
  },
  {
    "id": "iFIpxEOMJxQ",
    "title": "How Can I Tell Her",
    "artist": "Lobo",
    "genre": "팝·록",
    "url": "https://youtu.be/iFIpxEOMJxQ",
    "added_date": "2026-12-31",
    "rhythm_key": "beat8",
    "bpm_est": 82,
    "tip": "1970년대 소프트록 — 하이햇 8분음표를 가볍게, 킥 1·3박과 스네어 2·4박; 82에서 여리게 치고 후렴에서만 조금 키우세요.",
    "dur": 271
  },
  {
    "id": "FqM0ha9TJTI",
    "title": "My Love",
    "artist": "Westlife",
    "genre": "팝·록",
    "url": "https://youtu.be/FqM0ha9TJTI",
    "added_date": "2026-12-31",
    "rhythm_key": "ballad16",
    "bpm_est": 72,
    "tip": "2000년 팝 발라드 — 하이햇 16분음표를 얇게 깔고 1박·3&박 킥, 2·4박 스네어; 72에서 느린 템포에 손이 앞서지 않게, 후렴 진입 크래시를 미리 준비하세요.",
    "dur": 248
  }
];
