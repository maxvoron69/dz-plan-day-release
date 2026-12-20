"""Только локальная учебная лаборатория; не сервер для публикации."""
import argparse,json,mimetypes,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from logic import add_task,load_tasks,save_tasks,summary,toggle_task

ROOT=Path(__file__).resolve().parent

def make_server(port=8765,data_dir=None):
    data_path=Path(data_dir or ROOT/'runtime')/'tasks.json'
    tasks=load_tasks(data_path);lock=threading.RLock()
    host=f'127.0.0.1:{port}';origin='http://'+host
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def send(self,status,data,mime='application/json; charset=utf-8'):
            raw=json.dumps(data,ensure_ascii=False).encode() if isinstance(data,(dict,list)) else data
            self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(raw)))
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'")
            self.end_headers();self.wfile.write(raw)
        def check_host(self):
            if self.headers.get('Host')!=host:
                self.send(403,{'error':'Откройте точный локальный адрес из терминала.'});return False
            return True
        def do_GET(self):
            if not self.check_host():return
            path=urlsplit(self.path).path
            if path=='/api/tasks':
                with lock:self.send(200,{'tasks':tasks,'summary':summary(tasks)})
            elif path=='/health':self.send(200,{'ok':True,'mode':'local-training'})
            elif path in ['/','/app.js','/style.css']:
                file=ROOT/'web'/('index.html' if path=='/' else path[1:])
                mime={'/':'text/html; charset=utf-8','/app.js':'text/javascript; charset=utf-8','/style.css':'text/css; charset=utf-8'}[path]
                self.send(200,file.read_bytes(),mime)
            else:self.send(404,{'error':'Страница не найдена.'})
        def do_POST(self):
            if not self.check_host():return
            if self.headers.get('Origin')!=origin:return self.send(403,{'error':'Действие разрешено только из локального приложения.'})
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=16_384:raise ValueError('Неверный размер запроса.')
                if self.headers.get('Content-Type','').split(';')[0]!='application/json':raise ValueError('Ожидается JSON.')
                body=json.loads(self.rfile.read(size))
                if not isinstance(body,dict):raise ValueError('Неверный формат запроса.')
                with lock:
                    path=urlsplit(self.path).path
                    candidate=[dict(task) for task in tasks]
                    if path=='/api/tasks' and set(body)=={'title'}:
                        task=add_task(candidate,body['title']);status=201
                    elif path.startswith('/api/tasks/') and path.endswith('/toggle') and not body:
                        task=toggle_task(candidate,path.split('/')[3]);status=200
                    else:return self.send(404,{'error':'Действие не найдено.'})
                    save_tasks(data_path,candidate);tasks[:]=candidate
                    self.send(status,{'task':task,'summary':summary(tasks)})
            except (ValueError,json.JSONDecodeError):self.send(400,{'error':'Введите название от 3 до 60 символов.','field':'title'})
            except KeyError:self.send(404,{'error':'Дело не найдено. Обновите страницу.'})
            except OSError:self.send(500,{'error':'Не удалось сохранить данные. Остановите приложение и проверьте папку runtime.'})
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)

def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8765);p.add_argument('--data-dir',type=Path);a=p.parse_args()
    if not 1024<=a.port<=65535:p.error('Выберите порт 1024–65535.')
    try:server=make_server(a.port,a.data_dir)
    except (OSError,ValueError):
        print('Запуск не удался: проверьте порт и формат runtime/tasks.json. Оригинал данных не удаляйте.');return 1
    print(f'Откройте http://127.0.0.1:{a.port}',flush=True)
    print('Только вымышленные задачи на этом компьютере. Остановка: Ctrl+C.',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
    return 0
if __name__=='__main__':raise SystemExit(main())
