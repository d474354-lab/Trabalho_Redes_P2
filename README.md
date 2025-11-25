# Sistema Distribuído com Round Robin DNS

Sistema web distribuído com balanceamento de carga usando Round Robin DNS, demonstrando arquitetura de múltiplos servidores.

## Arquitetura

```
Cliente → DNS (Round Robin) → HTTP1/HTTP2/HTTP3 (Nginx) → Backend (Flask) → PostgreSQL + Redis
```

**5 Máquinas Virtuais:**
- **VM1 (DNS):** `192.168.122.82` - BIND9
- **VM2 (HTTP1):** `192.168.122.83` - Nginx
- **VM3 (HTTP2):** `192.168.122.84` - Nginx
- **VM4 (HTTP3):** `192.168.122.85` - Nginx
- **VM5 (Backend):** `192.168.122.86` - Flask + PostgreSQL + Redis

## Instalação

### VM1 - DNS Server

```bash
sudo apt update && sudo apt install bind9 -y
sudo cp dns/named.conf.local /etc/bind/named.conf.local
sudo mkdir -p /etc/bind/zones
sudo cp dns/db.meutrabalho.com.br /etc/bind/zones/
sudo cp dns/01-netcfg.yaml /etc/netplan/01-netcfg.yaml
sudo netplan apply
sudo systemctl restart bind9
```

### VMs 2, 3, 4 - Servidores HTTP

**Em cada servidor (ajuste http1/http2/http3 conforme a VM):**

```bash
sudo apt update && sudo apt install nginx -y

# Para VM2 (HTTP1):
sudo cp http1/nginx.conf /etc/nginx/nginx.conf
sudo cp http1/index.html /usr/share/nginx/html/index.html
sudo cp http1/01-netcfg.yaml /etc/netplan/01-netcfg.yaml

# Para VM3 (HTTP2):
sudo cp http2/nginx.conf /etc/nginx/nginx.conf
sudo cp http2/index.html /usr/share/nginx/html/index.html
sudo cp http2/01-netcfg.yaml /etc/netplan/01-netcfg.yaml

# Para VM4 (HTTP3):
sudo cp http3/nginx.conf /etc/nginx/nginx.conf
sudo cp http3/index.html /usr/share/nginx/html/index.html
sudo cp http3/01-netcfg.yaml /etc/netplan/01-netcfg.yaml

sudo netplan apply
sudo systemctl restart nginx
```

### VM5 - Backend

```bash
sudo apt update && sudo apt install python3 python3-pip postgresql redis-server -y

# Configurar rede
sudo cp backend/01-netcfg.yaml /etc/netplan/01-netcfg.yaml
sudo netplan apply

# Criar banco de dados
sudo -u postgres psql << EOF
CREATE DATABASE trabalho_redes;
CREATE USER backend_user WITH PASSWORD 'senha123';
GRANT ALL PRIVILEGES ON DATABASE trabalho_redes TO backend_user;
EOF

# Executar script de inicialização do banco
sudo -u postgres psql trabalho_redes < backend/init_db.sql

# Instalar aplicação
sudo mkdir -p /opt/backend
sudo cp backend/app.py /opt/backend/
sudo cp backend/requirements.txt /opt/backend/
cd /opt/backend
sudo pip3 install -r requirements.txt

# Criar arquivo .env
sudo tee /opt/backend/.env << EOF
DATABASE_URL=postgresql://backend_user:senha123@localhost/trabalho_redes
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=$(openssl rand -hex 32)
FLASK_ENV=production
EOF

# Configurar serviço
sudo cp backend/backend.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable backend.service
sudo systemctl start backend.service
```

## Funcionamento

1. **DNS Round Robin:** Distribui requisições entre os 3 servidores HTTP
2. **Nginx:** Serve arquivos estáticos e faz proxy para o backend
3. **Backend Flask:** API REST com autenticação
4. **Redis:** Armazena sessões compartilhadas
5. **PostgreSQL:** Banco de dados de usuários

## Testes

### Testar DNS Round Robin

```bash
for i in {1..6}; do dig @192.168.122.82 www.meutrabalho.com.br +short; done
```

### Testar Aplicação

Acesse no navegador: `http://www.meutrabalho.com.br`

**Usuários de teste:**
- `joao.silva` / `senha123`
- `maria.santos` / `senha123`

### Verificar Serviços

```bash
# DNS
sudo systemctl status bind9

# Nginx (em cada servidor HTTP)
sudo systemctl status nginx

# Backend
sudo systemctl status backend.service
sudo systemctl status redis-server
sudo systemctl status postgresql
```

## Estrutura

```
trabalho_redes/
├── backend/          # Backend Flask (VM5)
│   ├── app.py
│   ├── requirements.txt
│   ├── backend.service
│   ├── init_db.sql
│   └── 01-netcfg.yaml
├── dns/              # DNS Server (VM1)
│   ├── named.conf.local
│   ├── db.meutrabalho.com.br
│   └── 01-netcfg.yaml
├── http1/            # Servidor HTTP 1 (VM2)
│   ├── nginx.conf
│   ├── index.html
│   └── 01-netcfg.yaml
├── http2/            # Servidor HTTP 2 (VM3)
│   ├── nginx.conf
│   ├── index.html
│   └── 01-netcfg.yaml
└── http3/            # Servidor HTTP 3 (VM4)
    ├── nginx.conf
    ├── index.html
    └── 01-netcfg.yaml
```

## Solução de Problemas

**DNS não resolve:**
```bash
sudo systemctl restart bind9
sudo named-checkzone meutrabalho.com.br /etc/bind/zones/db.meutrabalho.com.br
```

**Nginx erro:**
```bash
sudo nginx -t
sudo systemctl restart nginx
```

**Backend não inicia:**
```bash
sudo journalctl -u backend.service -f
```

**Sessões não persistem:**
```bash
redis-cli ping
sudo systemctl restart redis-server
```

## Recursos

- Round Robin DNS para balanceamento
- Sessões compartilhadas com Redis
- Proxy reverso com Nginx
- API REST com Flask
- Interface web responsiva

---

**Trabalho Acadêmico - Redes de Computadores**
