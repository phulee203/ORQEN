"""Run ORQEN's local control panel for a project. Python 3.9+ and Codex CLI."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import re
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs, urlsplit
import webbrowser

if __package__:
    from . import board, codex_client, delivery, results, session
else:
    import board
    import codex_client
    import delivery
    import results
    import session

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
STATIC = {'/': ('console.html', 'text/html'), '/console.css': ('console.css', 'text/css'),
          '/console.js': ('console.js', 'text/javascript')}
POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
          "connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
MAX_REQUEST = 1024 * 1024


def snapshot(data):
    """Keep the replay portable. Never embed controller settings, token or diff files."""
    view = {k: data[k] for k in ('id', 'title', 'status', 'members', 'posts', 'tasks')}
    text = json.dumps(view, ensure_ascii=True, separators=(',', ':')).replace('<', r'\u003c')
    template = board.TEMPLATE.read_text(encoding='utf8')
    return template.replace('draw();reload();', 'draw();window.swarmUpdate(' + text + ');').replace(
        "script-src file: 'unsafe-inline'", "script-src 'unsafe-inline'").replace(
        "?'Trực tiếp':", "?'Bản lưu':")


def report(data):
    """Markdown notes suitable for reviewing locally outside the console."""
    status = {'active': 'Chưa đóng', 'blocked': 'Bị chặn', 'done': 'Đã xong', 'stopped': 'Đã dừng',
              'working': 'Đang làm', 'changes': 'Cần sửa', 'review': 'Chờ duyệt', 'queued': 'Đang chờ'}
    cfg = data.get('console') or {}
    rows = data['tasks']
    count = sum(t['state'] == 'done' for t in rows)
    lines = ['# ' + data['title'], '', f"ORQEN {data['id']} · {status[data['status']]} · {count}/{len(rows)} việc hoàn tất", '']
    if cfg.get('goal') and cfg['goal'] != data['title']:
        lines.extend([cfg['goal'], ''])
    for t in rows:
        lines.extend([f"## {t['id']} · {t['title']}", '',
                      f"@{t['owner'] or '—'} · {status[t['state']]} · v{t['revision']}", '', t['brief'], ''])
        for label, value in [('Kết quả', t['evidence']), ('Kiểm tra', t['review']),
                             ('Cần xử lý', t['reason'] if t['reason'] != t['review'] else '')]:
            if value:
                lines.extend([f'### {label}', '', value, ''])
        files = [f for f in cfg.get('files', []) if f['task'] == t['id']]
        if files:
            lines.extend(['### Tệp liên quan', ''])
            lines.extend('- ' + f['path'] + (' (agent báo cáo)' if f['kind'] == 'reported' else '') for f in files)
            lines.append('')
        review = t.get('review_result')
        if not review and t.get('review'):
            review = results.receipt(
                'unverified', kind='review', include_baseline=False,
                scope='A review from an earlier board revision.',
                reason='No structured acceptance checklist was saved for this earlier review.')
        if review:
            lines.extend(['### Kết quả duyệt', '', *_result_lines(review), ''])
    integration = delivery.view(data) if cfg else None
    if integration:
        lines.extend(['## Kiểm tra bản ghép', '', f"Commit: `{integration['tip']}`", '',
                      *_result_lines(integration['verification']), ''])
    return '\n'.join(lines)


def _result_lines(result):
    lines = [f"- Status: `{result.get('status', 'unverified')}`",
             f"- Kind: `{result.get('kind', 'unknown')}`"]
    for key, label in (('project_id', 'Project ID'), ('check_id', 'Check ID'),
                       ('exit_code', 'Exit code'), ('elapsed_seconds', 'Duration'), ('scope', 'Scope')):
        value = result.get(key)
        if value is not None and value != '':
            lines.append(f'- {label}: `{value}`')
    counts = result.get('counts')
    if isinstance(counts, dict):
        lines.append('- Tests: ' + ', '.join(f"{key.replace('_', ' ')} {value}"
                                             for key, value in counts.items()))
    baseline = result.get('baseline')
    if isinstance(baseline, dict):
        lines.append(f"- Baseline: `{baseline.get('status', 'unverified')}`")
        if baseline.get('reason'):
            lines.append('  ' + baseline['reason'])
    if result.get('reason'):
        lines.append('- Reason: ' + result['reason'])
    for criterion in result.get('criteria', []):
        if not isinstance(criterion, dict):
            continue
        lines.append(f"- {criterion.get('id', 'Criterion')} · `{criterion.get('status', 'unverified')}` · "
                     f"{criterion.get('text', '')}")
        if criterion.get('evidence'):
            lines.append('  Evidence: ' + criterion['evidence'])
    return lines


def pick_folder(start):
    # Use a separate UI process. Tk must live on its main thread, including on macOS.
    script = """import sys, tkinter as tk
from tkinter import filedialog
window = tk.Tk()
window.withdraw()
window.attributes('-topmost', True)
selection = filedialog.askdirectory(parent=window, initialdir=sys.argv[1], title='Chọn thư mục dự án', mustexist=True)
if selection:
    sys.stdout.buffer.write(selection.encode('utf-8'))
window.destroy()
"""
    try:
        result = subprocess.run([sys.executable, '-I', '-B', '-c', script, str(start)], capture_output=True,
                                timeout=300, check=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except (OSError, subprocess.SubprocessError):
        raise ValueError('Không mở được hộp chọn thư mục. Hãy nhập đường dẫn trực tiếp.') from None
    return result.stdout.decode('utf-8')


def reconnect(path, workspace, timeout=4):
    """Ask the lock owner to open its own URL. Only a random nonce crosses processes."""
    if Path(board.read(path)['console']['workspace']) != workspace:
        raise ValueError('Phiên này không thuộc dự án đang chọn.')
    request = path / ('open-' + secrets.token_hex(16) + '.request')
    receipt = request.with_suffix('.ready')
    request.touch(exist_ok=False)
    try:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if receipt.exists():
                return
            time.sleep(0.05)
        raise ValueError('Bảng đang chạy chưa xác nhận mở tab. Kiểm tra trình duyệt hoặc thử lại.')
    finally:
        request.unlink(missing_ok=True)
        receipt.unlink(missing_ok=True)


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, controller, port=0):
        super().__init__(('127.0.0.1', port), Handler)
        self.controller = controller
        self.token = secrets.token_urlsafe(32)
        self.host = '127.0.0.1:' + str(self.server_port)
        self.url = 'http://' + self.host + '/#' + self.token
        self.last_seen = time.monotonic()
        self.selecting = threading.Lock()

    def reopen_tab(self):
        path = self.controller.path
        if not path or not getattr(self, 'browser_enabled', False):
            return
        try:
            for request in path.glob('open-*.request'):
                if not re.fullmatch(r'open-[a-f0-9]{32}\.request', request.name):
                    continue
                if not 0 <= time.time() - request.stat().st_mtime < 5:
                    continue
                if self.controller.path == path and webbrowser.open(self.url, new=2):
                    request.replace(request.with_suffix('.ready'))
                    self.last_seen = time.monotonic()
                else:
                    request.unlink(missing_ok=True)
                break
        except (OSError, webbrowser.Error):
            pass

    def service_actions(self):
        if not self.controller.shutdown:
            self.reopen_tab()
        # Closing a tab must not kill running work. Retire idle servers after 30 minutes.
        if self.controller.jobs:
            self.last_seen = time.monotonic()
        if self.controller.shutdown or time.monotonic() - self.last_seen > 1800:
            if not getattr(self, '_exiting', False):
                self._exiting = True
                threading.Thread(target=self.shutdown, daemon=True).start()

    def server_close(self):
        super().server_close()
        if hasattr(self, 'controller'):
            self.controller.close()


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(12)

    def log_message(self, fmt, *args):
        pass

    def _reply(self, value, status=200, mime='application/json'):
        if mime == 'application/json':
            value = json.dumps(value, ensure_ascii=True, separators=(',', ':'))
        raw = value if isinstance(value, bytes) else value.encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Security-Policy', POLICY)
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.end_headers()
        self.wfile.write(raw)

    def _handle(self):
        server, ctrl = self.server, self.server.controller
        origin = self.headers.get('Origin')
        if (self.headers.get('Host') != server.host or (origin and origin != 'http://' + server.host)
                or self.headers.get('Sec-Fetch-Site') == 'cross-site'):
            return self._reply({'error': 'Chỉ nhận kết nối từ cửa sổ ORQEN trên máy này.'}, 403)
        url = urlsplit(self.path)
        if self.command == 'GET' and url.path in STATIC:
            filename, mime = STATIC[url.path]
            content = (ASSETS / filename).read_bytes()
            if filename == "console.css":
                release = (ASSETS.parent / "VERSION").read_text(encoding="utf-8").strip()
                label = ("V" + release.split(".")[0] + (" beta" if "beta" in release else "")) if re.fullmatch(r"[0-9a-z.-]+", release) else "preview"
                content = content.replace(b"__ORQEN_VERSION__", label.encode())
            return self._reply(content, mime=mime)
        supplied = self.headers.get('X-Swarm', '')
        if not secrets.compare_digest(supplied.encode(), server.token.encode()):
            return self._reply({'error': 'Đường dẫn mở ORQEN không còn hiệu lực. Hãy mở lại từ trình khởi chạy.'}, 403)
        server.last_seen = time.monotonic()
        if self.command == 'GET':
            if url.path == '/api/state':
                return self._reply(ctrl.state())
            if url.path == '/api/diff':
                q = parse_qs(url.query)
                return self._reply({'diff': ctrl.diff(q.get('runId', [''])[0], q.get('task', [''])[0])})
            if url.path in ('/api/viewer', '/api/report'):
                with ctrl.lock:
                    if not ctrl.path:
                        raise ValueError('Chưa mở phiên nào.')
                    data = board.read(ctrl.path)
                if url.path.endswith('viewer'):
                    return self._reply(snapshot(data), mime='text/html')
                return self._reply(report(data), mime='text/markdown')
        if self.command == 'POST' and url.path == '/api/action':
            if self.headers.get_content_type() != 'application/json' or 'Transfer-Encoding' in self.headers:
                return self._reply({'error': 'Yêu cầu phải dùng JSON.'}, 415)
            length = int(self.headers.get('Content-Length', '-1'))
            if not 0 < length <= MAX_REQUEST:
                return self._reply({'error': 'Kích thước yêu cầu không hợp lệ.'}, 413)
            payload = json.loads(self.rfile.read(length).decode('utf-8'))
            if isinstance(payload, dict) and payload.get('action') == 'pick':
                if ctrl.jobs or ctrl.path or not server.selecting.acquire(False):
                    raise ValueError('Chưa thể đổi thư mục vào lúc này.')
                try:
                    selected = pick_folder(ctrl.workspace)
                finally:
                    server.selecting.release()
                if not selected:
                    return self._reply(ctrl.state())
                payload = dict(payload, action='workspace', path=selected)
            try:
                result = ctrl.action(payload)
            except session.PanelBusy as busy:
                reconnect(busy.path, ctrl.workspace)
                result = {'reconnected': True}
            return self._reply(result)
        return self._reply({'error': 'Đường dẫn không có trong ORQEN.'}, 404)

    def do_GET(self):
        try:
            self._handle()
        except ConnectionError:
            pass
        except (ValueError, TypeError, KeyError, OSError, RecursionError) as exc:
            self._reply({'error': str(exc)[:600]}, 400)

    do_POST = do_GET


def doctor(path):
    cli = codex_client.executable()
    print('Python', sys.version.split()[0])
    print('Project', path)
    print('ORQEN home', board.ROOT)
    ready = True
    for name, _ in STATIC.values():
        if not (ASSETS / name).is_file():
            print('Missing', name)
            ready = False
    if not cli:
        print('Không tìm thấy Codex CLI. Kiểm tra PATH rồi mở lại ORQEN.')
        return 1
    for args in [['--version'], ['login', 'status'], ['app-server', '--help']]:
        check = subprocess.run([cli, *args], capture_output=True, timeout=20,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if check.returncode:
            print('Cần kiểm tra codex ' + ' '.join(args))
            ready = False
        elif args == ['--version']:
            print(check.stdout.decode('utf-8', 'replace').strip())
        else:
            print('codex ' + ' '.join(args) + ' OK')
    return int(not ready)


def launch():
    """Start a separate local server and return only a non-secret receipt to the caller."""
    opts = [a if a != '--launch' else '--background' for a in sys.argv[1:]]
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    proc = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', str(Path(__file__).resolve()), *opts],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            creationflags=flags, start_new_session=os.name != 'nt')
    lines = []
    reader = threading.Thread(target=lambda: lines.append(proc.stdout.readline()), daemon=True)
    reader.start()
    reader.join(30)
    if lines and lines[0].startswith(b'ORQEN ready '):
        print(lines[0].decode('utf-8', 'replace').strip())
        proc.stdout.close()
        return 0
    if proc.poll() is None:
        proc.terminate()
    proc.wait(timeout=5)
    reader.join(2)
    proc.stdout.close()
    msg = lines[0].decode('utf-8', 'replace').strip() if lines else ''
    raise ValueError(msg or 'Không mở được ORQEN. Chạy console.py trực tiếp trong terminal.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', default=str(Path.cwd()), help='Project folder')
    parser.add_argument('--run', help='Open a saved control panel run in this project, initially paused')
    parser.add_argument('--goal', default='', help='Prefill a goal without spending tokens')
    parser.add_argument('--port', type=int, default=0, help='Loopback port, default chooses a free one')
    parser.add_argument('--no-browser', action='store_true', help='Print the private local URL only')
    parser.add_argument('--pick', action='store_true', help='Select project in a folder dialog before opening')
    parser.add_argument('--launch', action='store_true', help='Open a browser and return without printing a private URL')
    parser.add_argument('--background', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--doctor', action='store_true', help='Check installation without starting a turn')
    parser.add_argument('--tools', action='store_true', help='Inspect panel server MCP inventory without a model turn')
    args = parser.parse_args()
    try:
        workspace = session.local_folder(Path(args.workspace).absolute())
        if args.tools:
            counts = codex_client.inventory(workspace)
            print('Panel server MCP tools per server:', json.dumps(counts) if counts is not None else 'unknown')
            print('Worker requests: plugins, apps and web search disabled. Server inventory may differ from thread tools.')
            if not args.doctor:
                return 0 if counts is not None else 1
        if args.doctor:
            return doctor(workspace)
        if args.launch:
            if args.no_browser or args.pick or args.background:
                parser.error('Choose --launch alone or start the foreground server.')
            return launch()
        if args.pick:
            selected = pick_folder(workspace)
            if not selected:
                return 0
            workspace = session.local_folder(selected)
        if not 0 <= args.port <= 65535:
            parser.error('Port must be between 0 and 65535.')
        controller = session.Session(workspace, args.goal)
        if args.run:
            try:
                controller.action(dict(action='open', id=args.run))
            except session.PanelBusy as busy:
                if args.no_browser:
                    raise
                reconnect(busy.path, workspace)
                print('ORQEN ready · Đã mở lại phiên', args.run, flush=True)
                return 0
        with LocalServer(controller, args.port) as server:
            server.browser_enabled = not args.no_browser
            if args.background:
                if not webbrowser.open(server.url, new=2):
                    raise ValueError('Không mở được trình duyệt. Chạy console.py trực tiếp trong terminal.')
                print('ORQEN ready ·', workspace, '· PID', os.getpid(), flush=True)
            else:
                print('ORQEN ·', workspace, flush=True)
                print('Giữ liên kết này riêng tư. Dùng nút nguồn hoặc Ctrl+C để tắt.', flush=True)
                print(server.url, flush=True)
                if not args.no_browser:
                    webbrowser.open(server.url, new=2)
            server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        return 0
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, f'ORQEN: {exc}\n')
    return 0


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):
        if stream:
            stream.reconfigure(encoding='utf-8')
    sys.exit(main())
