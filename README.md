# HelpDesk TI · Microsserviços

**Vídeo de demonstração:** https://youtu.be/N4l9yQRgNtM

## Execução

Com Python 3.12 ou superior e Docker Desktop instalado e iniciado:

```bash
python configurar.py
docker compose up --build
```

O primeiro comando configura o `.env` com uma chave JWT aleatória. Também é possível copiar `.env.example` para `.env` e definir `JWT_SEGREDO` com pelo menos 32 caracteres. Esse arquivo não deve ser versionado.

- Interface: http://localhost:8000
- Documentação da API: http://localhost:8000/docs
- Saúde dos serviços: http://localhost:8000/saude

Para executar em segundo plano:

```bash
docker compose up --build -d --wait
docker compose ps
```

Para encerrar mantendo os dados nos volumes:

```bash
docker compose down
```

## Acesso

Com `DADOS_EXEMPLO=1`, as contas abaixo são criadas no primeiro início. A senha padrão é `Helpdesk2026`, definida em `SENHA_EXEMPLO`.

| E-mail | Perfil |
|---|---|
| admin@empresa.com | Administrador |
| carla@empresa.com | Técnico |
| diego@empresa.com | Técnico |
| ana@empresa.com | Solicitante |
| bruno@empresa.com | Solicitante |

Solicitantes acessam apenas seus próprios chamados e notificações. Técnicos podem cadastrar equipamentos, atribuir chamados e alterar o status. Somente administradores cadastram usuários.

O fluxo do chamado é aberto, em atendimento, resolvido e fechado. O solicitante pode fechar ou reabrir um chamado resolvido. Os prazos de SLA são 4 horas para prioridade crítica, 8 para alta, 24 para média e 72 para baixa.

## Arquitetura

```mermaid
flowchart TB
    Tela[Interface do HelpDesk] --> Gateway[API Gateway · porta 8000]
    Gateway --> Usuarios[Usuários e login]
    Gateway --> Inventario[Inventário]
    Gateway --> Chamados[Chamados]
    Gateway --> Notificacoes[Notificações]
    Inventario -->|HTTP · autenticação| Usuarios
    Chamados -->|HTTP · autenticação e técnico| Usuarios
    Chamados -->|HTTP · equipamento| Inventario
    Notificacoes -->|HTTP · autenticação| Usuarios
    Usuarios --> BU[(usuarios.db)]
    Inventario --> BI[(inventario.db)]
    Chamados --> BC[(chamados.db e eventos pendentes)]
    Chamados -->|eventos| Fila[Redis Streams]
    Fila --> Notificacoes
    Notificacoes --> BN[(notificacoes.db)]
```

Cada serviço tem sua aplicação, Dockerfile e volume de dados. Apenas o gateway publica a porta 8000. As demais conexões usam a rede interna do Docker Compose.

| Serviço | Rotas | Volume |
|---|---|---|
| Usuários | `/auth/*`, `/usuarios*` | `usuarios_dados` |
| Inventário | `/ativos*` | `inventario_dados` |
| Chamados | `/chamados*` | `chamados_dados` |
| Notificações | `/notificacoes*` | `notificacoes_dados` |
| Redis | Sem rota pública | `fila_dados` |

## Decisões

- FastAPI, SQLAlchemy e as regras de negócio foram aproveitados do projeto original.
- Cada serviço utiliza um arquivo SQLite em seu próprio volume. Não há acesso a bancos de outros serviços nem chaves estrangeiras entre eles. Comentários e chamados continuam relacionados dentro do mesmo banco.
- O login fica em Usuários. Todos os serviços validam o JWT e consultam a situação atual da conta para impedir o acesso de usuários desativados. Por isso, operações autenticadas dependem de Usuários disponível.
- Chamados consulta o técnico e o equipamento por HTTP, repassando o token. As chamadas internas têm timeout de 2 segundos; o gateway aguarda até 7 segundos. Indisponibilidade retorna 503.
- A pasta `comum/` reúne código de autenticação, conexão HTTP e proteção das requisições. Cada imagem recebe sua própria cópia.
- A alteração do chamado e seu evento são gravados na mesma transação. Os eventos pendentes são publicados no Redis por uma rotina em segundo plano, com nova tentativa quando a fila retorna.
- Notificações processa `ChamadoAberto`, `ChamadoAtribuido` e `ChamadoResolvido`. O evento só é confirmado após a gravação do aviso. O identificador único impede duplicações.
- Usuários e equipamentos de exemplo são criados em seus respectivos serviços. Chamados começa vazio, sem depender de IDs externos durante a inicialização.

As proteções de acesso e configuração estão descritas em [SECURITY.md](SECURITY.md).

## Testes

Crie um ambiente virtual:

```bash
python -m venv .venv
```

Ative com `.venv\Scripts\Activate.ps1` no PowerShell ou `source .venv/bin/activate` no Linux. Depois:

```bash
pip install -r requirements-dev.txt
pytest -q
pip-audit -r requirements.txt
```

Os testes usam bancos separados e uma fila em memória. Cobrem o fluxo dos chamados, SLA, permissões, autenticação, isolamento dos bancos, comunicação HTTP e recuperação dos eventos. Os grupos ficam em `tests/usuarios`, `tests/inventario`, `tests/chamados`, `tests/notificacoes`, `tests/gateway` e `tests/seguranca`.

Com os contêineres em execução:

```bash
python scripts/verificar.py
```

Para incluir a parada e recuperação dos serviços:

```bash
python scripts/verificar.py --falhas
```

A integração utiliza as contas de exemplo e cria chamados e equipamentos de teste. O GitHub Actions executa os testes por serviço, a auditoria das dependências e a integração com Docker.
