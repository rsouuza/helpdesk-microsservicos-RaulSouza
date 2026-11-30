# HelpDesk TI · Microsserviços

**Vídeo de demonstração:** pendente de gravação. Substituir este texto pelo link do YouTube não listado ou do Google Drive antes da entrega.

Sistema de chamados de TI em Python e FastAPI. Usuários, Inventário, Chamados e Notificações rodam em serviços separados. A interface usa preto, verde e detalhes em branco e continua disponível em `http://localhost:8000` pelo gateway.

## Como rodar

Tenha o Docker Desktop iniciado. Na primeira execução, gere o `.env` com uma chave aleatória:

```bash
python configurar.py
```

Depois, todos os serviços e bancos sobem com um comando:

```bash
docker compose up --build
```

Para executar em segundo plano e conferir os contêineres:

```bash
docker compose up --build -d --wait
docker compose ps
```

- Interface: http://localhost:8000
- Swagger com as APIs dos serviços: http://localhost:8000/docs
- Saúde dos serviços: http://localhost:8000/saude

O `.env` fica fora do Git. Para configurar manualmente, copie `.env.example` para `.env` e preencha `JWT_SEGREDO` com pelo menos 32 caracteres aleatórios. A chave precisa ser a mesma nos serviços.

## Contas de exemplo

Com `DADOS_EXEMPLO=1`, o primeiro início cria as contas abaixo. A senha padrão é `Helpdesk2026`, definida em `SENHA_EXEMPLO`.

| E-mail | Perfil |
|---|---|
| admin@empresa.com | Administrador |
| carla@empresa.com | Técnica |
| diego@empresa.com | Técnico |
| ana@empresa.com | Solicitante |
| bruno@empresa.com | Solicitante |

Carla pode abrir, atribuir, resolver e fechar chamados. Ana e Bruno só acessam seus próprios chamados e notificações. O solicitante pode fechar ou reabrir seu chamado resolvido. Apenas administradores criam usuários.

Usuários e equipamentos de exemplo são criados em seus próprios serviços. O banco de Chamados começa vazio, sem depender de IDs de outros bancos na inicialização.

## Arquitetura

```mermaid
flowchart TB
    Tela[Interface do HelpDesk] --> Gateway[API Gateway · porta 8000]
    Gateway --> Usuarios[Usuários e login]
    Gateway --> Inventario[Inventário]
    Gateway --> Chamados[Chamados]
    Gateway --> Notificacoes[Notificações]
    Inventario -->|HTTP · conferir usuário| Usuarios
    Chamados -->|HTTP · conferir usuário e técnico| Usuarios
    Chamados -->|HTTP · conferir equipamento| Inventario
    Notificacoes -->|HTTP · conferir usuário| Usuarios
    Usuarios --> BU[(usuarios.db)]
    Inventario --> BI[(inventario.db)]
    Chamados --> BC[(chamados.db e eventos pendentes)]
    Chamados -->|publicar eventos| Fila[Redis Streams]
    Fila -->|consumir e confirmar| Notificacoes
    Notificacoes --> BN[(notificacoes.db)]
```

Cada serviço possui `main.py`, `Dockerfile`, dependências e banco próprios. Somente o gateway publica uma porta no computador. Os contêineres se comunicam pela rede interna usando os nomes dos serviços.

| Serviço | Rotas pelo gateway | Volume e banco |
|---|---|---|
| Usuários | `/auth/*`, `/usuarios*` | `usuarios_dados`: `/dados/usuarios.db` |
| Inventário | `/ativos*` | `inventario_dados`: `/dados/inventario.db` |
| Chamados | `/chamados*` | `chamados_dados`: `/dados/chamados.db` |
| Notificações | `/notificacoes*` | `notificacoes_dados`: `/dados/notificacoes.db` |
| Fila | Sem rota pública | `fila_dados`: persistência AOF do Redis |

## Decisões

- Mantive FastAPI, SQLAlchemy e a interface original. As regras de SLA, status, comentários e permissões foram preservadas.
- Usei SQLite com um arquivo e um volume por serviço. Nenhum serviço monta o banco de outro. Os IDs externos continuam nos chamados, sem chaves estrangeiras entre bancos. A referência de comentários para chamados permanece no mesmo banco.
- O login fica em Usuários. Cada serviço confere a assinatura e a validade do JWT. Os outros serviços também consultam `/auth/eu` por HTTP para manter o bloqueio de contas desativadas. Isso evita copiar o cadastro, mas torna Usuários necessário para operações autenticadas.
- As chamadas internas têm timeout de 2 segundos e repassam o token recebido. O gateway aguarda até 7 segundos para receber o erro tratado pelo serviço de destino. Falhas retornam 503 com mensagem em português.
- `comum/` contém autenticação, conexão HTTP e proteções compartilhadas como código. Cada imagem recebe sua cópia; essa pasta não representa um serviço ou banco compartilhado.
- Chamados salva a alteração e seu evento na mesma transação. Uma rotina publica os eventos pendentes no Redis Streams e tenta novamente se a fila estiver indisponível. Assim, abrir chamados não depende de Notificações nem do Redis estarem disponíveis.
- Notificações consome `ChamadoAberto`, `ChamadoAtribuido` e `ChamadoResolvido`. Confirma cada evento depois de gravar o aviso e usa um identificador único para impedir duplicação. Os avisos chegam de forma assíncrona.
- Cada serviço possui `/saude`. O gateway mostra quais estão disponíveis e informa estado degradado quando algum cai.

## Estrutura

```text
comum/
gateway/
  web/
servicos/
  usuarios/
  inventario/
  chamados/
  notificacoes/
tests/
  usuarios/
  inventario/
  chamados/
  notificacoes/
  gateway/
  seguranca/
scripts/verificar.py
configurar.py
docker-compose.yml
```

## Testes

Com Python 3.12 ou mais recente, crie um ambiente virtual e instale as dependências:

```bash
python -m venv .venv
```

Ative com `.venv\Scripts\Activate.ps1` no PowerShell ou `source .venv/bin/activate` no Linux. Depois:

```bash
pip install -r requirements-dev.txt
pytest -q
pip-audit -r requirements.txt
```

Cada serviço usa um banco de teste separado. A fila é simulada em memória. Os testes verificam o fluxo de chamados, SLA, permissões, tokens inválidos, usuários desativados, limites de entrada, isolamento dos bancos, repasse do token, timeout e recuperação dos eventos.

É possível executar um grupo com `pytest -q tests/usuarios`, trocando a pasta por `inventario`, `chamados`, `notificacoes`, `gateway` ou `seguranca`.

Com os contêineres em execução, a integração usa HTTP real:

```bash
python scripts/verificar.py
```

Para também parar e recuperar Inventário, Usuários, Notificações e Redis:

```bash
python scripts/verificar.py --falhas
```

Essa verificação exige as contas de exemplo e cria equipamentos e chamados de teste. Os testes por grupo, a auditoria e a integração Docker estão configurados no GitHub Actions.

## Demonstrar falhas e os bancos

Com um equipamento selecionado no formulário, execute:

```bash
docker compose stop inventario
```

A lista de usuários e os chamados continuam disponíveis. Abrir um chamado com equipamento retorna 503; sem equipamento, continua permitido. Depois:

```bash
docker compose start inventario
```

Confira os arquivos diferentes em cada serviço:

```bash
docker compose exec usuarios ls -l /dados
docker compose exec inventario ls -l /dados
docker compose exec chamados ls -l /dados
docker compose exec notificacoes ls -l /dados
```

Veja os eventos chegando e o tamanho da fila:

```bash
docker compose logs -f notificacoes
docker compose exec fila redis-cli XLEN eventos:chamados
```

Um serviço pode iniciar isolado com `docker compose up -d usuarios`, por exemplo. Os outros serviços precisam de Usuários disponível para operações autenticadas.

Para encerrar sem apagar os dados:

```bash
docker compose down
```

Veja [SECURITY.md](SECURITY.md) e o [roteiro do vídeo](docs/roteiro-video.md).
