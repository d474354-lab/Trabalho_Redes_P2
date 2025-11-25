"""
Backend Flask - Sistema de Autenticação com Sessão Distribuída
Trabalho 02 - Arquitetura de Aplicação Distribuída
"""
import os
import socket
from datetime import datetime
from flask import Flask, request, jsonify, session
from flask_session import Session
import psycopg2
from psycopg2.extras import RealDictCursor
import redis

app = Flask(__name__)

# Configurações
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SESSION_TYPE'] = 'redis'
app.config['SESSION_PERMANENT'] = True
app.config['SESSION_USE_SIGNER'] = False

app.config['SESSION_KEY_PREFIX'] = 'session:'
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'          # ← ADICIONAR
app.config['SESSION_COOKIE_HTTPONLY'] = True           # ← ADICIONAR
app.config['SESSION_COOKIE_SECURE'] = False            # ← ADICIONAR (HTTP não HTTPS)
app.config['SESSION_COOKIE_DOMAIN'] = 'meutrabalho.com.br'  # ← ADICIONAR (cookie compartilhado)
app.config['SESSION_COOKIE_PATH'] = '/'                # ← ADICIONAR

app.config['SESSION_REDIS'] = redis.Redis(
    host=os.environ.get('REDIS_HOST', 'localhost'),
    port=int(os.environ.get('REDIS_PORT', 6379)),
    db=0
)

# Inicializa extensão de sessão
Session(app)

# Configuração do banco de dados
DB_CONFIG = {
    'host': os.environ.get('DB_HOST', 'localhost'),
    'port': int(os.environ.get('DB_PORT', 5432)),
    'database': os.environ.get('DB_NAME', 'trabalho_db'),
    'user': os.environ.get('DB_USER', 'postgres'),
    'password': os.environ.get('DB_PASSWORD', 'postgres')
}


def get_db_connection():
    """Cria conexão com o banco de dados PostgreSQL"""
    return psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)


def get_hostname():
    """Retorna o hostname do servidor"""
    return socket.gethostname()


@app.route('/health', methods=['GET'])
def health_check():
    """Endpoint para verificar se o servidor está funcionando"""
    return jsonify({
        'status': 'healthy',
        'hostname': get_hostname(),
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/login', methods=['POST'])
def login():
    """
    Endpoint de autenticação
    Espera JSON: {"username": "user", "password": "pass"}
    """
    data = request.get_json()
    
    if not data or 'username' not in data or 'password' not in data:
        return jsonify({'error': 'Username e password são obrigatórios'}), 400
    
    username = data['username']
    password = data['password']
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Busca usuário no banco
        cur.execute(
            'SELECT id, username, password_hash, nome FROM usuarios WHERE username = %s',
            (username,)
        )
        user = cur.fetchone()
        
        if not user:
            cur.close()
            conn.close()
            return jsonify({'error': 'Credenciais inválidas'}), 401
        
        # Verifica senha usando crypt do PostgreSQL
        cur.execute(
            'SELECT password_hash = crypt(%s, password_hash) AS password_match FROM usuarios WHERE username = %s',
            (password, username)
        )
        result = cur.fetchone()
        
        cur.close()
        conn.close()
        
        if result and result['password_match']:
            # Cria sessão (armazenada no Redis)
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['nome'] = user['nome']
            session['login_time'] = datetime.now().isoformat()
            session['login_hostname'] = request.headers.get('X-Server-Hostname', 'unknown')
            
            return jsonify({
                'success': True,
                'message': 'Login realizado com sucesso',
                'user': {
                    'username': user['username'],
                    'nome': user['nome']
                },
                'hostname': get_hostname(),
                'session_id': session.sid
            }), 200
        else:
            return jsonify({'error': 'Credenciais inválidas'}), 401
            
    except Exception as e:
        return jsonify({'error': f'Erro no servidor: {str(e)}'}), 500


@app.route('/api/perfil', methods=['GET'])
def get_perfil():
    """
    Endpoint protegido - retorna dados do usuário logado
    Requer sessão válida
    """
    if 'user_id' not in session:
        return jsonify({'error': 'Não autenticado'}), 401
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Busca dados atualizados do usuário
        cur.execute(
            'SELECT id, username, nome FROM usuarios WHERE id = %s',
            (session['user_id'],)
        )
        user = cur.fetchone()
        
        cur.close()
        conn.close()
        
        if not user:
            return jsonify({'error': 'Usuário não encontrado'}), 404
        
        return jsonify({
            'user': {
                'id': user['id'],
                'username': user['username'],
                'nome': user['nome']
            },
            'session_info': {
                'session_id': session.sid,
                'login_time': session.get('login_time'),
                'login_hostname': session.get('login_hostname'),
                'current_hostname': get_hostname()
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Erro no servidor: {str(e)}'}), 500


@app.route('/api/logout', methods=['POST'])
def logout():
    """Endpoint para fazer logout (limpa a sessão)"""
    if 'user_id' in session:
        username = session.get('username', 'unknown')
        session.clear()
        return jsonify({
            'success': True,
            'message': f'Logout realizado com sucesso para {username}'
        }), 200
    else:
        return jsonify({'error': 'Nenhuma sessão ativa'}), 400


@app.route('/api/session-info', methods=['GET'])
def session_info():
    """
    Endpoint para debug - mostra informações da sessão atual
    """
    if 'user_id' not in session:
        return jsonify({
            'authenticated': False,
            'hostname': get_hostname()
        })
    
    return jsonify({
        'authenticated': True,
        'session_id': session.sid,
        'user': {
            'username': session.get('username'),
            'nome': session.get('nome'),
        },
        'login_time': session.get('login_time'),
        'login_hostname': session.get('login_hostname'),
        'current_hostname': get_hostname()
    })


@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint não encontrado'}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Erro interno do servidor'}), 500


if __name__ == '__main__':
    # Para desenvolvimento
    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000)),
        debug=os.environ.get('FLASK_ENV') == 'development'
    )
