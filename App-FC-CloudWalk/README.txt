Arquitetura 

	Telegram -> OCR -> Postgres -> Grafana

Monitor de fraude

0 - Premissas

  Docker + Docker Compose instalados
  Conta Telegram
  Bot criado no @BotFather (com privacy mode desativado)
  Token do bot (HASH) configurada em .env (BOT_TOKEN)
  Adicionar bot a um grupo de teste

1- Como rodar

1.1 Configurar o.env

    BOT_TOKEN=HASH AQUI
    PG_HOST=postgres
    PG_PORT=5433      (Alterei a porta de 5432 para 5433 em toda aplicação)
    PG_DB=frauddb         (não alterar)
    PG_USER=frauduser     (não alterar)
    PG_PASSWORD=fraudpass (não alterar)

1.2 Subir containers

   docker compose up -d --build

2. Testar

    Enviar mensagens e imagens no grupo onde o BOT está (conferir a pasta com exemplos)
   
3. Visualizar no Grafana

	http://localhost:3000/
	Clicar em Dashboards na esquerda
	Clicar no Dashboard Monitor de fraudes
	Visualizar os Widgets de alertas e gráficos
	
	OBS: Alguns OCRs demoraram 15~60 segundos para aparecerem dependendo da imagem.

4. Finalizar e apagar tudo

	docker compose down -v
