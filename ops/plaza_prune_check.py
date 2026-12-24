#!/usr/bin/env python3
"""deploy/prune-old.sh 판정: 가짜 docker 와 임시 HOME 으로 돌려 무엇이 남고 지워지는지 본다. 진짜 docker·서버는 안 건드린다.
  python3 ops/plaza_prune_check.py [prune-old.sh 경로]      실패가 있으면 exit 1 (ops/precheck.sh 가 부른다)
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "deploy" / "prune-old.sh"
FAKE = """#!/bin/sh
echo "$*" >> "$FAKE_DIR/calls"
case "$1" in
  inspect) [ -s "$FAKE_DIR/running" ] || exit 1; cat "$FAKE_DIR/running";;
  images) [ "$2" = plaza-web ] && [ ! -f "$FAKE_DIR/images_fail" ] || exit 9; cat "$FAKE_DIR/tags";;
  rmi) [ "$#" = 2 ] || exit 9; ! grep -qx "$2" "$FAKE_DIR/busy" ;;
  builder) [ ! -f "$FAKE_DIR/cache_fail" ];;
  *) exit 9;;
esac
"""
REVS = [f"{i:07x}" for i in range(0xa000001, 0xa000009)]      # 올린 순서 여덟 판
fails = []


def check(name, ok, detail=""):
    print(("PASS" if ok else "FAIL"), name, "" if ok else detail)
    if not ok:
        fails.append(name)


def run(deployed=REVS, running=None, env=None, current=None, tags=None, busy=(), cache_fail=False,
        images_fail=False, env_text=None, prev=None, stuck=None, no_path=()):
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        fake, plaza = t / "fake", t / "plaza"
        fake.mkdir()
        (plaza / "releases").mkdir(parents=True)
        (fake / "docker").write_text(FAKE)
        (fake / "docker").chmod(0o755)
        running = REVS[-1] if running is None else running
        (fake / "running").write_text(f"plaza-web:{running}\n" if running else "")
        (fake / "tags").write_text("\n".join(tags or [*REVS, "keepme", "<none>"]) + "\n")
        (fake / "busy").write_text("".join(f"plaza-web:{b}\n" for b in busy))
        if cache_fail:
            (fake / "cache_fail").touch()
        if images_fail:
            (fake / "images_fail").touch()
        for cmd in no_path:                                     # 그 명령이 못 뜨는 경우
            (fake / cmd).write_text("#!/bin/sh\nexit 127\n")
            (fake / cmd).chmod(0o755)
        if deployed is not None:
            (plaza / "DEPLOYED").write_text("".join(f"2026-01-01T00:00:00+0900 {r} abc\n" for r in deployed))
        (plaza / ".env").write_text(env_text if env_text is not None else f"PLAZA_RELEASE={env or running}\n")
        if prev:
            (plaza / ".env.prev").write_text(f"PLAZA_RELEASE={prev}\n")
        for r in [*REVS, "notes"]:
            (plaza / "releases" / r).mkdir()
            (plaza / "releases" / r / "f").write_text("x")
        (plaza / "current").symlink_to(f"releases/{current or running}")
        for d in ("backups", "secret", "config"):
            (plaza / d).mkdir()
            (plaza / d / "f").write_text("x")
        (t / "outside").mkdir()
        (t / "outside" / "f").write_text("x")
        (plaza / "releases" / "bbbbbbb").symlink_to(t / "outside")
        if stuck:
            (plaza / "releases" / stuck).chmod(0o500)           # 안의 파일을 못 지워 rm 이 실패한다
        p = subprocess.run(["sh", str(SCRIPT)], capture_output=True, text=True,
                           env={"HOME": str(t), "FAKE_DIR": str(fake), "PATH": f"{fake}:/usr/bin:/bin"})
        if stuck and (plaza / "releases" / stuck).exists():
            (plaza / "releases" / stuck).chmod(0o700)
        calls = (fake / "calls").read_text().splitlines() if (fake / "calls").exists() else []
        safe = all((plaza / d / "f").exists() for d in ("backups", "secret", "config")) and (t / "outside" / "f").exists()
        return {"rc": p.returncode, "out": p.stdout + p.stderr, "calls": calls, "safe": safe,
                "rmi": sorted(c.split(":")[1] for c in calls if c.startswith("rmi ")),
                "left": sorted(d.name for d in (plaza / "releases").iterdir())}


KEPT = ["bbbbbbb", "notes"]                                    # 판이 아닌 폴더·링크는 늘 남는다
r = run()
check("최근 5개만 남긴다", r["rc"] == 0 and r["rmi"] == REVS[:3] and r["left"] == sorted(REVS[3:] + KEPT), r)
check("판이 아닌 태그·폴더·링크 밖·백업·비밀은 그대로", r["safe"] and "keepme" not in r["rmi"], r)
check("빌드 캐시는 1GB 를 남기고 줄인다", "builder prune -af --keep-storage 1GB" in r["calls"], r)
check("강제로 지우지 않는다", not any("-f" in c.split() for c in r["calls"] if c.startswith("rmi")), r)

r = run(deployed=[*REVS, REVS[0], REVS[7], REVS[7]])           # 옛 판을 다시 올린 기록과 겹친 줄
check("올린 순서로 세고 겹친 판은 한 번", r["rmi"] == REVS[1:4], r)

r = run(running=REVS[0], env=REVS[1], current=REVS[2])         # .env 만 고쳐 되돌린 상태(DEPLOYED 에 안 남음)
check("도는 판·.env 판·current 판은 오래돼도 남긴다", r["rmi"] == [] and r["rc"] == 0, r)

r = run(busy=[REVS[1]])
check("하나를 못 지워도 나머지는 지우고 실패로 알린다",
      r["rc"] == 1 and r["rmi"] == REVS[:3] and r["left"] == sorted(REVS[3:] + KEPT) and "알림" in r["out"], r)
r = run(stuck=REVS[1])
check("폴더를 못 지운 것도 알리고 계속한다",
      r["rc"] == 1 and "releases/" + REVS[1] in r["out"] and r["left"] == sorted([REVS[1], *REVS[3:], *KEPT]), r)
r = run(images_fail=True)
check("이미지 목록을 못 읽으면 이미지는 안 건드리고 알린다", r["rc"] == 1 and not r["rmi"] and "이미지 목록" in r["out"], r)
r = run(cache_fail=True)
check("캐시 정리 실패를 알린다", r["rc"] == 1 and "빌드 캐시" in r["out"], r)

for name, kw in {"도는 판을 모르면": {"running": ""}, "DEPLOYED 가 없으면": {"deployed": None},
                 "DEPLOYED 가 비면": {"deployed": []}}.items():
    if kw.get("running") == "":
        kw = {**kw, "env": REVS[-1], "current": REVS[-1]}
    r = run(**kw)
    check(f"{name} 아무것도 안 지운다",
          r["rc"] == 1 and not r["rmi"] and r["left"] == sorted(REVS + KEPT)
          and not any(c.startswith("builder") for c in r["calls"]), r)

def untouched(r):
    return r["rc"] == 1 and not r["rmi"] and r["left"] == sorted(REVS + KEPT)


r = run(env_text=f"PLAZA_RELEASE='{REVS[0]}'\r\n# it's old\n")
check(".env 의 따옴표·주석이 있어도 그 판을 남긴다", r["rmi"] == REVS[1:3] and r["rc"] == 0, r)
r = run(env_text="PLAZA_RELEASE=v1.2 beta\n")
check(".env 의 판을 못 읽으면 아무것도 안 지운다", untouched(r), r)
r = run(prev=REVS[1])
check(".env.prev 의 판(바로 앞에 돌던 판)을 남긴다", r["rmi"] == [REVS[0], REVS[2]], r)
r = run(deployed=[*REVS, "abc", "abcd12"])
check("판이 아닌 짧은 글자는 5개에 안 든다", r["rmi"] == REVS[:3], r)
for cmd in ("awk", "grep", "xargs", "sed", "tail", "tr", "readlink"):
    r = run(no_path=(cmd,))
    check(f"{cmd} 가 못 떠도 최근 5개는 안 지운다", not set(r["rmi"]) & set(REVS[3:]) and set(REVS[3:]) <= set(r["left"]), r)
OK_CALLS = ("inspect ", "images plaza-web ", "rmi plaza-web:", "builder prune -af --keep-storage 1GB")
check("도커에는 정해 둔 네 가지만 시킨다", all(c.startswith(OK_CALLS) for c in run()["calls"]))

up = (ROOT / "deploy" / "vm-up.sh").read_text(encoding="utf-8")
call = 'sh "$R/deploy/prune-old.sh" || echo '
check("vm-up.sh 는 DEPLOYED 를 적은 뒤에 부르고 실패를 삼킨다", call in up and up.index(">> DEPLOYED") < up.index(call))
print(f"판정 {'실패 ' + str(len(fails)) if fails else '전부 통과'}")
sys.exit(1 if fails else 0)
