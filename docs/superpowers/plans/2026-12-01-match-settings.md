# Match Settings Implementation Plan

**Goal:** 1.5초 AI, 동풍전/반장전, 실제 적용되는 사용자 규칙 프리셋.
**Spec:** ../specs/2026-12-01-match-settings-design.md
**Architecture:** 기존 MatchEngine 모드 재사용. GameRule 화이트리스트와 카탈로그,
GameSession 모드/규칙 전달, 브라우저 프리셋 저장 및 설정 폼.

- [x] 테스트: 옵션 검증/엔진 적용/재생, 다국 게임의 점수/친/국 진행 및 라운드별 기록.
- [x] 규칙 카탈로그·설정 검증·엔진/세션/API 연결.
- [x] 동풍전/반장전 설정 UI, 규칙 버튼·저장 프리셋, 1.5초 및 국 진행 UI.
- [x] 전체 테스트·브라우저 확인·독립 검토·Docker/Notion/README 반영.

새 의존성/엔진 포크는 추가하지 않는다. 기존 체크포인트와 기록 형식을 유지한다.

전체 60개 통과(193.099초). 동풍전/반장전 브라우저 최종 결과까지 확인,
기본 프리셋·설정 버튼·저장/재선택·실제 엔진 적용 확인. 독립 검토 차단 결함 없음.
기록: docs/validation/match-settings.json. 엔진 확장 후속 계획은 사용자 요청으로 Notion에 저장.
기존 UI 작업은 18ac6cd로 먼저 커밋했고, 이번 변경도 사용자 요청으로 최종 커밋한다.
