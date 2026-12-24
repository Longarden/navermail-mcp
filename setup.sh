#!/bin/sh
# One-step setup: opens the two Naver pages, saves the app password in the macOS
# keychain, tests the login and registers the server with Claude Code.
D=$(cd "$(dirname "$0")" && pwd)
PY=/usr/bin/python3

if [ -r "$D/address" ] && "$PY" -I "$D/server.py" --check 2>/dev/null; then
  printf '이미 연결돼 있습니다. 비밀번호를 바꾸려면 엔터, 끝내려면 q: '
  read -r R || exit 0
  [ "$R" = q ] && exit 0
fi

echo
echo "브라우저에 네이버 창 두 개를 엽니다. 로그인 화면이 나오면 로그인하세요."
echo
echo "  [창 1] 메일 설정: IMAP/SMTP 사용 > '사용함' > 맨 아래 '저장'"
echo "         (다른 화면이 나오면: 네이버 메일 왼쪽 '환경설정' > POP3/IMAP 설정 > IMAP/SMTP 설정)"
echo "  [창 2] 보안설정: 2단계 인증 켜기 > '관리' > 맨 아래 '애플리케이션 비밀번호' > '생성하기' > 복사"
echo
open "https://nid.naver.com/user2/help/myInfoV2?m=viewSecurity&lang=ko_KR"
open "https://mail.naver.com/v2/settings/smtp/imap"
printf '둘 다 마쳤으면 이 창으로 돌아와 엔터: '
read -r R || exit 1

A=$(cat "$D/address" 2>/dev/null)
while :; do
  if [ -n "$A" ]; then printf '네이버 메일 주소 [%s]: ' "$A"; else printf '네이버 메일 주소 (예: id@naver.com): '; fi
  read -r N || exit 1
  A=${N:-$A}
  case "$A" in ?*@naver.com) break;; esac
  echo "@naver.com 까지 입력해 주세요."
  A=
done
(umask 077; printf '%s' "$A" > "$D/address")

while :; do
  echo
  echo "복사한 애플리케이션 비밀번호(대문자와 숫자 12자리)를 두 번 붙여넣으세요."
  echo "평소 로그인 비밀번호로는 연결되지 않습니다. 입력해도 화면에는 보이지 않습니다."
  security add-generic-password -U -a "$A" -s naver-mail-mcp -w || exit 1
  "$PY" -I "$D/server.py" --check && break
  echo "창 1에서 '저장'까지 눌렀는지도 확인하세요."
  printf '다시 하려면 엔터, 그만두려면 q: '
  read -r R || exit 1
  [ "$R" = q ] && exit 1
done

if ! command -v claude >/dev/null 2>&1; then
  echo "claude 명령을 찾지 못했습니다. README의 등록 명령을 직접 실행하세요."
elif claude mcp get naver-mail >/dev/null 2>&1; then
  echo "Claude Code에 이미 등록돼 있습니다."
else
  claude mcp add --scope user naver-mail -- "$PY" -I "$D/server.py" || exit 1
fi
echo "끝났습니다. Claude Code를 새로 열고 네이버 메일을 찾아 달라고 해 보세요."
