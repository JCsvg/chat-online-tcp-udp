# Chat Online TCP/UDP

Projeto de Redes I da UEL, desenvolvido em equipe no [repositório da disciplina](https://github.com/rodrigomacedo-sjr/redes-uel). A interface em Pygame permite que duas pessoas na mesma rede troquem mensagens por TCP ou UDP.

| Configuração da sala | Conversa por TCP |
| :---: | :---: |
| ![Configuração da sala](imagens/readme/chat-entrada.webp) | ![Conversa por TCP](imagens/readme/chat-tcp.webp) |

<details>
<summary>Ver a mesma conversa por UDP</summary>

![Ver a mesma conversa por UDP](imagens/readme/chat-udp.webp)

</details>

## Ferramentas usadas

| Ferramenta | Uso no projeto |
| --- | --- |
| Python e Pygame 2.6.1 | Formulário de conexão, lista de participantes e mensagens. |
| socket | Comunicação por TCP ou UDP entre os dois computadores. |
| JSON | Codificação das mensagens. |
| threading e queue | Troca de eventos entre a conexão de rede e a janela do chat. |

## Executar o chat

Use Python 3.10 ou superior. Na raiz do projeto, execute em Bash.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

## Testar com duas janelas

1. Na primeira janela, informe seu nome, selecione **Criar sala**, escolha **TCP** e use a porta `9000`.
2. Em outro terminal na mesma pasta, execute `.venv/bin/python main.py`. Escolha **Entrar**, use outro nome e informe `127.0.0.1`, o mesmo protocolo e a mesma porta.
3. Envie uma mensagem em cada direção. Saia da sala nas duas janelas e repita o teste com **UDP**.

Para usar dois computadores, abra uma janela em cada um e substitua `127.0.0.1` pelo IP local de quem criou a sala. Use uma rede de confiança. As mensagens trafegam sem criptografia.

## Testes automatizados

Com o ambiente virtual ativo, execute `python -m unittest -v` na raiz. Os testes cobrem conversas por TCP e UDP e o recebimento de mensagens TCP em partes.
