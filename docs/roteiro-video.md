# Roteiro do vídeo

Previsão de cinco minutos. Grave a tela com sua voz e explique as decisões com suas palavras.

## 0:00–0:40 · Arquitetura

Mostre o Mermaid no README. Identifique gateway, Usuários, Inventário, Chamados, Notificações, bancos e Redis. Explique as consultas HTTP e a entrega de eventos.

## 0:40–1:10 · Inicialização

Com o `.env` preparado:

```bash
docker compose up --build -d --wait
docker compose ps
```

Mostre os seis contêineres saudáveis. Você pode construir as imagens antes para evitar uma espera longa durante o vídeo.

## 1:10–2:15 · Fluxo completo

Entre como Carla em `http://localhost:8000`. Abra um chamado com equipamento, atribua a um técnico, resolva e feche. Mostre prioridade, SLA e notificações. Atualize a página se o evento ainda estiver sendo processado.

## 2:15–2:55 · Segurança

Abra `http://localhost:8000/chamados` em outra aba: a navegação não envia o token da interface, então retorna 401. Saia de Carla, entre como Ana e mostre que o chamado de Carla não aparece. O filtro é aplicado na API.

## 2:55–3:20 · Bancos separados

```bash
docker compose exec usuarios ls -l /dados
docker compose exec inventario ls -l /dados
docker compose exec chamados ls -l /dados
docker compose exec notificacoes ls -l /dados
```

Mostre também os volumes no Compose. Cada serviço acessa somente seu arquivo.

## 3:20–4:10 · Falha do Inventário

Entre como Carla e selecione um equipamento. Sem atualizar a tela:

```bash
docker compose stop inventario
```

Tente abrir um chamado com o equipamento e mostre o erro. Atualize a tela: a lista de chamados continua aparecendo e o aviso do Inventário fica visível. A consulta de usuários também continua funcionando pelo Swagger.

```bash
docker compose start inventario
```

## 4:10–4:40 · O que mudou

Explique a diferença entre módulos no mesmo processo e serviços independentes. Comente os benefícios da separação e os custos das chamadas pela rede, falhas parciais e avisos assíncronos. A consulta a Usuários preserva o bloqueio de contas desativadas, mas cria uma dependência para operações autenticadas.

## 4:40–5:20 · Bônus

```bash
docker compose logs --tail=20 notificacoes
docker compose exec fila redis-cli XLEN eventos:chamados
```

Mostre `/saude`, o resultado de `pytest -q` e o workflow no GitHub. Explique que eventos pendentes são reenviados quando a fila retorna e que avisos duplicados são evitados.

## Entrega

Publique o vídeo como não listado no YouTube ou com acesso por link no Drive. Coloque o link real no início do README e envie ao professor os links do repositório e do vídeo.
