# TraceWeaver CLI

개발자와 LLM 코딩 에이전트 협업 과정에서 발생하는 의사결정 맥락(`Why-What`)을 표준 Python 라이브러리와 로컬 API를 활용해 자동 추출하고, Git에 구조화된 메타데이터(`.trace.json`)로 기록하는 경량 CLI 오케스트레이션 도구입니다.

## 1. Why - What - How
- **Why (배경):** Git 커밋 메시지에는 코드 변경 결과(`What`)만 남고 수정 배경(`Why`)이 유실되어 후속 유지보수와 AI 컨텍스트 복원이 어렵습니다.
- **What (기능):** `--auto` 실행 시 `git diff`를 분석하여 로컬 LLM API로 `Why-What` 맥락을 자동 추출하고, 변경 코드와 `.trace.json`을 단일 Git 커밋으로 결합하며 `--history`로 이력을 조회합니다.
- **How (구현):** 복잡한 IDE 익스텐션이나 외부 패키지 없이 Python 표준 라이브러리(`argparse`, `urllib.request`, `subprocess`, `json`)만으로 구현했습니다. 로컬 API 서버(`LOCAL_LLM_URL`)가 미실행 중인 환경에서도 동작하도록 `git diff` 기반 폴백 추출을 지원합니다.

## 2. 설치 및 실행 방법
별도 패키지 설치 없이 Python 3.10 이상 환경에서 저장소를 클론한 뒤 즉시 실행할 수 있습니다.

```bash
git clone https://github.com/kimhyunho123/traceweaver-mvp.git
cd traceweaver-mvp
git config core.hooksPath .githooks

# 1) 로컬 API 및 git diff 기반 의사결정 맥락 자동 추출 + 동시 커밋
python3 cli.py --auto --commit

# 2) 수동 맥락 지정 및 동시 커밋
python3 cli.py --why "의사결정 이유" --what "수행한 작업 내용" --commit

# 3) 누적된 트레이스 이력 조회
python3 cli.py --history
```

## 3. 실행 화면
![TraceWeaver CLI 실행 및 이력 조회 화면](docs/demo.png)

## 4. Agent / Harness 설정
프로젝트 품질 및 보안 유지를 위해 아래 지침과 Git Hook을 실제 개발 워크플로우에 적용하고 있습니다.
- **`AGENTS.md`:** AI 에이전트의 역할, 허용 권한, 표준 라이브러리 우선 원칙 및 API Key 하드코딩 금지 지침 정의
- **`.githooks/pre-commit`:** 커밋 직전 스테이징 영역의 API Key 패턴 유출을 자동 차단하고 `.trace.json`의 JSON 문법 무결성을 검증하는 Git Pre-commit Hook
