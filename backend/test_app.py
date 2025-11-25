"""
Testes Unitários para o Backend Flask
Trabalho 02 - Sistema Distribuído
"""
import pytest
import json
from unittest.mock import patch, MagicMock
from app import app, get_db_connection, get_hostname


@pytest.fixture
def client():
    """Cria um cliente de teste para a aplicação Flask"""
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'test-secret-key'
    
    with app.test_client() as client:
        yield client


@pytest.fixture
def mock_db():
    """Mock para conexão do banco de dados"""
    with patch('app.get_db_connection') as mock:
        yield mock


class TestHealthCheck:
    """Testes para o endpoint de health check"""
    
    def test_health_check_status(self, client):
        """Testa se o health check retorna status 200"""
        response = client.get('/health')
        assert response.status_code == 200
    
    def test_health_check_content(self, client):
        """Testa se o health check retorna os dados corretos"""
        response = client.get('/health')
        data = json.loads(response.data)
        
        assert 'status' in data
        assert data['status'] == 'healthy'
        assert 'hostname' in data
        assert 'timestamp' in data
    
    def test_health_check_json(self, client):
        """Testa se o health check retorna JSON"""
        response = client.get('/health')
        assert response.content_type == 'application/json'


class TestLogin:
    """Testes para o endpoint de login"""
    
    def test_login_sem_dados(self, client):
        """Testa login sem enviar dados"""
        response = client.post('/api/login')
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    def test_login_sem_username(self, client):
        """Testa login sem username"""
        response = client.post(
            '/api/login',
            data=json.dumps({'password': 'senha123'}),
            content_type='application/json'
        )
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    def test_login_sem_password(self, client):
        """Testa login sem password"""
        response = client.post(
            '/api/login',
            data=json.dumps({'username': 'joao.silva'}),
            content_type='application/json'
        )
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    @patch('app.get_db_connection')
    def test_login_usuario_inexistente(self, mock_db, client):
        """Testa login com usuário que não existe"""
        # Configurar mock
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = None
        mock_conn.cursor.return_value = mock_cursor
        mock_db.return_value = mock_conn
        
        response = client.post(
            '/api/login',
            data=json.dumps({
                'username': 'usuario_inexistente',
                'password': 'senha123'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 401
        data = json.loads(response.data)
        assert 'error' in data
        assert data['error'] == 'Credenciais inválidas'
    
    @patch('app.get_db_connection')
    def test_login_senha_incorreta(self, mock_db, client):
        """Testa login com senha incorreta"""
        # Configurar mock para retornar usuário mas senha errada
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        
        # Primeira chamada retorna o usuário
        # Segunda chamada retorna senha não corresponde
        mock_cursor.fetchone.side_effect = [
            {'id': 1, 'username': 'joao.silva', 'password_hash': 'hash', 'nome': 'João Silva'},
            {'password_match': False}
        ]
        mock_conn.cursor.return_value = mock_cursor
        mock_db.return_value = mock_conn
        
        response = client.post(
            '/api/login',
            data=json.dumps({
                'username': 'joao.silva',
                'password': 'senha_errada'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 401
        data = json.loads(response.data)
        assert 'error' in data
    
    @patch('app.get_db_connection')
    def test_login_sucesso(self, mock_db, client):
        """Testa login bem-sucedido"""
        # Configurar mock
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        
        # Primeira chamada retorna o usuário
        # Segunda chamada retorna senha correta
        mock_cursor.fetchone.side_effect = [
            {'id': 1, 'username': 'joao.silva', 'password_hash': 'hash', 'nome': 'João Silva'},
            {'password_match': True}
        ]
        mock_conn.cursor.return_value = mock_cursor
        mock_db.return_value = mock_conn
        
        response = client.post(
            '/api/login',
            data=json.dumps({
                'username': 'joao.silva',
                'password': 'senha123'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] is True
        assert 'user' in data
        assert data['user']['username'] == 'joao.silva'
        assert data['user']['nome'] == 'João Silva'
        assert 'session_id' in data


class TestPerfil:
    """Testes para o endpoint de perfil"""
    
    def test_perfil_sem_autenticacao(self, client):
        """Testa acesso ao perfil sem estar autenticado"""
        response = client.get('/api/perfil')
        assert response.status_code == 401
        data = json.loads(response.data)
        assert 'error' in data
        assert data['error'] == 'Não autenticado'
    
    @patch('app.get_db_connection')
    def test_perfil_com_autenticacao(self, mock_db, client):
        """Testa acesso ao perfil autenticado"""
        # Configurar mock
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {
            'id': 1,
            'username': 'joao.silva',
            'nome': 'João Silva'
        }
        mock_conn.cursor.return_value = mock_cursor
        mock_db.return_value = mock_conn
        
        # Simular sessão
        with client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['username'] = 'joao.silva'
            sess['nome'] = 'João Silva'
        
        response = client.get('/api/perfil')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'user' in data
        assert data['user']['username'] == 'joao.silva'
        assert 'session_info' in data


class TestLogout:
    """Testes para o endpoint de logout"""
    
    def test_logout_sem_sessao(self, client):
        """Testa logout sem sessão ativa"""
        response = client.post('/api/logout')
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    def test_logout_com_sessao(self, client):
        """Testa logout com sessão ativa"""
        # Simular sessão ativa
        with client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['username'] = 'joao.silva'
        
        response = client.post('/api/logout')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] is True
        assert 'joao.silva' in data['message']


class TestSessionInfo:
    """Testes para o endpoint de informações da sessão"""
    
    def test_session_info_sem_autenticacao(self, client):
        """Testa session-info sem estar autenticado"""
        response = client.get('/api/session-info')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['authenticated'] is False
        assert 'hostname' in data
    
    def test_session_info_com_autenticacao(self, client):
        """Testa session-info com autenticação"""
        # Simular sessão
        with client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['username'] = 'joao.silva'
            sess['nome'] = 'João Silva'
            sess['login_time'] = '2025-11-25T10:00:00'
            sess['login_hostname'] = 'http1'
        
        response = client.get('/api/session-info')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['authenticated'] is True
        assert data['user']['username'] == 'joao.silva'
        assert 'session_id' in data
        assert 'current_hostname' in data


class TestErrorHandlers:
    """Testes para os handlers de erro"""
    
    def test_404_not_found(self, client):
        """Testa resposta para endpoint inexistente"""
        response = client.get('/api/endpoint_inexistente')
        assert response.status_code == 404
        data = json.loads(response.data)
        assert 'error' in data


class TestHelperFunctions:
    """Testes para funções auxiliares"""
    
    def test_get_hostname(self):
        """Testa se get_hostname retorna uma string"""
        hostname = get_hostname()
        assert isinstance(hostname, str)
        assert len(hostname) > 0


class TestIntegration:
    """Testes de integração do fluxo completo"""
    
    @patch('app.get_db_connection')
    def test_fluxo_completo_login_perfil_logout(self, mock_db, client):
        """Testa fluxo completo: login → perfil → logout"""
        # Configurar mock
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        
        # Mock para login (2 chamadas)
        mock_cursor.fetchone.side_effect = [
            {'id': 1, 'username': 'joao.silva', 'password_hash': 'hash', 'nome': 'João Silva'},
            {'password_match': True},
            # Mock para perfil
            {'id': 1, 'username': 'joao.silva', 'nome': 'João Silva'}
        ]
        mock_conn.cursor.return_value = mock_cursor
        mock_db.return_value = mock_conn
        
        # 1. Login
        response = client.post(
            '/api/login',
            data=json.dumps({
                'username': 'joao.silva',
                'password': 'senha123'
            }),
            content_type='application/json'
        )
        assert response.status_code == 200
        
        # 2. Acessar perfil
        response = client.get('/api/perfil')
        assert response.status_code == 200
        
        # 3. Logout
        response = client.post('/api/logout')
        assert response.status_code == 200
        
        # 4. Tentar acessar perfil após logout
        response = client.get('/api/perfil')
        assert response.status_code == 401


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
