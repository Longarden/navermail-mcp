"""Offline tests: server.py against a small fake IMAP server."""
import imaplib, os, re, socketserver, tempfile, threading, unittest
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import format_datetime
import server as s

NOW = datetime.now(timezone.utc)
ago = lambda d: format_datetime(NOW - timedelta(days=d))
PROF, ME = "이교수 <prof@example.com>", "me@naver.com"
KO = "&" + s.base64.b64encode("학교".encode("utf-16-be")).decode().rstrip("=").replace("/", ",") + "-"


def mail(frm, to, subj, days, text, html=False, att=False, ref=""):
    m = EmailMessage()
    m["From"], m["To"], m["Subject"], m["Date"] = frm, to, subj, ago(days)
    m["Message-ID"] = "<m%s@x>" % days
    if ref:
        m["In-Reply-To"] = m["References"] = ref
    m.set_content(text, subtype="html" if html else "plain")
    if att:
        m.add_attachment(b"PDFDATA", maintype="application", subtype="pdf", filename="성적.pdf")
    return m.as_bytes()


def fresh():
    legacy = b"From: a@b.c\r\nTo: me@naver.com\r\nSubject: " + "옛날".encode("cp949") + b"\r\nDate: " + ago(5).encode() + \
        b"\r\nContent-Type: text/plain; charset=ks_c_5601-1987\r\n\r\n" + "똠방".encode("cp949")
    return {"INBOX": {3: mail(PROF, ME, "회신: 문의", 8, "<style>a{}</style><p>안녕하세요</p><p>가능합니다</p>", True, True, "<m9@x>"),
                      4: mail("shop@x.com", ME, "sale", 1, "buy"), 5: legacy},
            "Sent Messages": {7: mail(ME, PROF, "문의", 9, "추가 접수 문의"), 8: mail(ME, "kim@x.com", "자료 요청", 6, "부탁"),
                              9: mail(ME, "lee@x.com", "방금", 0, "hi")},
            "Drafts": {}, "Deleted Messages": {9: mail(PROF, ME, "old", 40, "x")}, KO: {}}


BOX, APPENDED, LOGINS, SEEN, CAPS = {}, [], [], [], ["IMAP4rev1 MOVE"]


class H(socketserver.StreamRequestHandler):
    def handle(self):
        w = self.wfile.write
        w(b"* OK hi\r\n")
        box = None
        while True:
            line = self.rfile.readline()
            if not line:
                return
            lit = None
            m = re.search(rb"\{(\d+)\}\r\n$", line)
            if m:
                w(b"+ go\r\n")
                lit = self.rfile.read(int(m.group(1)))
                self.rfile.readline()
            tag, cmd = line.decode().split(" ", 1)
            cmd = cmd.strip()
            up = cmd.upper()
            SEEN.append(cmd)
            if up.startswith("CAPABILITY"):
                w(("* CAPABILITY %s\r\n" % CAPS[0]).encode())
            elif up.startswith("LOGIN"):
                LOGINS.append(1)
            elif up.startswith("LIST"):
                for n in BOX:
                    w(('* LIST (\\HasNoChildren) "/" "%s"\r\n' % n).encode())
            elif up.startswith("STATUS"):
                w(b'* STATUS "x" (MESSAGES 3 UNSEEN 1)\r\n')
            elif up.startswith(("EXAMINE", "SELECT")):
                box = BOX[re.search('"(.*)"', cmd).group(1)]
                w(b"* 1 EXISTS\r\n")
            elif up.startswith("UID SEARCH"):
                key = (lit.decode() if lit else (re.findall('"(.*)"', cmd) or [""])[0])

                def hit(raw):
                    p = s.parse(raw)
                    h = re.search(r"HEADER (\S+)", up)
                    if h:
                        return key in s.hdr(p, h.group(1))
                    for k in ("FROM", "TO", "CC", "SUBJECT"):
                        if " " + k in up:
                            return key in s.hdr(p, k)
                    return key in s.body(p) if " TEXT" in up else True
                w(("* SEARCH " + " ".join(str(u) for u, r in box.items() if hit(r)) + "\r\n").encode())
            elif up.startswith("UID FETCH"):
                for u in map(int, cmd.split()[2].split(",")):
                    if u in box:
                        b = box[u]
                        st = b' BODYSTRUCTURE ("APPLICATION" "PDF" ("NAME" "a"))' if b"PDF" in b or b"application/pdf" in b else b""
                        sec = b"BODY[HEADER.FIELDS (X)]" if "HEADER.FIELDS" in up else b"BODY[]<0>"
                        w(b"* 1 FETCH (UID %d FLAGS (\\Seen)%s %s {%d}\r\n" % (u, st, sec, len(b)) + b + b")\r\n")
            elif up.startswith("UID MOVE"):
                for u in map(int, cmd.split()[2].split(",")):
                    BOX[re.search('"(.*)"', cmd).group(1)][100 + u] = box.pop(u)
            elif up.startswith("APPEND"):
                APPENDED.append((cmd, lit))
            w((tag + " OK done\r\n").encode())


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        socketserver.ThreadingTCPServer.daemon_threads = True
        cls.srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

        def connect():
            c = imaplib.IMAP4("127.0.0.1", cls.srv.server_address[1])
            c.login("a", "b")
            return c
        s.connect, s.address = connect, lambda: ME

    @classmethod
    def tearDownClass(cls):
        s._conn.shutdown()
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        BOX.clear()
        BOX.update(fresh())
        CAPS[0] = "IMAP4rev1 MOVE"
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def file(self, name, data=b"DATA"):
        p = os.path.join(self.tmp.name, name)
        with open(p, "wb") as f:
            f.write(data)
        return p

    ids = staticmethod(lambda r: [m["id"] for m in r["messages"]])

    def test_search(self):
        r = s.search(person="prof@example.com")
        self.assertEqual(self.ids(r), ["INBOX|3", "Sent Messages|7"])
        self.assertEqual([m["has_attachment"] for m in r["messages"]], [True, False])
        self.assertEqual(self.ids(s.search(person="이교수", text="접수")), ["Sent Messages|7"])
        self.assertEqual(self.ids(s.search(has_attachment=True)), ["INBOX|3"])
        self.assertEqual(s.search(subject="없는제목")["total"], 0)
        everything = self.ids(s.search())
        self.assertEqual(self.ids(s.search(limit=2, offset=2)), everything[2:4])
        s.search(since="2026-12-01")
        self.assertTrue(any("SINCE 1-Dec-2026" in x for x in SEEN))

    def test_read(self):
        a, b = s.read(["INBOX|3", "INBOX|5"])
        self.assertEqual(a["body"].split(), ["안녕하세요", "가능합니다"])
        self.assertEqual(a["attachments"], ["성적.pdf"])
        self.assertEqual((b["subject"], b["body"]), ("옛날", "똠방"))
        self.assertFalse(any("BODY[" in x for x in SEEN))  # only PEEK, so nothing is marked read

    def test_conversation(self):
        want = ["Sent Messages|7", "INBOX|3"]
        self.assertEqual(self.ids(s.conversation(person="prof@example.com")), want)
        self.assertEqual(self.ids(s.conversation(message_id="INBOX|3")), want)
        self.assertEqual(self.ids(s.conversation(message_id="Sent Messages|7")), want)

    def test_awaiting_reply(self):
        self.assertEqual(self.ids(s.awaiting_reply()), ["Sent Messages|8"])

    def test_save_attachments_never_overwrites(self):
        p = [s.save_attachments("INBOX|3", directory=self.tmp.name)[0]["path"] for _ in "ab"]
        self.assertNotEqual(*p)
        for x in p:
            with open(x, "rb") as f:
                self.assertEqual(f.read(), b"PDFDATA")

    def test_reply_with_image_and_file(self):
        r = s.save_draft("위\n{{image1}}\n아래 <b>", reply_to_id="INBOX|3", images=[self.file("사진.png")],
                         attachments=[self.file("resume.pdf", b"CV")])
        self.assertFalse(r["sent"])
        cmd, raw = APPENDED[-1]
        m = s.parse(raw)
        self.assertIn('"Drafts"', cmd)
        self.assertEqual((m["In-Reply-To"], m["References"]), ("<m8@x>", "<m9@x> <m8@x>"))
        self.assertIn("prof@example.com", m["To"])
        self.assertEqual(m["Subject"], "Re: 회신: 문의")
        self.assertEqual([(n, d) for n, _, d in s.files(m)], [("사진.png", b"DATA"), ("resume.pdf", b"CV")])
        page = next(p for p in m.walk() if p.get_content_type() == "text/html").get_content()
        cid = next(p for p in m.walk() if p.get_content_type() == "image/png")["Content-ID"][1:-1]
        self.assertRegex(page, r'(?s)위.*cid:%s.*아래 &lt;b&gt;' % re.escape(cid))
        self.assertNotIn("{{", s.body(m))
        self.assertIn("가능합니다", s.body(m))

    def test_forward_keeps_attachment(self):
        s.save_draft("참고", to="kim@x.com", forward_id="INBOX|3")
        m = s.parse(APPENDED[-1][1])
        self.assertEqual(m["Subject"], "Fwd: 회신: 문의")
        self.assertEqual([(n, d) for n, _, d in s.files(m)], [("성적.pdf", b"PDFDATA")])

    def test_move_needs_confirmation(self):
        r = s.move(["INBOX|4"], "trash")
        self.assertEqual((r["moved"], len(r["would_move"])), (0, 1))
        self.assertIn(4, BOX["INBOX"])
        self.assertEqual(s.move(["INBOX|4"], "trash", confirmed=True)["moved"], 1)
        self.assertNotIn(4, BOX["INBOX"])
        self.assertIn(104, BOX["Deleted Messages"])
        self.assertEqual(s.move(["INBOX|3"], "학교", confirmed=True)["to"], "학교")

    def test_move_without_move_command(self):
        CAPS[0] = "IMAP4rev1"
        self.assertRaises(RuntimeError, s.move, ["INBOX|4"], "trash", True)
        CAPS[0] = "IMAP4rev1 UIDPLUS"
        s.move(["INBOX|4"], "trash", True)
        self.assertEqual([x.split()[1] for x in SEEN[-3:]], ["COPY", "STORE", "EXPUNGE"])
        self.assertTrue(SEEN[-1].endswith("EXPUNGE 4"))

    def test_mark(self):
        s.mark(["INBOX|4"], read=False)
        self.assertEqual(SEEN[-1], "UID STORE 4 -FLAGS (\\Seen)")

    def test_bad_input(self):
        for f in (lambda: s.search(person='a"\r\nX'), lambda: s.search(person="가\r\nX"), lambda: s.read(["nope"]),
                  lambda: s.save_draft("b", to="a@b.c\r\nBcc: z@z.z"), lambda: s.save_draft("{{image2}}", images=[self.file("a.png")]),
                  lambda: s.save_draft("b", images=[self.file("a.pdf")])):
            self.assertRaises(ValueError, f)

    def test_folders_and_one_login(self):
        r = s.list_folders()
        self.assertEqual({f["name"]: f["kind"] for f in r["folders"]},
                         {"INBOX": "inbox", "Sent Messages": "sent", "Drafts": "drafts", "Deleted Messages": "trash", "학교": "other"})
        self.assertEqual((r["folders"][0]["messages"], r["folders"][0]["unread"]), (3, 1))
        self.assertEqual(s.utf7_decode("A&-B"), "A&B")
        self.assertEqual(len(LOGINS), 1)


unittest.main()
