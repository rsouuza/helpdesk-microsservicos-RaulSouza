# Segurança

As rotas de negócio exigem `Authorization: Bearer <token>`. Login, saúde, tela e documentação são públicos. A documentação pode ser desativada com `DOCS=0`.

- Cada serviço valida o JWT com HS256, emissor fixo, validade e campos obrigatórios. O segredo vem de `JWT_SEGREDO` no `.env`, com pelo menos 32 caracteres. Não há segredo padrão no código.
- A conta precisa existir e estar ativa. Os serviços consultam Usuários por HTTP com o token recebido. As permissões usam o perfil atual do cadastro.
- Solicitantes só acessam os próprios chamados e avisos. Um chamado alheio retorna 404. O solicitante do chamado e o autor do comentário vêm da autenticação.
- Senhas são guardadas com scrypt e sal aleatório. A API não devolve senhas nem hashes. A lista pública de usuários não mostra e-mails.
- O login bloqueia tentativas depois de cinco falhas para o mesmo e-mail e endereço. O gateway descarta cabeçalhos de encaminhamento recebidos do cliente. O controle atual fica na memória de Usuários.
- Campos extras são recusados e textos têm tamanho limitado. O corpo HTTP tem limite de 64 KB, inclusive sem `Content-Length`.
- A interface escapa o texto recebido antes de inseri-lo no HTML. As respostas incluem CSP e cabeçalhos de proteção. Respostas autenticadas e login usam `Cache-Control: no-store`.
- Cada banco fica em um volume exclusivo. Só o gateway publica `127.0.0.1:8000`; os serviços e o Redis ficam na rede interna.
- As aplicações rodam sem privilégios, com sistema de arquivos somente leitura e sem capacidades adicionais. Apenas o volume de dados e `/tmp` permitem escrita.
- Chamadas HTTP têm timeout e repassam o token. Falhas retornam 503 sem expor detalhes do banco.
- Eventos são salvos na transação do chamado. O consumidor confirma depois da gravação e impede notificações duplicadas.
- O GitHub Actions executa os testes de segurança e a auditoria com `pip-audit`.

## Uso fora da atividade

Use chave exclusiva, HTTPS, `DADOS_EXEMPLO=0` e `DOCS=0`. As contas de demonstração possuem senha conhecida.

Para várias instâncias de Usuários, compartilhe o armazenamento do limite de tentativas. Para escalar os bancos, use PostgreSQL separado por serviço e configure backups. A fila considera uma instância consumidora de Notificações; várias consumidoras exigem nomes distintos e recuperação dos eventos pendentes de consumidores inativos.

Não inclua segredos ou tokens em commits, capturas de tela ou vídeos. Comunique problemas de segurança diretamente ao professor.
