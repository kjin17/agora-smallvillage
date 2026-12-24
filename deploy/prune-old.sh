#!/bin/sh
# 서버에서 돈다: deploy/vm-up.sh 가 새 판이 healthy 인 것을 확인하고 DEPLOYED 에 적은 뒤 부른다. 손으로 불러도 된다.
#   sh ~/plaza/current/deploy/prune-old.sh
# 하는 일: 최근에 올린 판 5개만 남기고 옛 plaza-web 이미지와 ~/plaza/releases/<판> 을 지우고, 도커 빌드 캐시를 1GB 까지 줄인다.
# 남길 판은 DEPLOYED(실제로 올라간 순서)로 고른다. 지금 도는 판·.env 와 .env.prev 의 판·current 가 가리키는 판은 순서와 상관없이 남긴다.
# DB·백업·설정·비밀과 plaza-web 이 아닌 이미지는 건드리지 않는다. 빌드 캐시만 도커 전체 것이다(지워도 다음 빌드가 다시 만든다).
# 남길 판을 확실히 못 정하면 아무것도 안 지운다. 하나를 못 지우면 알리고 나머지를 계속한 뒤 exit 1.
set -u
KEEP_N=5
CACHE=1GB
P=$HOME/plaza
cd "$P" || exit 1
is_rev() { printf '%s\n' "$1" | grep -Eq '^[0-9a-f]{7,40}$'; }

RUN=$(docker inspect -f '{{.Config.Image}}' plaza_web 2>/dev/null) || RUN=
case "$RUN" in plaza-web:*) RUN=${RUN#plaza-web:};; *) RUN=;; esac
is_rev "$RUN" || { echo "정리 안 함: plaza_web 이 도는 판을 못 읽음"; exit 1; }
# 뒤에서부터 겹치지 않게 5개
RECENT=$(awk '{r[NR]=$2} END {for (i=NR; i>0 && n<'$KEEP_N'; i--) if (length(r[i]) >= 7 && r[i] ~ /^[0-9a-f]+$/ && !(r[i] in s)) {s[r[i]]=1; n++; print r[i]}}' DEPLOYED 2>/dev/null)
[ -n "$RECENT" ] || { echo "정리 안 함: DEPLOYED 에 판이 없음"; exit 1; }
env_rev() { sed -n 's/^PLAZA_RELEASE=//p' "$1" 2>/dev/null | tail -n 1 | tr -d "\"' \r"; }
ENVREV=$(env_rev .env); PREV=$(env_rev .env.prev)
CUR=$(readlink current 2>/dev/null); CUR=${CUR##*/}
KEEP=" "
for r in $RECENT "$RUN" "$ENVREV" "$PREV" "$CUR"; do
  [ -n "$r" ] || continue
  is_rev "$r" || { echo "정리 안 함: 남길 판을 못 읽음 ($r)"; exit 1; }
  case "$KEEP" in *" $r "*) ;; *) KEEP="$KEEP$r ";; esac
done
kept() { case "$KEEP" in *" $1 "*) return 0;; esac; return 1; }

bad=0; ni=0; nd=0
tags=$(docker images plaza-web --format '{{.Tag}}') || { echo "알림: 이미지 목록을 못 읽음"; tags=; bad=1; }
for t in $tags; do
  if ! is_rev "$t" || kept "$t"; then continue; fi
  # -f 를 안 쓴다: 컨테이너가 쥔 이미지는 도커가 거절한다
  if docker rmi "plaza-web:$t" >/dev/null; then ni=$((ni+1)); else echo "알림: 이미지 plaza-web:$t 못 지움"; bad=1; fi
done
for d in releases/*; do
  r=${d#releases/}
  if [ -L "$d" ] || [ ! -d "$d" ] || ! is_rev "$r" || kept "$r"; then continue; fi
  if rm -rf -- "$d"; then nd=$((nd+1)); else echo "알림: $d 못 지움"; bad=1; fi
done
docker builder prune -af --keep-storage "$CACHE" >/dev/null || { echo "알림: 빌드 캐시 정리 실패"; bad=1; }
echo "정리: 이미지 $ni·릴리스 폴더 $nd 지움, 남긴 판:$KEEP"
exit $bad
