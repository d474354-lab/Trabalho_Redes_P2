-- Script de inicialização do banco de dados
-- Trabalho 02 - Arquitetura de Aplicação Distribuída

-- Cria extensão pgcrypto para hash de senha
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Cria tabela de usuários
CREATE TABLE IF NOT EXISTS usuarios (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    nome VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insere 2 usuários de teste
-- Senha para ambos: "senha123"
-- Usando bcrypt do PostgreSQL (compatível com Werkzeug)

INSERT INTO usuarios (username, password_hash, nome) VALUES 
    ('joao.silva', crypt('senha123', gen_salt('bf')), 'João da Silva'),
    ('maria.santos', crypt('senha123', gen_salt('bf')), 'Maria dos Santos')
ON CONFLICT (username) DO NOTHING;

-- Verifica se os usuários foram inseridos
SELECT id, username, nome, created_at FROM usuarios;
