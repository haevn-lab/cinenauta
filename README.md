![Cinenauta para Windows. Sua coleção. Sua próxima sessão.](assets/github-cinenauta.png)

# Cinenauta

Player gratuito e de código aberto para Windows. Reúna **TV ao vivo, filmes e séries** das suas próprias fontes em uma interface de catálogo, com favoritos, pastas e histórico de reprodução. Também dá para abrir arquivos do PC e links diretos de vídeo.

[Versões para Windows](https://github.com/haevn-lab/cinenauta/releases) · [Read in English](README.en.md) · [Reportar um problema](https://github.com/haevn-lab/cinenauta/issues)

## O que você pode fazer

| Área | Recursos |
| --- | --- |
| **Início** | Veja destaques, continue de onde parou e acompanhe os recém-adicionados e a programação disponível em **Agora na TV**. |
| **TV ao vivo** | Navegue pelos canais, favorite emissoras e veja a programação quando sua fonte oferecer um guia. |
| **Filmes e séries** | Busque por título ou elenco, filtre por categoria, escolha temporadas e navegue pelos episódios na horizontal. As fichas mostram sinopse, elenco e retratos quando disponíveis. |
| **Minha lista** | Salve títulos com a estrela, alterne entre **Capas** e **Lista**, reorganize por arraste e personalize pastas com cores e ícones. O **Histórico** reúne o que está em andamento e o que já foi assistido. |
| **Player** | Abra arquivos locais ou links HTTP(S). Controle áudio e legendas conforme as faixas disponíveis, use tela cheia ou mantenha o vídeo em PiP enquanto navega. |
| **Progresso** | Retome a reprodução, marque títulos manualmente ou use a marcação automática perto do fim, conforme suas preferências. |

## Instalação no Windows

1. Instale o **Python 3.10 ou mais recente, de 64 bits**, o [VLC 3 de 64 bits](https://www.videolan.org/vlc/download-windows.html) e o [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) se ainda não estiver disponível.
2. Baixe o ZIP para Windows da página [Releases](https://github.com/haevn-lab/cinenauta/releases) quando uma versão estiver publicada e extraia todos os arquivos para a mesma pasta.
3. Na pasta extraída, execute `python -m pip install -r requirements.txt`.
4. Abra **Cinenauta.exe**.

![Primeiro acesso em três passos. Adicione uma fonte, explore o catálogo e salve na Minha lista.](assets/github-primeiro-acesso.png)

## Primeiro acesso

O tour apresenta o catálogo e a **Minha lista** e abre **Adicionar fonte** ao terminar. Você pode voltar a essa tela em **Configurações → Fontes**.

- **Xtream Codes** pede servidor, usuário e senha. Use HTTPS quando seu provedor oferecer.
- **Lista M3U** aceita um link HTTP(S) ou um arquivo `.m3u` ou `.m3u8`.
- Dê um **nome** a cada fonte e deixe **Lembrar neste computador** marcado para guardar várias listas. Na aba **Fontes**, você pode alternar entre elas, renomeá-las, removê-las e atualizar a fonte ativa.
- Para assistir sem configurar uma lista, use **Abrir vídeo → Deste PC** ou **Por link**.

O Cinenauta é distribuído sem canais, assinaturas ou credenciais. Use fontes e mídias que você tem autorização para acessar.

## Atualizações

O Cinenauta consulta o GitHub Releases em segundo plano e sinaliza novas versões estáveis no ícone de Configurações. Você também pode verificar em **Configurações → Sobre** e abrir a página da versão.

Para atualizar, feche o app, extraia a nova versão em uma pasta e abra o novo **Cinenauta.exe**. As fontes, o histórico e as preferências ficam no perfil do Windows, fora da pasta do ZIP.

## Player e atalhos

- Clique no vídeo para pausar ou continuar. Dê dois cliques para alternar a tela cheia.
- Em filmes e séries, use **K** para pausar ou continuar, **J** e **L** para voltar ou avançar 10 segundos, **M** para silenciar e **F** para alternar a tela cheia.
- Em **Configurações → Reprodução**, ajuste o volume inicial, o formato preferido de TV e a marcação automática de assistidos.
- Em **Configurações → Desempenho**, desligue as animações, a rotação dos destaques ou ligue o **Modo leve**.

## Dados locais e metadados

As conexões salvas ficam criptografadas com **Windows DPAPI**, vinculadas à conta que as guardou. O histórico e os favoritos ficam no banco local `%LOCALAPPDATA%\\Player IPTV\\catalog.sqlite3`, separados por fonte.

As sinopses e o elenco podem vir da fonte escolhida. Quando há um catálogo estático disponível, o TMDB complementa os metadados, e a Wikipédia pode fornecer retratos ausentes. **Configurações → Metadados** mostra a disponibilidade do catálogo. A ficha de filmes pode abrir o título no Letterboxd para você fazer sua resenha.

## Desenvolvimento e distribuição

- Para rodar a partir do código, instale os requisitos e execute `python cinenauta.py` ou abra `Abrir IPTV.cmd`.
- Rode `powershell -ExecutionPolicy Bypass -File .\\build-release.ps1` para montar o ZIP em `dist`. O empacotamento usa uma lista explícita de arquivos públicos.
- Eleve `VERSION` em `cinenauta.py` para lançar uma nova versão. Ao chegar à branch `main`, o GitHub Actions gera o ZIP e publica a release com a tag correspondente, como `v0.2.0`. O app compara a versão instalada com a versão da tag.
- Para gerar um catálogo estático autorizado, mantenha `TMDB_READ_TOKEN` como segredo do GitHub Actions e use o workflow **Catálogo TMDB**. O segredo fica no Actions.
- Para apontar para uma cópia portátil do VLC, use `IPTV_VLC_DIR` com a pasta que contém `libvlc.dll` e `plugins`.

Código sob a [licença MIT](LICENSE). Ícones [Lucide](interface/icons/LICENSE). O projeto usa LibVLC e WebView2. Logotipo TMDB de Travis Bell, sob [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Tmdb.new.logo.svg). Para relatos de segurança, consulte [SECURITY.md](SECURITY.md).
