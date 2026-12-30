# AGENTS.md — Game Project Lightweight Governance
> 1인 인디게임 제작을 위한 역할 경계, 디렉토리 정본, SSOT, 컨텍스트 분할 작업 및 검수 규칙만 정의한다.

## 1. Roles & Tool Allocation
- **Director (Human):** 창작 총괄, `GAME_CHARTER.md` 및 `01_LORE_SSOT/*` 최종 승인, Phase 전환 및 킬스위치 결정, 최종 문장·감정선 검수.
- **Architect (Web Gemini Pro / 고추론 세션):** 세계관 구조화, 역사 모티브 대조, 딜레마 레드팀, 시스템·스키마 설계, 챕터 단위 독립 톤 검수.
- **Worker (Antigravity / 코딩 에이전트):** 승인된 스키마 기반 `03_ENGINE/` 구현, `04_CONTENT/` 반영, `05_TOOLS/` 0토큰 검증 스크립트 실행.
- **Cross-Check Archive (NotebookLM + Google Drive 미러):** 누적된 정본 및 챕터 문서 간 설정 충돌 교차 질의 전용 (정본 직접 수정 불가).
- **창작 주권 규칙 (v2 · 2026-12-29 확정):** AI는 배경·스토리·인물·내면 목소리·대사 초안을 직접 작성·대필하지 않는다. AI의 역할은 사료 검증(출처 명시), 모순 점검, 질문·레드팀 피드백, 확정 내용 정리·구조화로 한정한다.

## 2. Repository Directory Structure (SSOT)
레포지토리 구조 변경 시 본 섹션을 단일 정본으로 함께 갱신한다.

```text
PROJECT_CODENAME/
├── .gitignore                  # 로컬·캐시·환경 파일 제외 규칙
├── AGENTS.md                   # 경량 거버넌스, 디렉토리 구조 정본, 분할 세션·검수 프로토콜
├── GAME_CHARTER.md             # 창작 헌장, Frozen Pillars, 볼륨 상한 & 재미 킬스위치
├── ROADMAP.md                  # Phase 0~3 마일스톤 및 단계별 통과 기준
├── DESIGN_MAP_100.md           # 100문항 참고 설계 지도 및 MVP 결정 로그
├── CURRENT_CONTEXT.md          # 비권위 화이트보드 (새 세션 진입점, 현재 작업·다음 액션)
├── IDEA_INBOX.md               # 미채택 아이디어·문장·사건 메모 격리함
│
├── 01_LORE_SSOT/               # 세계관·서사 단일 정본 (One Fact = One Write Authority)
│   ├── CH1_HISTORICAL_RESEARCH.md   # 챕터 1 압축 사료 조사 (사실·출처·각색 경계 정본)
│   ├── CH1_SYNOPSIS.md              # 챕터 1 시놉시스 1장 (5단계·패턴 2 분기·후일담 정본)
│   ├── CH1_CHARACTERS_AND_VOICES.md # 챕터 1 핵심 인물 3명(+주인공) & 내면 목소리 3종 정본
│   ├── WORLD_BIBLE.md          # [v1 구안 보관] 가상 근대 시대·공간·권력 구조 초안
│   ├── INNER_VOICES.md         # [v1 구안 보관] 내면의 목소리 구 사전
│   ├── CHARACTERS.md           # [v1 구안 보관] 인물 구 설정
│   ├── MOTIF_MAPPING.md        # 실제 역사 사료 vs 가상 세계 변주 대조표 (아카이브 연계)
│   └── ART_AUDIO_GUIDE.md      # Phase 2 이후 화풍·시각 금지선·사운드 톤 정본
│
├── 02_ANCHOR_PACK/             # 웹 Gemini 새 채팅방 주입용 경량 컨텍스트 팩
│   └── SESSION_ANCHOR.md       # 핵심 헌장 + 세계관 1장 요약 + 내면 목소리 말투 압축본
│
├── 03_ENGINE/                  # 게임 코어 로직 (시나리오 텍스트 하드코딩 금지)
│   ├── core/                   # 턴, 거점 자원, 판정, 회차 계승(메아리) 상태 머신
│   └── ui/                     # Phase 1: 최소 텍스트 플레이어 → Phase 2: 비주얼 UI
│
├── 04_CONTENT/                 # 순수 서사·사건 데이터 (JSON/YAML)
│   ├── schema/                 # 사건 카드·선택지·내면 개입·플래그 스키마 정본
│   ├── chapters/               # 챕터별 사건 카드 모듈
│   └── echoes/                 # 시간차 인과 및 회차 계승 이벤트 데이터
│
├── 05_TOOLS/                   # 0토큰 Python 자동화 스크립트
│   ├── drive_sync_map.json     # Drive Project_Context 단방향 동기화 허용 목록
│   └── sync_drive_context.py   # GitHub → Drive 변경분 단방향 동기화 (SHA-256 캐시)
│
└── 06_REVIEWS/                 # 챕터 단위 독립 톤 검수 기록 & 플레이테스트 로그
```

## 3. Sources of Truth (One Fact = One Write Authority)
| 영역 | 단일 정본 (SSOT) | 규칙 |
|---|---|---|
| 창작 원칙·금지선·킬스위치 | `GAME_CHARTER.md` | Director 전용 |
| 작업·검수 거버넌스·디렉토리 구조 | `AGENTS.md` | Director 전용 |
| 세계관·인물·내면 목소리·모티브 | `01_LORE_SSOT/*.md` | 타 문서에 복제 금지, 링크·참조만 허용 |
| 사건 카드·분기 스키마 | `04_CONTENT/schema/*.json` | 엔진·콘텐츠 공통 계약 |
| 참고 설계 지도·결정 로그 | `DESIGN_MAP_100.md` | Director 확정 항목만 LOCKED |
| 현재 진행 상태 | `CURRENT_CONTEXT.md` | 비권위 화이트보드 (세션 종료 시 10줄 이내 갱신) |
| 미채택 아이디어 | `IDEA_INBOX.md` | 정본 오염 방지용 격리 공간 |

## 4. Context-Safe Split Workflow (웹 채팅방 분할 운용 규칙)
웹 채팅방의 장기 대화 컨텍스트 열화를 막기 위해 아래 3단계를 강제한다.

1. **경량 앵커 팩 주입:** 새 웹 채팅방을 열 때 레포 전체를 올리지 않고 `02_ANCHOR_PACK/SESSION_ANCHOR.md` + 현재 작업 대상 파일 1~2개만 첨부한다.
2. **1세션 = 1모듈 원칙:** 세션당 목적을 하나로 제한한다(예: "인물 A 모티브 대조", "1챕터 사건 카드 1~5번 작성", "엔진 판정 로직 수정"). 합의된 산출물은 즉시 레포 파일에 반영하고 세션을 종료한다.
3. **세션 종료 기록:** 작업 완료 후 `CURRENT_CONTEXT.md`에 `[완료 항목 / 수정 파일 / 다음 1개 액션]`만 짧게 남긴다.
4. **Drive 단방향 동기화:** Git 커밋·푸시 성공 직후 `python3 05_TOOLS/sync_drive_context.py`를 실행한다. 실패 시 경고만 보고하고 세이브는 완료 처리한다.
   - **1차 상담용 진행 현황 문서 필수 포함 원칙:** `Project_Context/` 동기화 대상에는 전체 진행 현황 문서(`ROADMAP.md`, `CURRENT_CONTEXT.md`, `DESIGN_MAP_100.md` 및 추후 주요 마일스톤 검증·리뷰 기록 `06_REVIEWS/`)를 필수 포함한다.

## 5. Engineering & Content Invariants (경량 기계적 게이트)
- **엔진–콘텐츠 완전 분리:** `03_ENGINE/` 코드 내부에 대사, 사건 텍스트, 특정 인물 이름을 하드코딩하지 않는다. 모든 서사 데이터는 `04_CONTENT/`에서 로드한다.
- **Silent Masking 금지:** 누락된 카드 ID, 깨진 분기 대상, 미정의 내면 목소리/플래그를 빈 문자열이나 기본값으로 조용히 무시하지 않고 즉시 에러를 발생시킨다.
- **Pre-Edit Confirm (구조 변경 시):** `04_CONTENT/schema/` 변경 또는 3개 이상 코어 모듈 동시 수정 시에는 구현 전 영향 파일과 트레이드오프를 3줄 이내로 보고하고 Director 확인을 받는다.
- **2-Fail Brake (경량화):** 동일 버그·검증 실패가 2회 연속 발생하면 무작정 재패치하지 않고 원인과 대안(단기 수정 vs 구조 변경)을 2줄로 진단해 Director에게 보고한다.

## 6. Validation & Review Separation
기술 검증과 창작/재미 검증을 혼동하지 않는다 (`Code PASS != Fun VALIDATED`).

1. **기계적 무결성 검증 (매 반영 시 · 0토큰 Python):**
   - `05_TOOLS/validate_content.py`로 스키마 위반, 끊긴 선택지 ID, 도달 불가 카드, 오타 난 목소리 태그, 미사용/미정의 플래그를 100% 자동 검사한다.
2. **챕터 단위 독립 톤·인과 검수 (카드 15~20장 단위):**
   - 작성 세션과 분리된 새 채팅방(입력: `SESSION_ANCHOR.md` + 해당 챕터 파일만)에서 1차 검수한다.
   - 검수 관점은 한 번에 섞지 않고 분리한다:
     - Pass 1: 인물·내면 목소리 말투 일관성 및 금지 어조 위반 여부
     - Pass 2: 딜레마 선택지의 팽팽함(정답이 너무 뻔하지 않은지)과 텍스트 호흡
3. **전체 교차 검수 (마일스톤 단위):**
   - 누적 문서 간 설정·복선 충돌은 NotebookLM으로 교차 질의해 추출하고, 최종 수정은 Director가 승인한다.
