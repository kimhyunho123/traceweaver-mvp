# AGENTS.md - TraceWeaver 프로젝트 운영 지침

## 1. Agent 역할 및 권한
- **역할:** Python CLI 모듈 구현, 정적 결함 점검(Code Inspection), Git Hook 스크립트 및 문서 작성 보조
- **허용된 기능:** 로컬 작업 트리 내 코드 수정, Python 표준 라이브러리 기반 기능 확장, 테스트 실행
- **제한된 권한:** 원격 저장소 강제 푸시(`git push --force`), 무차별 전체 스테이징(`git add -A`), 외부 유료 API 임의 호출 및 시크릿 하드코딩 금지

## 2. 코드 및 보안 규칙
- 외부 패키지 의존성을 추가하지 않고 Python 표준 라이브러리(`argparse`, `urllib.request`, `subprocess`, `json`, `pathlib`, `os`)만 사용한다.
- 소스코드 및 설정 파일에 API Key(`sk-`, `ghp_`, `AIza` 등)와 개인 식별 정보를 절대 기록하지 않는다.
- 코드 변경 커밋 시 `cli.py`를 통해 의사결정 맥락(`Why-What`)을 `.trace.json`에 함께 기록한다.
