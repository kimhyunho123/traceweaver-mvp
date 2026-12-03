import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.error
import urllib.request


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


def get_diff_stat() -> str:
    """변경된 코드의 요약 통계(git diff --stat)를 반환한다."""
    res = subprocess.run(
        ["git", "diff", "--stat"],
        capture_output=True,
        text=True,
        check=True,
    )
    lines = [line.strip() for line in res.stdout.splitlines() if line.strip()]
    return lines[-1] if lines else "No tracked diff"


def get_raw_diff(max_chars: int = 3000) -> str:
    """로컬 LLM 분석을 위해 작업 트리의 코드 변경분(git diff)을 추출한다."""
    unstaged = subprocess.run(
        ["git", "diff"], capture_output=True, text=True, check=True
    ).stdout
    staged = subprocess.run(
        ["git", "diff", "--cached"], capture_output=True, text=True, check=True
    ).stdout
    combined = (staged + "\n" + unstaged).strip()
    return combined[:max_chars] if combined else ""


def extract_context_auto(trace_name: str) -> tuple[str, str, str]:
    """로컬 LLM API(Ollama 호환)를 호출해 git diff에서 Why-What을 자동 추출한다.
    로컬 API 서버가 미실행 중인 환경에서는 diff 기반 규칙 추출로 안전하게 폴백한다.
    """
    diff_text = get_raw_diff()
    changed = get_changed_files(trace_name)
    api_url = os.environ.get("LOCAL_LLM_URL", "http://localhost:11434/api/generate")
    model_name = os.environ.get("LOCAL_LLM_MODEL", "qwen2.5-coder:7b")

    if diff_text:
        prompt = (
            "Analyze the following git diff and extract the engineering decision context. "
            'Respond ONLY in valid JSON with keys "why" and "what" in Korean.\n\n'
            f"Diff:\n{diff_text}"
        )
        payload = json.dumps(
            {"model": model_name, "prompt": prompt, "stream": False, "format": "json"}
        ).encode("utf-8")
        req = urllib.request.Request(
            api_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                parsed = json.loads(body.get("response", "{}"))
                why = str(parsed.get("why", "")).strip()
                what = str(parsed.get("what", "")).strip()
                if why and what:
                    return why, what, f"local-api ({model_name})"
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError):
            pass

    target_str = ", ".join(changed) if changed else "작업 트리 파일"
    fallback_why = f"{target_str}의 변경 사항(git diff) 기반 자동 의사결정 맥락 추출"
    fallback_what = f"{target_str} 코드 수정 및 구조화 메타데이터 기록"
    return fallback_why, fallback_what, "diff-heuristic-fallback"


def load_traces(trace_path: Path) -> list[dict]:
    """기존 .trace.json의 이력 리스트를 불러온다."""
    if not trace_path.exists():
        return []
    try:
        data = json.loads(trace_path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return [data]
    except json.JSONDecodeError:
        return []
    return []


def create_trace_json(why: str, what: str, source: str, trace_path: Path) -> dict:
    """Why-What 의사결정 맥락, 추출 방식, diff 통계를 .trace.json에 누적 저장한다."""
    record = {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "extraction_source": source,
        "why": why,
        "what": what,
        "changed_files": get_changed_files(trace_path.name),
        "diff_stat": get_diff_stat(),
    }
    history = load_traces(trace_path)
    history.append(record)
    trace_path.write_text(
        json.dumps(history, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return record


def print_history(trace_path: Path) -> int:
    """기록된 의사결정 트레이스 이력을 터미널에 출력한다."""
    history = load_traces(trace_path)
    if not history:
        print("[안내] 저장된 트레이스 이력이 없습니다.")
        return 0
    for idx, item in enumerate(history, start=1):
        src = item.get("extraction_source", "manual")
        print(f"[{idx}] {item.get('timestamp')} ({src}) | {item.get('what')}")
        print(f"    Why : {item.get('why')}")
        print(f"    Diff: {item.get('diff_stat', 'N/A')}")
    return 0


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
    parser = argparse.ArgumentParser(description="TraceWeaver CLI")
    parser.add_argument("--why", help="의사결정 배경 및 이유 (수동 입력 시)")
    parser.add_argument("--what", help="수행한 작업 내용 (수동 입력 시)")
    parser.add_argument(
        "--auto",
        action="store_true",
        help="로컬 LLM API 및 git diff를 통해 Why-What 맥락 자동 추출",
    )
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
    parser.add_argument(
        "--history",
        action="store_true",
        help="누적된 트레이스 이력 조회",
    )
    args = parser.parse_args()

    if args.history:
        return print_history(args.trace_file)

    try:
        if args.auto:
            why_clean, what_clean, source = extract_context_auto(args.trace_file.name)
        else:
            why_clean = (args.why or "").strip()
            what_clean = (args.what or "").strip()
            source = "manual-cli"
            if not why_clean or not what_clean:
                print(
                    "[오류] --auto 옵션을 사용하거나 --why 및 --what 인자를 모두 입력해야 합니다.",
                    file=sys.stderr,
                )
                return 1

        create_trace_json(why_clean, what_clean, source, args.trace_file)
        print(f"[성공] '{args.trace_file}' 메타데이터 기록 완료 (방식: {source})")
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
