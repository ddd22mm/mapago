# 마파고

일본식 4인 리치 마작에서 AI 세 명과 대국하고, 코칭과 복기로 판단을 학습하는 로컬 프로젝트입니다.

현재는 **사용자 동1국 대국 화면, 4봇 자동 대국·기록 재생, 규칙 기반 정책, 패보 모방 모델의 학습·비교 도구**를 구현했습니다. 실제 브라우저 조작 검증과 AI 품질 개선은 남아 있습니다. 실력별 난이도·실시간 코치·추천 비교 복기·레이팅은 아직 구현하지 않았습니다.

## 대국 화면 실행

### Windows 더블클릭 실행

Docker Desktop 설치 후 프로젝트 폴더의 **`마파고.cmd`를 더블클릭**합니다.
Docker Desktop이 꺼져 있으면 자동 실행하고, 서버 준비가 끝나면 기본 브라우저를 엽니다.
첫 실행은 이미지 다운로드·빌드로 시간이 걸립니다. 이후에는 기존 이미지를 사용하며,
이미 실행 중인 대국은 재시작하지 않습니다. 시작 창을 닫아도 서버는 계속 실행됩니다.

- **`마파고 종료.cmd`**: 마파고 서비스만 중지합니다. 진행 중인 대국은 사라집니다.
- **`마파고 업데이트.cmd`**: 현재 프로젝트 소스로 이미지를 다시 빌드하고 화면을 엽니다.
  소스 다운로드는 하지 않습니다. 업데이트 시 진행 중인 대국은 사라질 수 있습니다.
- 오류가 나면 창에 안내가 남습니다. Docker 최초 동의·WSL 설치·가상화 설정은 Docker Desktop에서 완료해야 합니다.
- 실행 파일 세 개와 `scripts/`는 프로젝트 안에 둡니다. 바탕화면에서는 `마파고.cmd`의 바로가기를 만드세요.

포트 충돌 시 PowerShell에서 아래처럼 실행합니다. 이후 시작에도 같은 포트를 지정하세요.
종료 파일은 포트와 관계없이 이 프로젝트의 마파고 서비스를 중지합니다.

```powershell
.\scripts\mapago.ps1 -Port 8766
```

PowerShell 정책으로 차단되면 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\mapago.ps1 -Port 8766`을 사용합니다.
더블클릭 실행 파일도 이 프로세스에만 같은 옵션을 사용하며 시스템 실행 정책은 변경하지 않습니다.

### 수동 실행 · Windows/Linux

Docker Desktop을 실행한 뒤 저장소에서 다음 명령을 실행합니다.

```powershell
docker compose up --build -d
```

브라우저에서 **http://127.0.0.1:8765**를 열고 「대국 시작」을 누릅니다. Windows에서는 WSL 2와 하드웨어 가상화가 필요합니다. 종료는 `docker compose down`, 로그 확인은 `docker compose logs -f`입니다. 포트가 사용 중이면 PowerShell에서 `$env:MAPAGO_PORT=8766`을 지정하고 같은 명령으로 실행한 뒤 접속 포트도 바꾸세요.

- 사용자 1명은 동가·친으로 시작하고 AI 세 명과 한 국을 진행합니다.
- 기본 규칙은 작혼이며 천봉 프리셋도 선택할 수 있습니다. 화면 기본 상대는 규칙 기반 봇입니다.
- 손패를 선택하고 「타패」를 누릅니다. 가능한 치·퐁·깡·리치·론·쯔모·패스 등이 표시됩니다.
- AI는 차례마다 약 2.5초 후 행동합니다. 현재 좌석과 마지막 버림패를 강조하며, 호출 선택이 필요하면 멈춥니다.
- 버림패 아래 점은 쯔모기리, 파란 선은 테다시입니다. 타패 종류는 행동 기록과 패 툴팁에서도 확인할 수 있습니다.
- `←` / `→`로 패 선택, `D`로 타패, `Esc`로 패스할 수 있습니다.
- 한 국 종료 후 「내 기록 저장」으로 자기 좌석의 JSON 복기를 받습니다.
- 새로고침하면 현재 세션을 불러옵니다. 대국은 메모리에 있어 서버를 재시작하면 사라집니다.

호스트에는 로컬 주소로만 포트를 공개합니다. 계정·멀티플레이·외부 배포는 현재 범위 밖입니다. API와 기록 재생은 자동 검증했지만, 실제 브라우저의 화면 배치·조작·다운로드·단축키를 끝까지 확인한 상태는 아닙니다.

## 구현 상태와 개발 계획

현재 상태와 향후 계획은 [Notion 마파고](https://app.notion.com/p/4050404e433380649cedf2b9f2bf8bc1)에서 관리합니다. 미완성 단계도 계획과 완료 조건을 보존합니다.

| 단계 | 현재 상태 |
| --- | --- |
| [0. 실행 편의](https://app.notion.com/p/4280404e4333813a9238d66bbb912a18) | Windows 더블클릭 실행기 구현, Linux 실행 편의·브라우저 조작 검증은 별도 |
| [1. 엔진 조사·실행](docs/stage-1-engine-review.md) | RiichiEnv 설치, 한 국 실행·고정 시드 재현 검증 |
| [2. 자동 대국·기록 재생](docs/stage-2-auto-match.md) | 한 국·동풍전·반장전, 저장 행동 기반 재생·좌석별 출력 구현 |
| [3. 사용자 대국 UI](docs/stage-3-human-ui.md) | 대국판 중심 UI·AI 순차 진행·쯔모기리 구분, 데스크톱 주요 흐름 검증 |
| [4. AI 정책·모델 테스트](https://app.notion.com/p/4050404e433381228943c8737b792ba4) | 규칙 기반·작혼·천봉·혼합 정책 구현, 품질 개선 중 |
| [5. 난이도 조절 (미완성)](https://app.notion.com/p/4280404e4333817098fbfd833cea4b32) | 프로필별 행동 차이와 대국 성능 검증 예정 |
| [6. 실시간 코치 (미완성)](https://app.notion.com/p/4280404e433381cbb7d4dd9875e9ef90) | 현재 국면의 추천·샹텐·유효패·근거 표시 예정 |
| [7. 복기 시스템 (미완성)](https://app.notion.com/p/4280404e43338178b3e4ec3221f8765c) | 사용자 행동과 당시 정책의 추천을 비교하는 화면 예정 |
| [8. 레이팅·성능 검증 (미완성)](https://app.notion.com/p/4280404e433381608403ec9a27e873d4) | 반복 대국·불확실성에 기반한 상대 실력 측정 예정 |
| [9. 강화학습 도입 판단 (미완성)](https://app.notion.com/p/4280404e4333817f9aacfbcf39f51acd) | 기준선·개선 효과·비용을 검토해 도입 또는 보류 결정 |

4단계는 모델 성능 외에도 호출·오픈 멘츠 평가, 복수 리치 수비, 도라 가치 계산이 남아 있습니다. 엔진의 규칙·점수 경계에 대한 독립 정답 대조도 필요합니다. 강화학습은 MVP 필수가 아니며 React·FastAPI·OpenSkill은 현재 의존성이 아닙니다.

## 네 정책의 100반장 비교

작혼 규칙에서 **규칙 기반·작혼 단독·천봉 단독·혼합이 매 판 같은 테이블**에 참가했습니다. 새 시드 25개에서 좌석을 네 번씩 순환해 총 100반장·980국을 진행했고, 모든 경기의 저장 행동 재생을 검증했습니다. 각 정책은 모든 좌석과 시작 친을 각각 25회 맡았습니다.

| 정책 | 평균 등수 ↓ | 평균 점수 변화 | 화료 / 980국 |
| --- | ---: | ---: | ---: |
| 그냥 · `rule-based-v1` | **1.320** | +25,926 | 363 (37.04%) |
| 작혼 단독 · `mjsoul-imitation-v1` | 2.850 | -9,330 | 36 (3.67%) |
| 천봉 단독 · `tenhou-imitation-v1` | 2.395 | -2,507 | 65 (6.63%) |
| 혼합 · 천봉 80% / 작혼 20% | 3.435 | -14,089 | 47 (4.80%) |

평균 등수는 동점에 해당 순위의 평균을 부여합니다. 점수 변화는 엔진 최종 점수에서 시작 25,000점을 뺀 값입니다. 같은 시드의 네 회전은 상관되며, 상대 정책의 상대적인 자리 순서는 고정됩니다. 이 테이블에서는 규칙 기반이 가장 좋은 성적을 냈으며 모방 모델의 실력 개선이나 혼합의 이점은 확인되지 않았습니다. 레이팅이나 일반적인 실력 순위로 환산하지 않습니다.

작혼·천봉 단독 정책은 사람 타패를 모방한 선형 점수 모델입니다. 혼합은 두 기존 모델 가중치의 선형 결합이며 데이터 비율을 바꿔 재학습한 모델이 아닙니다. 사람 타패 일치율과 대국 실력은 다른 지표입니다. 작혼 학습에는 재생 실패 대국 제외에 따른 표본 편향도 있습니다.

조건·정책/모델/코드 해시·방총 지표·경기별 결과는 [집계 JSON](docs/validation/four-policy-100-hanchan.json)에 있습니다. 기존의 [모방 정책 대 규칙 기반 3명 비교](docs/validation/imitation-policy-mixture-comparison.json)는 상대 구성이 다르므로 현재 결과와 직접 섞지 않습니다.

## 개발과 재현

Python 3.12와 [uv](https://docs.astral.sh/uv/getting-started/installation/)를 사용합니다. 런타임은 `riichienv==0.4.11`, 학습·보조 계산은 별도 `research` 의존성 그룹에 고정합니다.

```powershell
uv sync --locked --group research
uv run --locked --group research python -m unittest discover -s tests -v
```

연구 그룹 없이도 대국 서버를 실행할 수 있습니다. 이 경우 학습 관련 테스트는 건너뛰므로 전체 검증에는 위 명령을 사용합니다. Docker 없이 개발용 서버만 띄우려면 `uv run --locked python -m mapago_tools.server`를 실행합니다.

자동 대국과 재생:

```powershell
uv run --locked python -m mapago_tools.match run --mode hanchan --rule mjsoul --seed 42 --bots rule-based,rule-based,rule-based,rule-based --output artifacts/match-001.internal.json
uv run --locked python -m mapago_tools.match replay artifacts/match-001.internal.json
uv run --locked python -m mapago_tools.match replay artifacts/match-001.internal.json --viewer 0 --output artifacts/match-001.seat0.json
```

재생은 봇을 다시 실행하지 않고 저장 행동의 합법성, 단계별 상태·이벤트, 최종 결과를 확인합니다. 기본 자동 대국 규칙은 작혼, 기본 봇은 `random-legal` 네 명입니다. `--mode kyoku|east|hanchan`, `--rule mjsoul|tenhou`, `--dealer 0..3`을 지원합니다. 출력은 덮어쓰지 않으므로 재실행에는 새 경로를 사용합니다.

100반장 비교 재현에는 공개 저장소에 포함하지 않은 두 체크포인트가 필요합니다. 기본 위치는 `.research/models/mjsoul-imitation-v1.json`, `.research/models/tenhou-imitation-v1.json`이며, 같은 결과를 비교하려면 집계 JSON의 해시와 일치해야 합니다. 이 정책들은 웹 화면의 선택지에는 포함하지 않았습니다.

```powershell
uv run --locked python -m mapago_tools.compare_four_policies --seed-count 25 --first-seed 2026120200 --output artifacts/four-policy-100-hanchan.json
```

학습 도구는 `uv run --locked --group research python -m mapago_tools.train_mjsoul --help`로 확인합니다. 작혼·천봉을 분리해 학습하며 2019~2024 학습, 2025 검증, 2026 보류 테스트를 사용합니다. 원본 TAR는 저장소에 포함하지 않으며 현재 로컬 원본도 정리된 상태입니다. 새로운 학습에는 이용 범위가 확인된 자료를 별도로 준비해야 합니다.

## 기록과 조사

내부 대국 파일에는 시드와 행동이 있어 미공개 패를 재구성할 수 있습니다. `*.internal.json`과 `artifacts/`, 연구용 원본·가중치는 Git에서 제외합니다. 사용자 응답과 좌석별 복기는 상대 손패·미공개 쯔모·시드·패산을 가립니다. 공개 실험 JSON은 자체 벤치마크의 조건과 최종 점수·집계만 담습니다.

- [조사](https://app.notion.com/p/4050404e433381c2b3bbf8cb39103353): 엔진·정책 후보와 라이선스 검토
- [패보 출처·재생 품질](https://app.notion.com/p/4080404e4333811aa8ebfa18b805f2b6): 형식 차이·실패율·원천 권리 한계
- [Mortal 재사용 후보](https://app.notion.com/p/4080404e433381d8bc38ccaa347bd243): 현재 설치·추론·실력 검증을 하지 않은 후속 후보
- [개발 일지](https://app.notion.com/p/4050404e433381c7a116c0fa06ee223d): 과거 작업 이력
- [개발 지침](AGENTS.md): 기여 시 적용하는 정보 경계·검증·보고 원칙

데이터 카드의 `other` 표기와 변환 도구의 코드 라이선스는 원천 패보의 학습·재배포 허가를 대신하지 않습니다. 원본 패보·개인 식별 정보·권리가 확인되지 않은 모델 가중치는 공개하지 않습니다.
