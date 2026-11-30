# TraceWeaver CLI (MVP)

개발자와 LLM 코딩 에이전트 협업 과정에서 발생하는 의사결정 맥락(`Why-What`)을 구조화된 JSON(`.trace.json`)으로 기록하고, 변경된 소스 코드와 단일 Git 트랜잭션으로 동시 커밋하는 Python CLI 도구입니다.

## Milestone 1 구현 범위
1. **Python 표준 CLI (`argparse`):** `--why`, `--what`, `--commit` 인자 처리 및 공백 입력 예외 처리
2. **의사결정 메타데이터 생성 (`.trace.json`):** 타임스탬프, `why`, `what`, 변경된 파일 목록(`changed_files`) 구조화 저장
3. **`subprocess` 기반 Git 동시 커밋:** 추적 중인 코드 변경 사항과 `.trace.json`을 하나의 커밋으로 묶어 기록

## 실행 방법
```bash
python3 cli.py --why "의사결정 이유" --what "수행한 작업 내용" --commit

```
