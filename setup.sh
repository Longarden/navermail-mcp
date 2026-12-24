#!/bin/sh
# Saves the Naver address and app password (macOS keychain), then tests the login.
D=$(cd "$(dirname "$0")" && pwd)
printf '네이버 메일 주소 (예: id@naver.com): '; read -r A
case "$A" in *@naver.com) ;; *) echo "@naver.com 까지 입력해 주세요."; exit 1;; esac
echo "애플리케이션 비밀번호를 두 번 입력하세요. 화면에는 보이지 않습니다."
security add-generic-password -U -a "$A" -s naver-mail-mcp -w || exit 1
(umask 077; printf '%s' "$A" > "$D/address")
/usr/bin/python3 -I "$D/server.py" --check
