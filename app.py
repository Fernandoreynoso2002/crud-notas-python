from http.server import SimpleHTTPRequestHandler, HTTPServer
import json
import sqlite3
from urllib.parse import urlparse

def iniciar_bd():
    conn = sqlite3.connect('notas.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            contenido TEXT NOT NULL,
            prioridad TEXT DEFAULT 'Baja'
        )
    ''')
    conn.commit()
    conn.close()

class CRUDHandler(SimpleHTTPRequestHandler):
    def _set_headers(self, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_OPTIONS(self):
        self._set_headers(200)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == '/api/notas':
            conn = sqlite3.connect('notas.db')
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM notas')
            notas = [{'id': r[0], 'titulo': r[1], 'contenido': r[2], 'prioridad': r[3]} for r in cursor.fetchall()]
            
            total = len(notas)
            altas = sum(1 for n in notas if n['prioridad'] == 'Alta')
            porcentaje_critico = (altas / total * 100) if total > 0 else 0

            respuesta = {
                'datos': notas,
                'metricas': {
                    'total_notas': total,
                    'porcentaje_alta_prioridad': round(porcentaje_critico, 2)
                }
            }
            conn.close()
            self._set_headers(200)
            self.wfile.write(json.dumps(respuesta).encode('utf-8'))
        else:
            super().do_GET()

    def do_POST(self):
        if self.path == '/api/notas':
            longitud = int(self.headers['Content-Length'])
            datos = json.loads(self.rfile.read(longitud))
            
            conn = sqlite3.connect('notas.db')
            cursor = conn.cursor()
            cursor.execute('INSERT INTO notas (titulo, contenido, prioridad) VALUES (?, ?, ?)',
                           (datos['titulo'], datos['contenido'], datos.get('prioridad', 'Baja')))
            conn.commit()
            conn.close()
            self._set_headers(201)
            self.wfile.write(json.dumps({'mensaje': 'Nota creada'}).encode('utf-8'))

    def do_DELETE(self):
        url = urlparse(self.path)
        if url.path.startswith('/api/notas/'):
            id_nota = url.path.split('/')[-1]
            conn = sqlite3.connect('notas.db')
            cursor = conn.cursor()
            cursor.execute('DELETE FROM notas WHERE id = ?', (id_nota,))
            conn.commit()
            conn.close()
            self._set_headers(200)
            self.wfile.write(json.dumps({'mensaje': 'Nota eliminada'}).encode('utf-8'))

if __name__ == '__main__':
    iniciar_bd()
    print("Servidor corriendo en http://localhost:8000")
    HTTPServer(('localhost', 8000), CRUDHandler).serve_forever()