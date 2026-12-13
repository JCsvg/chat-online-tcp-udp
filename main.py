import ipaddress
import queue
from datetime import datetime
from functools import lru_cache

import pygame as pg

from rede import Sessao

TITLE = "Chat Online TCP/UDP"
INK = "#F4F3FA"
DIM = "#ABAABD"
PANEL = "#1D1E2C"
BG = "#141520"
LINE = "#363749"
MINT = "#76E5BD"
LILAC = "#B5A4FF"
DARK = "#16132C"


@lru_cache(None)
def fonte(size, bold=False):
    return pg.font.SysFont("DejaVu Sans,Arial", size, bold)


@lru_cache(maxsize=600)
def quebrar(msg, limite):
    f = fonte(16)
    linhas = []
    while f.size(msg)[0] > limite:
        fim = 1
        while fim < len(msg) and f.size(msg[: fim + 1])[0] <= limite:
            fim += 1
        espaco = msg.rfind(" ", 1, fim + 1)
        corte = espaco if espaco > 0 else fim
        linhas.append(msg[:corte])
        msg = msg[corte:].lstrip()
    linhas.append(msg)
    return linhas


class Chat:
    def __init__(self):
        pg.init()
        self.screen = pg.display.set_mode((1060, 700), pg.RESIZABLE)
        pg.display.set_caption(TITLE)
        pg.key.start_text_input()
        pg.key.set_repeat(420, 36)
        self.data = {"nome": "", "ip": "127.0.0.1", "porta": "9000", "texto": ""}
        self.campo = "nome"
        self.modo = "Criar sala"
        self.protocolo = "TCP"
        self.sessao = None
        self.contato = ""
        self.historico = []
        self.estado = "Desconectado"
        self.erro = ""
        self.scroll = self.max_scroll = 0
        self.areas = {}
        self.ativo = True

    def txt(self, valor, x, y, tam=16, cor=INK, forte=False, centro=False):
        img = fonte(tam, forte).render(valor, True, cor)
        self.screen.blit(img, img.get_rect(center=(x, y)) if centro else (x, y))

    def box(self, rect, color, raio=12, borda=None):
        pg.draw.rect(self.screen, color, rect, border_radius=raio)
        if borda:
            pg.draw.rect(self.screen, borda, rect, 1, border_radius=raio)

    def button(self, key, rect, label, cor=PANEL, fg=INK):
        r = pg.Rect(rect)
        self.areas[key] = r
        if r.collidepoint(pg.mouse.get_pos()):
            cor = pg.Color(cor).lerp(pg.Color("white"), 0.09)
        self.box(r, cor, 10)
        self.txt(label, *r.center, 15, fg, True, True)

    def campo_texto(self, key, r, hint):
        self.areas[key] = pg.Rect(r)
        x, y, w, h = r
        ativo = self.campo == key
        self.box(r, BG, 10, LILAC if ativo else LINE)
        s = self.data[key]
        f = fonte(16)
        while f.size(s)[0] > w - 38:
            s = s[1:]
        self.txt(s or hint, x + 15, y + h // 2 - 10, 16, INK if s else DIM)
        if ativo and pg.time.get_ticks() % 1000 < 550:
            cx = x + 15 + f.size(s)[0]
            pg.draw.line(self.screen, LILAC, (cx, y + 12), (cx, y + h - 12), 2)

    def conectar(self):
        nome = self.data["nome"].strip()
        if not nome:
            self.erro = "Digite seu nome."
            self.campo = "nome"
            return
        ip = None
        if self.modo == "Entrar":
            try:
                ip = str(ipaddress.IPv4Address(self.data["ip"]))
            except ValueError:
                self.erro = "Confira o endereço IPv4."
                return
        porta = int(self.data["porta"] or 0)
        if not 1 <= porta <= 65535:
            self.erro = "Use uma porta de 1 a 65535."
            return
        self.erro = ""
        self.estado = "Conectando..."
        self.campo = "texto"
        self.historico.clear()
        self.scroll = 0
        self.sessao = Sessao(nome, self.protocolo, porta, ip)
        self.sessao.start()

    def sair(self):
        if self.sessao:
            self.sessao.fechar()
        self.sessao = None
        self.contato = ""
        self.data["texto"] = ""
        self.campo = "nome"
        self.estado = "Desconectado"

    def atualizar(self):
        while self.sessao:
            try:
                evento, valor = self.sessao.eventos.get_nowait()
            except queue.Empty:
                return
            if evento == "contato":
                self.contato = valor
                self.estado = "Conectado"
            elif evento == "estado":
                self.estado = valor
            elif evento == "erro":
                self.erro = "Falha de conexão. Confira IP, porta e protocolo."
            elif evento == "fim":
                self.estado = self.erro or valor
                return
            elif evento in ("recebido", "enviado"):
                self.historico.append(
                    (evento == "enviado", valor, datetime.now().strftime("%H:%M"))
                )
                del self.historico[:-300]
                self.scroll = 0

    def acao(self, key):
        if key in self.data:
            self.campo = key
        elif key in ("TCP", "UDP"):
            self.protocolo = key
        elif key in ("Entrar", "Criar sala"):
            self.modo = key
            self.erro = ""
            self.campo = "nome"
        elif key == "sair":
            self.sair()
        elif key == "ok":
            if not self.sessao:
                self.conectar()
            elif self.estado == "Conectado" and self.data["texto"].strip():
                self.sessao.saida.put(self.data["texto"].strip())
                self.data["texto"] = ""

    def evento(self, e):
        if e.type == pg.QUIT:
            self.ativo = False
        elif e.type == pg.VIDEORESIZE:
            if e.w < 860 or e.h < 640:
                self.screen = pg.display.set_mode(
                    (max(e.w, 860), max(e.h, 640)), pg.RESIZABLE
                )
        elif e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
            for k, r in self.areas.items():
                if r.collidepoint(e.pos):
                    self.acao(k)
                    break
        elif e.type == pg.MOUSEWHEEL:
            self.scroll = max(0, min(self.max_scroll, self.scroll + e.y * 42))
        elif e.type == pg.KEYDOWN:
            if e.key == pg.K_ESCAPE:
                self.sair()
            elif e.key == pg.K_BACKSPACE:
                self.data[self.campo] = self.data[self.campo][:-1]
            elif e.key in (pg.K_RETURN, pg.K_KP_ENTER):
                self.acao("ok")
            elif e.key == pg.K_TAB and not self.sessao:
                campos = (
                    ["nome", "porta"]
                    if self.modo == "Criar sala"
                    else ["nome", "ip", "porta"]
                )
                self.campo = campos[(campos.index(self.campo) + 1) % len(campos)]
        elif e.type == pg.TEXTINPUT:
            k = self.campo
            permitido = {"ip": "0123456789.", "porta": "0123456789"}.get(k)
            limite = {"ip": 15, "nome": 20, "porta": 5, "texto": 280}[k]
            self.data[k] = (
                self.data[k]
                + "".join(
                    c
                    for c in e.text
                    if c.isprintable() and (not permitido or c in permitido)
                )
            )[:limite]

    def inicio(self, w, h):
        x = w // 2 - 216
        y = (h - 574) // 2
        self.box((x - 36, y, 504, 574), PANEL, 24, LINE)
        self.txt("Conexão", x, y + 26, 27, INK, True)
        self.txt("TCP / UDP", x + 327, y + 38, 13, MINT, True)
        for row, opcoes, ativo in [
            (89, ("Criar sala", "Entrar"), self.modo),
            (289, ("TCP", "UDP"), self.protocolo),
        ]:
            self.box((x, y + row, 432, 54), BG)
            for i, k in enumerate(opcoes):
                self.button(
                    k,
                    (x + 5 + i * 213, y + row + 5, 209, 44),
                    k,
                    "#393353" if ativo == k else BG,
                    LILAC if ativo == k else DIM,
                )
        self.txt("Seu nome", x, y + 165, 15, INK, True)
        self.campo_texto("nome", (x, y + 192, 432, 48), "Como quer aparecer?")
        self.txt("Protocolo", x, y + 262, 15, INK, True)
        entrada = self.modo == "Entrar"
        if entrada:
            self.txt("IPv4 da sala", x, y + 365, 15, INK, True)
            self.campo_texto("ip", (x, y + 393, 270, 48), "127.0.0.1")
        px = x + 286 if entrada else x
        self.txt("Porta", px, y + 365, 15, INK, True)
        self.campo_texto("porta", (px, y + 393, 146 if entrada else 432, 48), "9000")
        self.txt(
            self.erro or "Escolha o mesmo protocolo e porta nos dois dispositivos.",
            x,
            y + 458,
            14,
            "#FFABA9" if self.erro else DIM,
        )
        self.button(
            "ok",
            (x, y + 499, 432, 50),
            "Abrir sala" if not entrada else "Entrar na sala",
            LILAC,
            DARK,
        )

    def conversa(self, w, h):
        self.box((22, 84, 236, h - 108), PANEL, 18, LINE)
        self.txt("SALA", 44, 110, 13, DIM, True)
        self.txt(self.protocolo, 44, 140, 27, LILAC, True)
        self.txt("Porta " + self.data["porta"], 44, 184, 15)
        self.txt(self.sessao.ip or "Este computador", 44, 210, 15, DIM)
        pg.draw.line(self.screen, LINE, (44, 257), (235, 257))
        self.txt("PARTICIPANTES", 44, 284, 13, DIM, True)
        for i, nome in enumerate((self.data["nome"].strip(), self.contato)):
            if not nome:
                continue
            y = 344 + 62 * i
            cor = [LILAC, MINT][i]
            pg.draw.circle(self.screen, cor, (63, y), 19)
            self.txt(nome[0].upper(), 63, y, 16, DARK, True, True)
            while fonte(14, True).size(nome)[0] > 131:
                nome = nome[:-2] + "…"
            self.txt(nome, 95, y - 19, 14, INK, True)
            self.txt("Você" if not i else "Participante", 95, y + 3, 13, DIM)
        self.button("sair", (42, h - 92, 196, 46), "Sair da sala", "#372635", "#FFA9BC")
        left = 282
        self.box((left, 84, w - left - 22, h - 108), PANEL, 18, LINE)
        self.txt(self.contato or "Conversa", left + 24, 105, 21, INK, True)
        self.txt(
            self.estado, left + 24, 138, 14, MINT if self.estado == "Conectado" else DIM
        )
        pg.draw.line(self.screen, LINE, (left, 176), (w - 22, 176))
        if not self.historico:
            self.txt(
                "Envie a primeira mensagem"
                if self.contato
                else (
                    "Aguardando conexão…"
                    if self.sessao.is_alive()
                    else "Saia da sala para conectar novamente."
                ),
                (left + w - 22) // 2,
                h // 2 + 14,
                19,
                DIM,
                False,
                True,
            )
        self.screen.set_clip((left + 2, 184, w - left - 26, h - 300))
        y = h - 130 + self.scroll
        f = fonte(16)
        for meu, msg, hora in reversed(self.historico):
            linhas = quebrar(msg, min(460, w - left - 160))
            largura = max(100, max(f.size(l)[0] for l in linhas) + 34)
            altura = 47 + 23 * len(linhas)
            x = w - 48 - largura if meu else left + 24
            y -= altura
            if y + altura > 184 and y < h - 116:
                self.box((x, y, largura, altura), "#473C78" if meu else "#2C3041", 16)
                for i, s in enumerate(linhas):
                    self.txt(s, x + 17, y + 12 + i * 23)
                self.txt(
                    hora,
                    x + largura - 54,
                    y + altura - 25,
                    12,
                    "#D4CAFF" if meu else DIM,
                )
            y -= 14
        self.max_scroll = max(0, 184 - y + self.scroll)
        self.screen.set_clip(None)
        self.campo_texto(
            "texto", (left + 22, h - 96, w - left - 187, 50), "Digite uma mensagem"
        )
        self.button(
            "ok",
            (w - 151, h - 96, 105, 50),
            "Enviar",
            MINT if self.estado == "Conectado" else LINE,
            DARK if self.estado == "Conectado" else DIM,
        )

    def render(self):
        self.areas.clear()
        w, h = self.screen.get_size()
        self.screen.fill(BG)
        self.box((27, 20, 36, 27), LILAC, 9)
        pg.draw.polygon(self.screen, LILAC, [(34, 42), (34, 53), (46, 42)])
        for x in (37, 45, 53):
            pg.draw.circle(self.screen, DARK, (x, 34), 2)
        self.txt(TITLE, 76, 22, 20, INK, True)
        self.txt("REDE LOCAL", w - 142, 28, 13, MINT, True)
        pg.draw.line(self.screen, LINE, (0, 67), (w, 67))
        if self.sessao:
            self.conversa(w, h)
        else:
            self.inicio(w, h + 68)
        pg.display.flip()

    def run(self):
        clock = pg.time.Clock()
        try:
            while self.ativo:
                for e in pg.event.get():
                    self.evento(e)
                self.atualizar()
                self.render()
                clock.tick(30)
        finally:
            self.sair()
            pg.quit()


if __name__ == "__main__":
    Chat().run()
