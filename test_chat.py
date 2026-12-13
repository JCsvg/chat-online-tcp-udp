import queue
import socket
import unittest

from rede import Sessao, pacote


class Conversa(unittest.TestCase):
    def esperar(self, session, tipo):
        while True:
            try:
                event, value = session.eventos.get(timeout=3)
            except queue.Empty:
                self.fail(f"Faltou {tipo}")
            self.assertNotEqual(event, "erro", value)
            if event == tipo:
                return value

    def sala(self, protocolo):
        a = Sessao("João", protocolo, 0)
        a.start()
        self.addCleanup(a.fechar)
        self.assertTrue(a.pronto.wait(2))
        return a

    def conversar(self, protocolo):
        a = self.sala(protocolo)
        b = Sessao("Lia", protocolo, a.porta, "127.0.0.1")
        b.start()
        self.addCleanup(b.fechar)
        self.assertEqual(self.esperar(a, "contato"), "Lia")
        self.assertEqual(self.esperar(b, "contato"), "João")
        for x, y in [(a, b), (b, a)]:
            for texto in ("Olá!", "Ação e coração", "á" * 280):
                x.saida.put(texto)
                self.assertEqual(self.esperar(y, "recebido"), texto)
        b.fechar()
        self.esperar(a, "fim")

    def test_tcp(self):
        self.conversar("TCP")

    def test_udp(self):
        self.conversar("UDP")

    def test_tcp_fragmentado(self):
        a = self.sala("TCP")
        with socket.create_connection(("127.0.0.1", a.porta), 2) as sock:
            sock.sendall(pacote("oi", "Lia") + b'["msg", "ol')
            self.esperar(a, "contato")
            sock.sendall('á"]\n'.encode() + pacote("msg", "tudo bem?"))
            self.assertEqual(self.esperar(a, "recebido"), "olá")
            self.assertEqual(self.esperar(a, "recebido"), "tudo bem?")
