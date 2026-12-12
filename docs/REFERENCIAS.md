# Referências

Ports da comunidade estudados ao criar o projeto (2026-12-11). Clones locais, se quiser, em
`refs/` (ignorada pelo git).

| Projeto | Commit visto | Licença | Método | O que aproveitar |
|---|---|---|---|---|
| [snuri00/ps2-web-recomp](https://github.com/snuri00/ps2-web-recomp) | `36006f7` | MIT | Recompilação estática do EE para C++ (Wasm ou nativo); runtime com GS em compute shaders (WebGPU/wgpu-native), VU1 AOT, IOP rodando os IRX do disco, SPU2, IPU | **Base de código deste projeto** (submódulo `ps2recomp/`). `port.sh` da ISO ao executável; exploração automática de ponteiros; `.pnach`; `regress.sh`; runner nativo `ps2run` |
| [moesuito/gt4-staticrecomp](https://github.com/moesuito/gt4-staticrecomp) | `b0008e8` | MIT | Construído sobre o ps2-web-recomp; renderizador próprio (CoreGS) | Processo: `TASKS.md` numerado, portões de identidade, notas curtas no launcher (en/pt-BR), canais Stable/Beta com `-rcN`, patches de comunidade refeitos como hooks, regra de "nada GPL no executável" |
| [danielalves96/gow-pc-port](https://github.com/danielalves96/gow-pc-port) | `adebc00` | **GPL-3.0** | Recompilador Rust byte-idêntico ao PS2Recomp; runtime C++ (OpenGL 4.6); IRX compilados para C++; instala compilando na máquina do jogador | **Só ideias, nunca código.** Overrides com retomada por `ctx->pc`; `game-port.toml` com stubs/entradas/MMIO; memory card compatível com PCSX2; teto de 120 FPS; não matar processo por nome |
| [FridiNaTor1/SafeHouse](https://github.com/FridiNaTor1/SafeHouse) | — | ver repo | Port por **descompilação** (Sly 1/2/3) | Launcher multiplataforma, verificação da imagem (jogo, região, integridade), ultrawide com HUD ancorado, FPS alto mantendo a velocidade, ícones de controle |
| [lorransouzaaguiar/Digimon-World-4-Recomp](https://github.com/lorransouzaaguiar/Digimon-World-4-Recomp) | `a38d0b8` | MIT | Recompilação estática de Xbox (xboxrecomp) | **Modelo de processo e de release**: CLAUDE.md/STATUS.md/PORT_NOTES.md, patch do toolkit, `soak.py --golden`, launcher PySide6 com updater, AppImage + tar.gz + zip de Windows, notas bilíngues com âncoras por versão |

Outras referências de comportamento (nunca código no executável): PCSX2, Play!, ps2sdk, PS2Recomp
(ran-j), patches `.pnach` de widescreen da comunidade.
