"""Uma sessão entre dois participantes. A interface só acessa as filas."""

import json
import queue
import socket
import threading
import time

from src.utils import criar_socket


def pacote(tipo, valor=""):
    return (json.dumps([tipo, valor], ensure_ascii=False) + "\n").encode()


def ler(dados):
    if len(dados) > 4096:
        raise ValueError
    item = json.loads(dados)
    if (
        not isinstance(item, list)
        or len(item) != 2
        or not all(isinstance(v, str) for v in item)
    ):
        raise ValueError
    return item


class Sessao(threading.Thread):
    def __init__(self, nome, protocolo, porta, ip=None):
        super().__init__(daemon=True)
        self.nome, self.protocolo = nome, protocolo
        self.porta, self.ip = porta, ip
        self.eventos = queue.Queue()
        self.saida = queue.Queue()
        self.parar = threading.Event()
        self.pronto = threading.Event()

    def fechar(self):
        self.parar.set()
        self.join(timeout=0.4)

    def run(self):
        try:
            with criar_socket(self.protocolo) as sock:
                if self.ip is None:
                    if self.protocolo == "TCP":
                        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    sock.bind(("", self.porta))
                    self.porta = sock.getsockname()[1]
                    if self.protocolo == "TCP":
                        sock.listen(1)
                    self.pronto.set()
                    self.eventos.put(("estado", "Aguardando participante"))
                    sock.settimeout(0.15)
                    while not self.parar.is_set():
                        try:
                            if self.protocolo == "TCP":
                                conn, _ = sock.accept()
                                with conn:
                                    self.conversar(conn)
                                return
                            data, addr = sock.recvfrom(4097)
                            if data.startswith(b'["oi",'):
                                sock.connect(addr)
                                self.conversar(sock, data)
                                return
                        except TimeoutError:
                            continue
                else:
                    sock.settimeout(4)
                    sock.connect((self.ip, self.porta))
                    self.conversar(sock)
        except (OSError, ValueError, RecursionError) as exc:
            self.eventos.put(("erro", str(exc) or "Mensagem inválida"))
        finally:
            self.eventos.put(("fim", "Conversa encerrada"))

    def conversar(self, sock, primeiro=None):
        udp = self.protocolo == "UDP"
        sock.settimeout(0.06)
        enviar = sock.send if udp else sock.sendall
        enviar(pacote("oi", self.nome))
        buffer = b""
        nome = None
        ultimo = pulso = time.monotonic()
        while not self.parar.is_set():
            agora = time.monotonic()
            if agora - ultimo > (16 if nome else 6):
                raise ConnectionError("O outro participante não respondeu")
            if agora - pulso > (4 if nome else 1):
                enviar(pacote("pulso") if nome else pacote("oi", self.nome))
                pulso = agora
            if nome:
                try:
                    texto = self.saida.get_nowait()
                except queue.Empty:
                    pass
                else:
                    enviar(pacote("msg", texto))
                    self.eventos.put(("enviado", texto))
            try:
                parte = primeiro or sock.recv(4097)
                primeiro = None
            except TimeoutError:
                continue
            if not parte:
                return
            if udp:
                blocos = [parte]
            else:
                blocos = (buffer + parte).split(b"\n")
                buffer = blocos.pop()
                if len(buffer) > 4096:
                    raise ValueError("Mensagem longa demais")
            for bloco in blocos:
                tipo, valor = ler(bloco)
                ultimo = time.monotonic()
                if tipo == "fim":
                    return
                if tipo == "oi" and 0 < len(valor.strip()) <= 20:
                    if nome is None:
                        nome = valor
                        self.eventos.put(("contato", nome))
                    elif udp and self.ip is None:
                        enviar(pacote("oi", self.nome))
                if nome and tipo == "msg" and 0 < len(valor) <= 280:
                    self.eventos.put(("recebido", valor))
        enviar(pacote("fim"))
