# navermail-mcp

Claude Code 같은 MCP 클라이언트에서 네이버 메일을 쓰게 해 주는 서버입니다. macOS용이고, 파이썬 표준 라이브러리만 씁니다. 네이버 공식 서비스가 아닙니다.

**발송은 미리보기를 거쳐야 합니다.** 첫 호출은 미리보기와 확인 코드만 돌려주고, 받는 사람이나 내용이 바뀌면 코드가 맞지 않아 발송되지 않습니다. 완전 삭제 기능은 없습니다.

## 도구

| 도구 | 하는 일 |
|---|---|
| `search` | 보낸메일함을 포함한 전체 메일함 검색. 사람, 본문, 제목, 날짜, 안 읽음, 별표, 크기, 첨부 여부 |
| `read` | 메일 여러 통 읽기. 읽음 표시를 남기지 않음 |
| `conversation` | 한 사람과 주고받은 메일, 또는 한 메일의 대화를 시간순으로 읽기 |
| `awaiting_reply` | 보냈는데 답장이 없는 메일 찾기 |
| `list_folders` | 계정 주소, 사용한 용량, 메일함 목록, 안 읽은 수 |
| `save_attachments` | 첨부를 파일로 저장. 기존 파일을 덮어쓰지 않음 |
| `update_draft` | 저장한 초안 고치기. 첨부는 그대로 두고, 예전 버전은 휴지통으로 |
| `delete_draft` | 초안 버리기 (휴지통). 첫 호출은 목록만 보여 줌 |
| `save_draft` | 새 메일, 답장, 전달 초안 저장. 파일 첨부와 본문 속 사진 지원 |
| `send_mail` | 새 메일, 답장, 전달, 저장된 초안 발송. 첫 호출은 미리보기만 함 |
| `restore` | 휴지통에서 꺼내기 |
| `mark` | 읽음, 안 읽음, 별표 표시 |
| `move` | 메일함 이동, 휴지통. 첫 호출은 목록만 보여 주고 옮기지 않음 |

## 설치

터미널에서 두 줄을 실행합니다.

```bash
git clone https://github.com/Longarden/navermail-mcp.git ~/.local/share/navermail-mcp
~/.local/share/navermail-mcp/setup.sh
```

`setup.sh`가 필요한 네이버 창 두 개를 열어 줍니다. 창에서 아래 두 가지를 하고 터미널로 돌아와 비밀번호를 붙여넣으면, 연결 확인과 Claude Code 등록까지 끝납니다.

1. **메일 설정:** IMAP/SMTP를 **사용함**으로 바꾸고 **저장**. 창이 다르게 열리면 네이버 메일 왼쪽의 **환경설정 > POP3/IMAP 설정 > IMAP/SMTP 설정**입니다.
2. **보안설정:** **2단계 인증**을 켜고, 관리 화면 맨 아래에서 **애플리케이션 비밀번호** 생성. 평소 로그인 비밀번호로는 연결되지 않습니다.

비밀번호를 바꿀 때도 `setup.sh`를 다시 실행하면 됩니다. Claude Code에 직접 등록하려면 다음 명령을 씁니다.

```bash
claude mcp add --scope user naver-mail -- /usr/bin/python3 -I ~/.local/share/navermail-mcp/server.py
```

비밀번호는 맥 키체인에만 저장되고, 서버는 `imap.naver.com`과 `smtp.naver.com`에만 접속합니다. 읽은 메일 내용은 사용하는 AI 서비스로 전달됩니다.

## 본문 검색은 어떻게 하나

네이버 IMAP은 본문 검색에 늘 0건으로 답하고, 메일을 받아 올 때는 크기와 상관없이 한 통에 약 0.06초가 걸립니다. 1,000통의 제목만 받아도 1분 가까이 걸리지만, 큰 메일 한 통은 1초 안에 받습니다.

그래서 메일마다 보낸 사람, 받는 사람, 제목, 본문 앞 2,000자, 첨부 이름을 모아 **`MCP캐시` 메일함에 메일 한 통**으로 저장하고 그 안에서 찾습니다. 맥에는 아무것도 저장하지 않습니다. 처음 한 번은 메일 수에 따라 몇 분 걸리고, 그다음부터는 새로 온 메일만 받아 붙입니다. 한 번에 다 못 받으면 최근 메일부터 찾고 몇 통이 남았는지 알려 줍니다. 처음부터 다 만들어 두려면 다음을 실행합니다.

```bash
/usr/bin/python3 -I ~/.local/share/navermail-mcp/server.py --index
```

캐시 메일은 지워도 됩니다. 다음 검색 때 다시 만듭니다. 제목, 보낸 사람, 날짜 검색은 네이버가 빠르게 처리하므로 캐시를 쓰지 않습니다.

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
