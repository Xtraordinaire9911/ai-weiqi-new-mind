"""Local server for the viewer: http://127.0.0.1:8765 (or the next free port). Started by the start-* scripts.

It serves the project folder (the folder above this script), tells the browser never to cache (so you always see the
current data), opens the browser by itself and keeps running until you close the window or press Ctrl+C.
Standard library only, Python 3.8 or newer.
"""
import http.server
import os
import socket
import sys
import threading
import webbrowser


def _root():   # project folder to serve: env WEIQI_PROJ, else the folder above this script if it has index.html
    if os.environ.get('WEIQI_PROJ'):
        return os.environ['WEIQI_PROJ']
    up = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.exists(os.path.join(up, 'index.html')):
        return up
    sys.exit('index.html not found next to the pipeline folder: run this script from inside the unpacked project folder')


class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, max-age=0')   # never let the browser show an old page or old library.js
        super().end_headers()

    def log_message(self, *a):
        pass


def free_port(first):
    for port in range(first, first + 20):   # 8765 may be taken by another program: try the next ones
        with socket.socket() as s:
            try:
                s.bind(('127.0.0.1', port))
                return port
            except OSError:
                continue
    sys.exit('no free port between %d and %d' % (first, first + 19))


if __name__ == '__main__':
    os.chdir(_root())
    port = free_port(int(os.environ.get('WEIQI_PORT', '8765')))
    url = 'http://127.0.0.1:%d/' % port
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), H)
    print('定式库已启动 / The joseki library is running:  ' + url, flush=True)
    print('浏览器没有自动打开时，把上面的地址复制到浏览器 / If no browser opens, copy the address above into your browser.', flush=True)
    print('用完关掉这个窗口，或按 Ctrl+C / Close this window or press Ctrl+C when you are done.', flush=True)
    if not os.environ.get('WEIQI_NO_BROWSER'):
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
