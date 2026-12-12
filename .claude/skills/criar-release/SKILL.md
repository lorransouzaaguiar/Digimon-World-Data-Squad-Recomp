---
name: criar-release
description: Empacotar e publicar uma nova versão do Digimon Data Squad Recomp no GitHub (AppImage, tar.gz, zip de Windows, checksums, notas em pt-BR e en-US). Use quando o usuário pedir um release, uma nova versão, ou para gerar o pacote/executável.
---

# Criar um release

Mesmo processo do Digimon World 4 Recomp. Publicar é ação externa: só faça quando o usuário
pedir, e confirme a versão. Gerar o pacote em `dist/` é local e pode ser feito à vontade.

> `package_release.sh`, `package_win.sh` e `dist_prune.sh` existem; o `soak.py` ainda não: até ele
> existir, a conferência é a de identidade descrita no PORT_NOTES (12 quadros do boot em 4:3 contra
> `games/dwds/shots`, com o jogo do pacote). O primeiro release público é a **v1.0.0**, notas já em
> `docs/releases/v1.0.0.md`; o usuário só publica quando o repositório estiver público.

## 1. Antes

- Árvore limpa e `scripts/soak.py --golden` passando (e `--wine --golden` para o Windows).
- `STATUS.md` e os dois READMEs refletem o que mudou.
- Versão `vX.Y.Z`: a anterior está em `git tag` e em `docs/releases/`.

## 2. Notas bilíngues

Crie `docs/releases/vX.Y.Z.md`: links no topo, seção **English** e seção **Português (Brasil)**
com o mesmo conteúdo — o que mudou, como atualizar, como começar, testado, como relatar,
checksums. Escreva só o que foi verificado. Sem seção "Não testado" e sem "Problemas conhecidos"
(isso fica no `STATUS.md` e na conversa). Sempre o aviso de que os arquivos do jogo não vêm junto
e qual disco é exigido (Digimon World Data Squad, PS2, NTSC-U, serial do `STATUS.md`).

Âncoras explícitas e próprias de cada versão (o GitHub não cria âncora nos títulos do corpo de um
release, e a página de releases mostra vários ao mesmo tempo). Exemplo para v0.1.0:

```markdown
**[English](#user-content-en-v0-1-0) · [Português (Brasil)](#user-content-pt-br-v0-1-0)**

<a id="en-v0-1-0"></a>

## English
...
<a id="pt-br-v0-1-0"></a>

## Português (Brasil)
```

Depois de publicar, confira no `body_html` (API com `Accept: application/vnd.github.html+json`)
que existem `id="user-content-en-<versão>"` e `id="user-content-pt-br-<versão>"`.

## 3. Pacote

```bash
DWDS_URL=https://github.com/lorransouzaaguiar/Digimon-World-Data-Squad-Recomp scripts/package_release.sh vX.Y.Z
scripts/package_win.sh vX.Y.Z      # depois do de Linux: ele recria o SHA256SUMS
```

Gera em `dist/`: `DigimonDataSquad-Recomp-vX.Y.Z-x86_64.AppImage`, `...-linux-x86_64.tar.gz`,
`...-windows-x86_64.zip`, `SHA256SUMS-vX.Y.Z.txt` e o `...windows-x86_64.debug.exe` (**não
publicar**). Os scripts chamam `dist_prune.sh` e **falham de propósito** se acharem arquivo do
jogo, caminho da máquina de build ou biblioteca acima da glibc 2.38. Não contorne: corrija a causa.

O jogo de Linux é compilado com o zig (`cmake/toolchain-zig-linux.cmake`, glibc alvo 2.35, libc++
estática) e leva a SDL2 da roda `pysdl2-dll` em `game/lib/`; o launcher vai com Python portátil
(python-build-standalone) + PySide6 oficial, sem PyInstaller (mesmo desenho do `.zip` de Windows).
O build da máquina (Ubuntu 26.04, glibc 2.43) não serve para distribuir.

## 4. Conferir o pacote fora do projeto

Numa pasta do scratchpad, com `XDG_DATA_HOME` apontando para lá (não toque nos saves reais):
`--selftest` do AppImage, depois o jogo sem janela com um roteiro até a tela título. No Windows,
o `.zip` extraído no Wine com prefixo próprio. Janela, som, controle e disco real só o usuário
confirma: diga isso.

## 5. Publicar (após o usuário confirmar)

```bash
git add -A && git commit
git tag -a vX.Y.Z -m "Digimon Data Squad - Recomp vX.Y.Z"
git push origin main && git push origin vX.Y.Z
```

Título do release: **só `vX.Y.Z`**. Sem `gh`, use a API com a credencial que o git guarda (nunca
imprima o token):

```bash
TOKEN=$(printf 'protocol=https\nhost=github.com\n\n' | git credential fill | sed -n 's/^password=//p')
R=lorransouzaaguiar/Digimon-World-Data-Squad-Recomp
# corpo: JSON gerado em Python com open("docs/releases/vX.Y.Z.md").read()
curl -s -X POST -H "Authorization: Bearer $TOKEN" https://api.github.com/repos/$R/releases --data-binary @rel.json
# anexos: POST https://uploads.github.com/repos/$R/releases/<id>/assets?name=<arquivo>
```

Se `gh` existir: `gh release create vX.Y.Z --title vX.Y.Z --notes-file docs/releases/vX.Y.Z.md dist/<arquivos>`.

## 6. Depois

- Compare tamanho e `digest` de cada anexo com o `SHA256SUMS`.
- Informe o link, se saiu como rascunho ou publicado, e o que não foi testado.
- Atualize o "Estado" no `CLAUDE.md` e o `STATUS.md`.
