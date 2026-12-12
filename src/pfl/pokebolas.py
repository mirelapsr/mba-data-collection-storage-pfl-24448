"""Pokébolas em pixel art dos rótulos do dashboard (Perguntas 1 a 5 e Carteiras).

Origem: a grade de referência enviada pela aluna (`assets/pokeballs/grade_referencia.png`,
2 linhas x 3 pokébolas de 7x7 células sobre papel quadriculado). A extração é
reproduzível:

    uv run python -m pfl.pokebolas src/pfl/assets/pokeballs/grade_referencia.png

1. detecta as linhas cinza da grade (colunas/linhas com >30% de pixels cinza-claro);
2. tira a cor média do miolo de cada célula (sem a linha da grade) e a aproxima da
   paleta fixa `PALETA`;
3. o branco ligado à borda do sprite (fundo do papel) vira transparente; o branco
   cercado pelo contorno preto é o miolo da pokébola e fica branco;
4. grava `q1.png` ... `q5.png` e `extra.png` em escala inteira (vizinho mais próximo).

`SPRITES` guarda o resultado revisado em texto, e o teste confere que a extração da grade
ainda o reproduz e que os PNGs versionados batem com ele.
"""

from __future__ import annotations

import sys
from pathlib import Path

DIR_POKEBOLAS = Path(__file__).resolve().parent / "assets" / "pokeballs"
GRADE_REFERENCIA = DIR_POKEBOLAS / "grade_referencia.png"
ESCALA = 8  # 7x7 células -> PNG de 56x56

# Paleta medida na grade (média do miolo das células). "." = fundo transparente.
PALETA: dict[str, tuple[int, int, int]] = {
    "K": (0, 0, 0),  # contorno
    "W": (255, 255, 255),  # miolo branco
    "R": (237, 37, 9),  # vermelho
    "B": (2, 127, 191),  # azul
    "Y": (251, 250, 74),  # amarelo
    "M": (143, 112, 3),  # marrom/oliva
    "G": (32, 185, 2),  # verde
    "O": (215, 140, 2),  # laranja
    "P": (251, 159, 209),  # rosa
    "V": (159, 48, 194),  # roxo
}

# Ordem da grade: linha de cima (1 a 3) e de baixo (4 a 6), da esquerda para a direita.
ARQUIVOS = ("q1.png", "q2.png", "q3.png", "q4.png", "q5.png", "extra.png")

SPRITES: dict[str, tuple[str, ...]] = {
    "q1.png": (
        "..KKK..",
        ".KRRRK.",
        "KRRKRRK",
        "KKKWKKK",
        "KWWKWWK",
        ".KWWWK.",
        "..KKK..",
    ),
    "q2.png": (
        "..KKK..",
        ".KRBRK.",
        "KBBKBBK",
        "KKKWKKK",
        "KWWKWWK",
        ".KWWWK.",
        "..KKK..",
    ),
    "q3.png": (
        "..KKK..",
        ".KYKYK.",
        "KKYKYKK",
        "KKKWKKK",
        "KWWKWWK",
        ".KWWWK.",
        "..KKK..",
    ),
    "q4.png": (
        "..KKK..",
        ".KMGOK.",
        "KOGKMGK",
        "KKKWKKK",
        "KWWKWWK",
        ".KWWWK.",
        "..KKK..",
    ),
    "q5.png": (
        "..KKK..",
        ".PVWVP.",
        "KVVKVVK",
        "KKKWKKK",
        "KWWKWWK",
        ".KWWWK.",
        "..KKK..",
    ),
    "extra.png": (
        "..KKK..",
        ".KWWWK.",
        "KWWRWWK",
        "KRRRRRK",
        "KWWRWWK",
        ".KWWWK.",
        "..KKK..",
    ),
}


def _cor_mais_proxima(rgb: tuple[int, int, int]) -> str:
    return min(PALETA, key=lambda k: sum((a - b) ** 2 for a, b in zip(PALETA[k], rgb, strict=True)))


def _fundo_transparente(linhas: list[list[str]]) -> tuple[str, ...]:
    """Branco ligado à borda (vizinhança 4) é fundo e vira `.`."""
    n, m = len(linhas), len(linhas[0])
    pilha = [(i, j) for i in range(n) for j in range(m) if i in (0, n - 1) or j in (0, m - 1)]
    while pilha:
        i, j = pilha.pop()
        if 0 <= i < n and 0 <= j < m and linhas[i][j] == "W":
            linhas[i][j] = "."
            pilha += [(i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)]
    return tuple("".join(linha) for linha in linhas)


def _linhas_da_grade(n: int, m: int, cinza) -> list[int]:
    marcadas = [i for i in range(n) if sum(cinza(i, j) for j in range(m)) > m * 0.3]
    grupos: list[list[int]] = []
    for i in marcadas:
        if grupos and i - grupos[-1][-1] <= 1:
            grupos[-1].append(i)
        else:
            grupos.append([i])
    return [g[-1] for g in grupos]


def extrair_sprites(grade: Path) -> dict[str, tuple[str, ...]]:
    """Lê a grade de referência e devolve os 6 sprites 7x7 na notação de `PALETA`."""
    from PIL import Image

    img = Image.open(grade).convert("RGB")
    px, (w, h) = img.load(), img.size

    def cinza(c: tuple[int, int, int]) -> bool:
        return 180 < c[0] < 235 and abs(c[0] - c[1]) < 8 and abs(c[1] - c[2]) < 8

    xs = _linhas_da_grade(w, h, lambda i, j: cinza(px[i, j]))
    ys = _linhas_da_grade(h, w, lambda i, j: cinza(px[j, i]))

    def celula(col: int, lin: int) -> str:
        pts = [
            px[x, y]
            for x in range(xs[col] + 3, xs[col + 1] - 2)
            for y in range(ys[lin] + 3, ys[lin + 1] - 2)
        ]
        media = tuple(sum(p[k] for p in pts) // len(pts) for k in range(3))
        return _cor_mais_proxima(media)

    # Cada pokébola ocupa 7x7 células, com 2 células de margem e 2 de espaço entre elas.
    origens = [(lin, col) for lin in (2, 11) for col in (2, 11, 20)]
    return {
        nome: _fundo_transparente([[celula(c0 + c, l0 + r) for c in range(7)] for r in range(7)])
        for nome, (l0, c0) in zip(ARQUIVOS, origens, strict=True)
    }


def renderizar(sprite: tuple[str, ...], escala: int = ESCALA):
    """Imagem RGBA do sprite, cada célula vira um bloco `escala`x`escala`."""
    from PIL import Image

    img = Image.new("RGBA", (len(sprite[0]), len(sprite)), (0, 0, 0, 0))
    for y, linha in enumerate(sprite):
        for x, k in enumerate(linha):
            if k != ".":
                img.putpixel((x, y), (*PALETA[k], 255))
    return img.resize((img.width * escala, img.height * escala), Image.NEAREST)


def gravar_pngs(sprites: dict[str, tuple[str, ...]], destino: Path = DIR_POKEBOLAS) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    for nome, sprite in sprites.items():
        renderizar(sprite).save(destino / nome, format="PNG", optimize=True)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    grade = Path(args[0]) if args else GRADE_REFERENCIA
    sprites = extrair_sprites(grade)
    for nome, sprite in sprites.items():
        print(nome, *sprite, sep="\n  ")
    if sprites != SPRITES:
        print("A extração difere de SPRITES: revise antes de gravar.", file=sys.stderr)
        return 1
    gravar_pngs(sprites)
    print(f"PNGs gravados em {DIR_POKEBOLAS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
