import argparse
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys


def get_changed_files(trace_name: str) -> list[str]:
    """현재 Git 작업 트리의 변경된 파일 경로 목록을 반환한다 (메타데이터 파일 제외)."""
    res = subprocess.run(
        ["git", "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=True,
    )
    files = []
    for line in res.stdout.splitlines():
        if line.strip():
            path_str = line[3:].strip()
            if path_str != trace_name:
                files.append(path_str)
    return files


def create_trace_json(why: str, what: str, trace_path: Path) -> dict:
    """Why-What 의사결정 맥락과 변경 파일 목록을 .trace.json으로 저장한다."""
    record = {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "why": why,
        "what": what,
        "changed_files": get_changed_files(trace_path.name),
    }
    trace_path.write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return record


def commit_transaction(what: str, trace_path: Path) -> None:
    """추적 중인 변경 코드 파일과 .trace.json만 선택적으로 단일 Git 커밋에 묶는다."""
    subprocess.run(["git", "add", "-u"], check=True, capture_output=True, text=True)
    subprocess.run(
        ["git", "add", str(trace_path)], check=True, capture_output=True, text=True
    )
    subject = " ".join(what.split())[:60]
    subprocess.run(
        ["git", "commit", "-m", f"feat(trace): {subject}"],
        check=True,
        capture_output=True,
        text=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="TraceWeaver CLI MVP")
    parser.add_argument("--why", required=True, help="의사결정 배경 및 이유")
    parser.add_argument("--what", required=True, help="수행한 작업 내용")
    parser.add_argument(
        "--trace-file",
        type=Path,
        default=Path(".trace.json"),
        help="메타데이터 출력 파일 경로 (기본값: .trace.json)",
    )
    parser.add_argument(
        "--commit",
        action="store_true",
        help="변경 파일과 .trace.json을 단일 Git 커밋으로 저장",
    )
    args = parser.parse_args()

    why_clean = args.why.strip()
    what_clean = args.what.strip()
    if not why_clean or not what_clean:
        print("[오류] --why 및 --what 인자는 공백일 수 없습니다.", file=sys.stderr)
        return 1

    try:
        create_trace_json(why_clean, what_clean, args.trace_file)
        print(f"[성공] '{args.trace_file}' 메타데이터 생성 완료")
        if args.commit:
            commit_transaction(what_clean, args.trace_file)
            print("[성공] 변경 코드 및 .trace.json 동시 Git 커밋 완료")
    except subprocess.CalledProcessError as e:
        print(f"[Git 오류] 명령 실행 실패: {e.stderr or e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"[시스템 오류] 파일 입출력 또는 실행 실패: {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
