# naver-mail-mcp

Claude Code 같은 MCP 클라이언트에서 네이버 메일을 쓰게 해 주는 서버입니다. macOS용이고, 파이썬 표준 라이브러리만 씁니다. 네이버 공식 서비스가 아닙니다.

**메일을 발송하거나 완전히 삭제하는 기능은 없습니다.** 답장은 임시보관함에 초안으로 저장되고, 보내기는 사람이 누릅니다.

## 도구

| 도구 | 하는 일 |
|---|---|
| `search` | 보낸메일함을 포함한 전체 메일함 검색. 사람, 본문, 제목, 날짜, 안 읽음, 첨부 여부 |
| `read` | 메일 여러 통 읽기. 읽음 표시를 남기지 않음 |
| `conversation` | 한 사람과 주고받은 메일, 또는 한 메일의 대화를 시간순으로 읽기 |
| `awaiting_reply` | 보냈는데 답장이 없는 메일 찾기 |
| `list_folders` | 계정 주소, 메일함 목록, 안 읽은 수 |
| `save_attachments` | 첨부를 파일로 저장. 기존 파일을 덮어쓰지 않음 |
| `save_draft` | 새 메일, 답장, 전달 초안 저장. 파일 첨부와 본문 속 사진 지원 |
| `mark` | 읽음, 안 읽음 표시 |
| `move` | 메일함 이동, 휴지통. 첫 호출은 목록만 보여 주고 옮기지 않음 |

## 설치

1. 네이버 메일 환경설정의 **POP3/IMAP 설정**에서 IMAP/SMTP를 **사용함**으로 바꿉니다.
2. 네이버 ID의 보안설정에서 **2단계 인증**을 켜고 **애플리케이션 비밀번호**를 만듭니다.
3. 터미널에서 실행합니다.

```bash
git clone https://github.com/Longarden/naver-mail-mcp.git ~/.local/share/naver-mail-mcp
~/.local/share/naver-mail-mcp/setup.sh
claude mcp add --scope user naver-mail -- /usr/bin/python3 -I ~/.local/share/naver-mail-mcp/server.py
```

비밀번호는 맥 키체인에만 저장되고, 서버는 `imap.naver.com`에만 접속합니다. 읽은 메일 내용은 사용하는 AI 서비스로 전달됩니다.

## 연결 끊기

```bash
claude mcp remove naver-mail -s user
security delete-generic-password -s naver-mail-mcp
```

네이버 보안설정에서 애플리케이션 비밀번호도 삭제하세요.

## 테스트

```bash
/usr/bin/python3 test_server.py
```

가짜 메일 서버로 돌아가므로 계정이 필요 없습니다.

## 라이선스

MIT
