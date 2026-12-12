Digimon World Data Squad - Recomp @VERSION@  (Linux x86-64)
============================================================

Port nativo NAO OFICIAL de Digimon World Data Squad (PlayStation 2, 2007).
Unofficial native port of Digimon World Data Squad (PlayStation 2, 2007).

@URL@


Como jogar / How to play
------------------------

1. Abra o launcher:   ./DigimonDataSquad-Recomp
   (no AppImage: chmod +x no arquivo e abra-o / AppImage: chmod +x, then open it)
   Open the launcher.

2. Na tela "Jogar", escolha a imagem (.iso) do SEU disco de Digimon World
   Data Squad (PS2, NTSC-U, SLUS-21598).
   On the "Play" screen, choose the image (.iso) of YOUR OWN Digimon World
   Data Squad disc (PS2, NTSC-U, SLUS-21598).

3. Clique em JOGAR.  /  Click PLAY.

Resolucao interna, proporcao (widescreen), monitor, tela cheia e vsync ficam
em "Graficos", no launcher.  /  Internal resolution, aspect ratio
(widescreen), display, fullscreen and vsync are under "Graphics", in the
launcher.

Nada precisa ser instalado: o launcher, o Python, o Qt e a SDL2 ja vem no
pacote. O jogo NAO vem junto.
Nothing needs to be installed. The game itself is NOT included.

Controle: qualquer controle que a SDL2 reconheca (Xbox, PlayStation...), ou o
teclado (teclas trocaveis em "Controles").
Pad: any controller SDL2 recognises, or the keyboard (keys can be changed
under "Controls").

Fechar o jogo (tela cheia): Ctrl+Q no teclado, ou Select+Start segurados
por 1 segundo no controle (Back+Start no de Xbox). F11 alterna a tela cheia.
Quit the game (fullscreen): Ctrl+Q on the keyboard, or Select+Start held
for 1 second on the controller (Back+Start on Xbox). F11 toggles fullscreen.

Requisitos / Requirements: Linux x86-64, glibc @GLIBC@ ou mais nova / or
newer; placa de video com driver Vulkan (ou OpenGL, escolhido em "Graficos")
/ a GPU with a Vulkan driver (or OpenGL, picked under "Graphics").
Sem FUSE / without FUSE: ./DigimonDataSquad-Recomp-*.AppImage --appimage-extract-and-run,
ou use o .tar.gz / or use the .tar.gz.


Onde ficam as coisas / Where things are
---------------------------------------

Memory card, opcoes e logs / memory card, settings and logs:
    ~/.local/share/dwds-recomp/

O memory card (save_data/dwds.ps2) tem o formato do PCSX2: o launcher importa
e exporta cartoes .ps2 ("Saves e dados").
The memory card (save_data/dwds.ps2) uses PCSX2's format: the launcher imports
and exports .ps2 cards ("Saves & data").

Atualizacoes: o launcher avisa quando sai uma versao nova. O AppImage se
atualiza pelo botao "Atualizar agora" (tela Jogar); o .tar.gz abre a pagina.
Updates: the launcher tells you when a new version is out. The AppImage
updates itself with "Update now" (Play screen); the .tar.gz opens the page.

Se algo der errado: no launcher, Suporte > Relatar um problema. Ele abre um
relato no GitHub ja preenchido e grava um .zip com o log: arraste o .zip para
dentro do relato antes de enviar.
If something goes wrong: in the launcher, Support > Report a problem. It opens
a GitHub issue already filled in and writes a .zip with the log: drag the .zip
into the issue before sending.


Projeto de fas, sem vinculo com Bandai Namco, Toei Animation ou Sony.
Fan project, not affiliated with Bandai Namco, Toei Animation or Sony.
Nunca compartilhe arquivos do jogo. / Never share game files.
Licencas de terceiros / third-party licenses: licenses/
