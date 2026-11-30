# Pokémon Battle Advanced — Tradução PT-BR

Tradução feita por fãs para o português do Brasil do **Pokémon Battle Advanced** (Daigan Games), versão do jogo **0.6.2a**.

> Projeto não oficial, sem ligação com a Daigan Games, a Nintendo, a Game Freak ou a The Pokémon Company.
> **Este pacote não contém o jogo.** Ele traduz a cópia que você já tem e cria uma pasta separada — o jogo original não é alterado.

## O que está traduzido

Cerca de **10.300 textos**:

- Menus, interface, opções, HUD e mensagens de batalha
- Diálogos de treinadores, NPCs, placas e interiores (Centros Pokémon, lojas, ginásios, casas)
- Codex / Pokédex: descrições e categorias dos Pokémon
- **Descrições** de golpes, habilidades e itens

Ficam em inglês: **nomes** de golpes, habilidades, Pokémon, itens, pessoas e lugares.

## Métricas da tradução (0.6.2a)

**10.324 textos únicos** traduzidos, aplicados em **23.114 pontos do jogo** (o mesmo texto pode aparecer em vários lugares).

| Categoria | Traduzidos no jogo |
|---|---:|
| Falas e diálogos (mapas, treinadores, NPCs) | 3.748 |
| Falas e nomes em cenas (interiores) | 2.313 |
| Interface e mensagens (menus, batalha, HUD) | 2.402 |
| Registros da Pokédex | 152 |
| Categorias de Pokémon | 152 |
| Descrições de golpes | 271 |
| Descrições de habilidades | 55 |
| Descrições de itens | 167 |
| Nomes de NPCs genéricos | 207 |
| Codex: Pokémon | 6.086 |
| Codex: itens | 5.873 |
| Codex: efeitos de golpes | 1.688 |
| **Total** | **23.114** |

Contagem feita comparando o jogo original com o traduzido, arquivo por arquivo.
Não traduzidos de propósito: nomes de golpes, habilidades, Pokémon, itens, pessoas e lugares.

## Como instalar

Baixe o ZIP em **[Releases](../../releases)** e extraia.

### Windows (não precisa instalar nada)

1. Se quiser, coloque a pasta `traducao-ptbr` dentro da pasta do jogo.
2. Dê dois cliques em **`instalar.bat`**.
   - Se a pasta não estiver dentro do jogo, abre uma janela para escolher a pasta do jogo.
   - Se o PC não tiver Python, o instalador baixa o Python portátil oficial (python.org, ~10 MB) só para a pasta do mod e confere o download.
3. Abra o `PokemonBattleAdvanced.exe` da pasta nova **`...-PTBR`**.

### Linux

```bash
./traducao-ptbr/instalar.sh "/caminho/da/pasta/do/jogo"
```

Precisa de Python 3.14+ (ou `python3 -m pip install --user zstandard`). Depois abra o executável da pasta nova `...-PTBR`.

## Segurança do instalador

- Confere a versão do jogo pelo SHA-256 do `.pck` (0.6.2a). Se for outra versão, avisa e pergunta antes de continuar.
- Confere a integridade dos arquivos do pacote (`manifesto.json`).
- Depois de gerar o jogo traduzido, relê e verifica o resultado antes de concluir.
- Nunca modifica a pasta original. Para desinstalar, apague a pasta `-PTBR`.

## Avisos

- O save é o **mesmo** do jogo original. Não abra o original e o traduzido ao mesmo tempo.
- Não é compatível com o mod Co-op (os dois alteram os mesmos scripts do jogo).
- Quando o jogo atualizar, rode o instalador de novo na versão nova; textos novos ficam em inglês até a tradução ser atualizada.
- Não redistribua a pasta `-PTBR` (ela contém o jogo). Compartilhe só o pacote deste repositório.

## Encontrou um texto em inglês ou errado?

Abra uma [issue](../../issues) com um print da tela.
