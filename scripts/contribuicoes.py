"""Desenha o campo de lavandas com as contribuições públicas do último ano.

Uso: python3 scripts/contribuicoes.py <usuario> <pasta de saída>
Só usa a biblioteca padrão. Cores e letras ficam em scripts/lavanda.json.
"""
import json, re, sys
from pathlib import Path
from urllib.request import Request, urlopen

BASE = json.loads((Path(__file__).parent / "lavanda.json").read_text())
LEGENDA = "cada raminho é uma semana: quanto mais contribuições, mais alto ele cresce"


def semanas(html):
    dias = dict(re.findall(r'data-date="([\d-]+)" id="([\w-]+)"', html))
    textos = dict(re.findall(r'<tool-tip[^>]*for="([\w-]+)"[^>]*>(.*?)</tool-tip>', html, re.S))
    if len(dias) < 300 or any(i not in textos for i in dias.values()):
        raise SystemExit("A página de contribuições mudou: a imagem anterior foi mantida.")
    n = []
    for _, i in sorted(dias.items()):
        m = re.match(r"\s*([\d,]+) contribution", textos[i])
        n.append(int(m[1].replace(",", "")) if m else 0)
    return [n[i:i + 7] for i in range(0, len(n), 7)]


def raminho(x, y, h, inclina, w, a, c):
    s = f'<g transform="translate({x:.1f} {y}) rotate({inclina})"><g class="v" style="animation-delay:-{a * .9 % 5:.1f}s"><path d="M0 0Q{h * .05:.1f}-{h * .5:.1f} 0-{h * .92:.1f}M0-{h * .14:.1f}q{h * .13:.1f}-{h * .03:.1f} {h * .15:.1f}-{h * .16:.1f}M0-{h * .1:.1f}q-{h * .13:.1f}-{h * .03:.1f}-{h * .15:.1f}-{h * .16:.1f}" fill="none" stroke="{c["leaf"]}" stroke-width="{2.2 * w:.2f}" stroke-linecap="round"/>'
    n = max(4, int(h / 11))
    for i in range(n):
        k = i / (n - 1); yy = -h * (.42 + .5 * k); r = (5.2 - 2.4 * k) * w * (h / 90) ** .4
        for d in (-1, 1):
            s += f'<ellipse cx="{d * r * .8:.1f}" cy="{yy:.1f}" rx="{r * .72:.1f}" ry="{r * 1.05:.1f}" fill="{c["p1" if (i + (d > 0)) % 2 else "p2"]}" transform="rotate({d * 28} {d * r * .8:.1f} {yy:.1f})"/>'
    return s + f'<ellipse cy="{-h * .96:.1f}" rx="{2.3 * w:.1f}" ry="{3.6 * w:.1f}" fill="{c["p2"]}"/></g></g>'


def desenho(sem, c, celular, extra=""):
    W, H, chao, x0, passo, w = (420, 236, 186, 13, 7.5, .55) if celular else (840, 220, 194, 24, 15, .8)
    total = sum(map(sum, sem)); maior = max(max(map(sum, sem)), 1)
    titulo = f"{total} {'contribuição' if total == 1 else 'contribuições'} em um ano"
    s = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"><title>{titulo}</title><style>{extra}{BASE["fontes"]}.v{{animation:v 5s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 100%}}@keyframes v{{0%,100%{{transform:rotate(-2.5deg)}}50%{{transform:rotate(2.5deg)}}}}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
    s += f'<defs><linearGradient id="g" x2="0" y2="1"><stop stop-color="{c["card"]}"/><stop offset="1" stop-color="{c["sky2"]}"/></linearGradient><clipPath id="r"><rect width="{W}" height="{H}" rx="24"/></clipPath></defs><g clip-path="url(#r)"><rect width="{W}" height="{H}" fill="url(#g)"/><path d="M0 {chao - 8}Q{W / 4} {chao - 22} {W / 2} {chao - 10}T{W} {chao - 16}V{H}H0z" fill="{c["p3"]}"/>'
    for a, dias in enumerate(sem):
        n = sum(dias); x = x0 + a * passo
        if n: s += raminho(x, chao, 26 + 96 * (n / maior) ** .6, (a % 3 - 1) * 2, w, a, c)
        else: s += f'<path d="M{x:.1f} {chao}q{-3 * w / .8:.1f}-6{-6 * w / .8:.1f}-7M{x:.1f} {chao}q{3 * w / .8:.1f}-6 {6 * w / .8:.1f}-7" fill="none" stroke="{c["leaf"]}" stroke-width="{2.5 * w:.1f}" stroke-linecap="round"/>'
    s += f'<text x="{22 if celular else 26}" y="42" font-family="Caveat,cursive" font-weight="700" font-size="31" fill="{c["p1"]}">{titulo}</text>'
    linhas = LEGENDA.split(": ") if celular else [LEGENDA]
    for i, l in enumerate(linhas):
        s += f'<text x="{W / 2}" y="{H - 8 - 19 * (len(linhas) - 1 - i)}" text-anchor="middle" font-family="Nunito,sans-serif" font-weight="800" font-size="{15 if celular else 15.5}" fill="{c["ink"]}">{l + (":" if celular and i == 0 else "")}</text>'
    return s + "</g></svg>"


if __name__ == "__main__":
    usuario, saida = sys.argv[1], Path(sys.argv[2])
    html = urlopen(Request(f"https://github.com/users/{usuario}/contributions", headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode()
    sem = semanas(html); saida.mkdir(parents=True, exist_ok=True)
    claro, escuro = BASE["cores"]["light"], BASE["cores"]["dark"]
    for tema, cores in BASE["cores"].items():
        (saida / f"lavanda-{tema}.svg").write_text(desenho(sem, cores, False), encoding="utf-8")
    # no celular, uma imagem só, que troca de cor conforme o tema do aparelho
    lista = lambda c: ":root{" + ";".join(f"--{k}:{v}" for k, v in c.items()) + "}"
    regras = lista(claro) + "@media(prefers-color-scheme:dark){" + lista(escuro) + "}"
    (saida / "lavanda-celular.svg").write_text(desenho(sem, {k: f"var(--{k})" for k in claro}, True, regras), encoding="utf-8")
    print(sum(map(sum, sem)), "contribuições em", len(sem), "semanas")
