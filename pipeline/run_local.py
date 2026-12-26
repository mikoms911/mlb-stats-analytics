"""로컬에서 사이트를 한 번에 띄운다 — 데이터 확인부터 서버 실행까지.

    pipeline/.venv/Scripts/python -I pipeline/run_local.py              # 전부 (처음이면 Savant 수집 약 4분)
    pipeline/.venv/Scripts/python -I pipeline/run_local.py --port 3001  # 다른 포트
    pipeline/.venv/Scripts/python -I pipeline/run_local.py --refresh-savant   # 최신 시즌 Savant 다시 받기
    (Linux·macOS는 .venv/bin/python)

가상환경을 activate 할 필요는 없다 — 가상환경의 python 실행 파일을 직접 부르면 그 환경으로 돈다(하위 단계도
같은 python으로 실행). 저장소 위치는 이 파일 위치로 찾으므로 어느 폴더에서 절대경로로 불러도 된다.

순서
  1. Lahman CSV 확인 — 빠진 파일은 SABR 배포처에서 받는다(fetch_lahman.py)
  2. Savant·Chadwick — data/raw 가 없을 때만 받는다(fetch_external.py)
     Savant 데이터는 MLB 소유다. MLB.com 이용약관은 개인적·비상업적 이용만 허용하고 자동 수집도 금지한다 →
     로컬 열람 전용으로 쓰고 커밋·공개하지 않는다(data/raw, data/derived 는 git 제외)
  3. 파이프라인(run.py) — 검증 실패 시 여기서 멈춘다
  4. npm install — node_modules 가 없거나 package-lock.json 이 더 새로울 때만
  5. next build — 파이프라인 결과(용어집 등 정적 페이지 포함)를 반영하려면 매번 다시 빌드한다
  6. 포트 확인 → next start (Ctrl+C 로 끈다)

포트가 이미 쓰이고 있으면 띄우지 않고 멈춘다. 예전 next-server 가 남아 있으면 새 서버가 뜨지 못하고
**옛 빌드가 계속 응답**하기 때문이다(CLAUDE.md 검증 관례 9). 프로세스를 대신 죽이지는 않고 확인 방법을 알려 준다.
"""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

# 줄 단위로 내보낸다 — 자식 프로세스(npm·파이프라인) 출력과 순서가 섞이거나 파일로 돌릴 때 사라지지 않도록
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

PIPELINE_DIR = Path(__file__).resolve().parent
APP_DIR = PIPELINE_DIR.parent
RAW_SAVANT = APP_DIR / "data" / "raw" / "savant"
VENV_DIR = PIPELINE_DIR / ".venv"
IS_WINDOWS = os.name == "nt"


def step(n: int, title: str) -> float:
    print(f"\n[{n}/6] {title}", flush=True)
    return time.perf_counter()


def done(started: float) -> None:
    print(f"      ({time.perf_counter() - started:.0f}초)", flush=True)


def run_python(script: str, *args: str) -> int:
    # -I(격리) 모드 — 파이프라인의 다른 스크립트와 같은 실행 방식
    return subprocess.call([sys.executable, "-I", str(PIPELINE_DIR / script), *args], cwd=APP_DIR)


def run_npm(*args: str) -> int:
    # Windows의 npm은 npm.cmd 라 cmd 를 거쳐 실행한다
    cmd = ["cmd", "/c", "npm", *args] if IS_WINDOWS else ["npm", *args]
    return subprocess.call(cmd, cwd=APP_DIR)


def port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def port_hint(port: int) -> None:
    print(f"  ✗ {port}번 포트를 이미 다른 프로그램이 쓰고 있습니다.")
    print("    예전에 띄운 사이트 서버(node / next-server)가 남아 있을 가능성이 큽니다. 그대로 두면 옛 빌드가 응답합니다.")
    if IS_WINDOWS:
        print(f"    확인: netstat -ano | findstr :{port}     끄기: taskkill /PID <맨 끝 번호> /F")
    else:
        print(f"    확인: lsof -i :{port}     끄기: kill <PID>")
    print(f"    또는 다른 포트로: --port {port + 1}")


def venv_python() -> Path:
    return VENV_DIR / ("Scripts/python.exe" if IS_WINDOWS else "bin/python")


def duckdb_hint() -> None:
    """duckdb·numpy 를 못 찾았을 때 — 원인과 이 저장소의 절대경로 명령을 그대로 보여 준다."""
    in_venv = sys.prefix != sys.base_prefix
    py, req, me = venv_python(), PIPELINE_DIR / "requirements.txt", Path(__file__).resolve()
    print(f"  ✗ duckdb·numpy 를 찾지 못했습니다. 지금 실행한 python: {sys.executable}")
    if in_venv:
        print("    이 가상환경에 duckdb·numpy가 설치돼 있지 않습니다. 설치:")
        print(f"      {sys.executable} -m pip install -r {req}")
        return
    print("    가상환경이 아니라 시스템 python으로 실행했습니다. -I(격리) 모드는 사용자 설치 패키지")
    print("    (pip가 'Defaulting to user installation'으로 깐 것, AppData\\Roaming\\Python 등)를 보지 않아서")
    print("    깔려 있어도 안 보입니다. 파이프라인 단계도 -I로 돌기 때문에 가상환경으로 실행해야 합니다.")
    if not py.is_file():
        print("    1) 가상환경 만들기(처음 한 번):")
        print(f"      {sys.executable} -m venv {VENV_DIR}")
        print("    2) 패키지 설치(처음 한 번):")
        print(f"      {py} -m pip install -r {req}")
        print("    3) 실행:")
    else:
        print("    가상환경은 이미 있습니다. 이렇게 실행하세요:")
    print(f"      {py} -I {me}")


def npm_install_needed() -> bool:
    marker = APP_DIR / "node_modules" / ".package-lock.json"   # npm이 설치 때 쓰는 파일
    lock = APP_DIR / "package-lock.json"
    return not marker.is_file() or lock.stat().st_mtime > marker.stat().st_mtime


def main() -> int:
    parser = argparse.ArgumentParser(description="로컬에서 사이트를 한 번에 띄운다")
    parser.add_argument("--port", type=int, default=3000)
    parser.add_argument("--refresh-savant", action="store_true", help="최신 시즌 Savant 파일을 다시 받는다")
    parser.add_argument("--no-savant", action="store_true", help="Savant 수집을 건너뛴다(이미 받은 data/raw 는 그대로 쓴다)")
    parser.add_argument("--skip-pipeline", action="store_true", help="파이프라인을 건너뛴다(data/derived 를 그대로 쓴다)")
    parser.add_argument("--no-start", action="store_true", help="빌드까지만 하고 서버는 띄우지 않는다")
    args = parser.parse_args()

    try:
        import duckdb  # noqa: F401
        import numpy  # noqa: F401
    except ImportError:
        duckdb_hint()
        return 1
    if not shutil.which("npm"):
        print("npm 을 찾을 수 없습니다. Node.js(LTS)를 설치하세요: https://nodejs.org/")
        return 1
    # 오래 걸리는 단계 전에 포트부터 본다 — 다 빌드하고 나서 막히지 않도록
    if not args.no_start and port_in_use(args.port):
        port_hint(args.port)
        return 1

    t = step(1, "Lahman CSV 확인")
    if run_python("fetch_lahman.py") != 0:
        print("  Lahman CSV가 갖춰지지 않아 멈춥니다.")
        return 1
    done(t)

    t = step(2, "Savant·Chadwick (외부 데이터)")
    if args.no_savant:
        print("  · 건너뜀 (--no-savant)")
    elif RAW_SAVANT.is_dir() and not args.refresh_savant:
        print("  ✓ 이미 받아 둠 — 다시 받으려면 --refresh-savant")
    else:
        print("  처음 받을 때는 약 4분 걸립니다(요청 사이 2초 쉼).")
        code = run_python("fetch_external.py", *(["--refresh"] if args.refresh_savant else []))
        if code != 0:
            # 일부만 실패해도 파이프라인은 돈다. 매핑 검사가 이상하면 거기서 멈춘다
            print("  ! 일부 파일을 받지 못했습니다. 나중에 다시 실행하면 빠진 파일만 받습니다.")
    done(t)

    t = step(3, "파이프라인 (data/derived 생성 + 검증)")
    if args.skip_pipeline:
        print("  · 건너뜀 (--skip-pipeline)")
    elif run_python("run.py") != 0:
        print("  파이프라인 검증에 실패해 멈춥니다. 위 ✗ 항목을 확인하세요.")
        return 1
    done(t)

    t = step(4, "npm 패키지")
    if npm_install_needed():
        if run_npm("install") != 0:
            print("  npm install 실패")
            return 1
    else:
        print("  ✓ 설치돼 있음")
    done(t)

    t = step(5, "빌드 (next build)")
    if run_npm("run", "build") != 0:
        print("  빌드 실패")
        return 1
    done(t)

    if args.no_start:
        print(f"\n빌드까지 끝났습니다 (--no-start). 띄우려면 {APP_DIR} 에서: npm start")
        return 0

    step(6, "서버 실행")
    if port_in_use(args.port):   # 빌드하는 사이에 누가 포트를 잡았을 수도 있다
        port_hint(args.port)
        return 1
    print(f"\n  ▶ 브라우저에서 http://localhost:{args.port} 를 여세요. 끄려면 Ctrl+C")
    if IS_WINDOWS:
        print("    (끈 뒤에도 node 프로세스가 포트를 잡고 남는 경우가 있습니다. 다음 실행 때 이 스크립트가 알려 줍니다)")
    try:
        return run_npm("start", "--", "-p", str(args.port))
    except KeyboardInterrupt:
        print("\n서버를 껐습니다.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
