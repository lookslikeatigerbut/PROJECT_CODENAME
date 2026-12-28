# ROADMAP — Phase 0~3 마일스톤
> 세부 창작 원칙과 킬스위치는 `GAME_CHARTER.md`, 디렉토리 구조와 작업 규칙은 `AGENTS.md`를 따른다.

## 현재 단계
- **Active Phase:** `Phase 1 — Fun Killswitch 발동 → 설계 재정비 대기 (프로토타입 동결)`

## Phase 0 — Foundation (레포·헌장·최소 세계관)
- [x] 초기 디렉토리 구조 및 `AGENTS.md` / `GAME_CHARTER.md` 세팅
- [x] `01_LORE_SSOT/WORLD_BIBLE.md` — 첫 테스트 챕터 구동용 최소 세계관 1장 확정
- [x] `01_LORE_SSOT/INNER_VOICES.md` — 내면의 목소리 4~6개 성격·말투·대립 축 확정
- [x] `01_LORE_SSOT/CHARACTERS.md` — 첫 테스트 챕터 주인공 위치 및 핵심 인물 2~3명 정의
- [x] `02_ANCHOR_PACK/SESSION_ANCHOR.md` — 웹 세션 주입용 경량 앵커 팩 v1 생성
- **Exit Gate:** 전체 백과사전을 쓰지 않고, Phase 1(3일 생존 파일럿)을 작성할 수 있는 최소 설정만 확정되면 즉시 Phase 1 전환.

## Phase 1 — Text Micro-Pilot (최우선 재미 검증 게이트)
- [x] `04_CONTENT/schema/` — 사건 카드·선택지·내면 개입 스키마 v1 확정
- [x] `03_ENGINE/` — 그래픽·음악 없는 최소 클릭형 텍스트 플레이어 구현
- [x] `05_TOOLS/validate_content.py` — 분기·태그·플래그 0토큰 검증기 구현
- [x] `04_CONTENT/chapters/` — 3일 생존 / 사건 카드 15~20장 / 핵심 딜레마 2개 작성
- [ ] `[보류/재정비 대기]` 챕터 단위 독립 톤 검수(Pass 1/2) 및 직접·소수 플레이테스트(`06_REVIEWS/2026-12-28_phase1_design_reset.md` 판정 완료)
- **선행 게이트 (Design Reset):** Director 레퍼런스·한국적 색채 설계 메모 수령 → `GAME_CHARTER.md`·`ROADMAP.md` 재정비 완료 전까지 프로토타입 수정·추가 제작 동결.
- **Exit Gate (Fun Killswitch):** 플레이어가 선택지 앞에서 실제로 망설이고 내면 목소리의 매력을 체감하는지 확인. 미달 시 코어 루프·호흡 재설계.

## Phase 2 — Core Freeze & Visual / Inheritance
- [ ] 코어 엔진 및 카드 스키마 동결
- [ ] 거점 자원 압박 루프 + 회차 계승(메아리) 시스템 결합
- [ ] `01_LORE_SSOT/ART_AUDIO_GUIDE.md` 확정 및 통일 화풍 파이프라인 검증

## Phase 3 — Vertical Slice & Demo
- [ ] 동결된 엔진 위 챕터·인물·사건 모듈 확장
- [ ] 1회차 완주 가능한 수직 단면(Vertical Slice) 데모 빌드 및 외부 피드백 수집
