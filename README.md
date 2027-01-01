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

1. Baixe o arquivo **Windows-Setup.exe** na [versão mais recente](https://github.com/haevn-lab/cinenauta/releases/latest).
2. Execute o instalador e abra **Cinenauta** pelo menu Iniciar.

O instalador inclui o Python e o motor de reprodução do VLC. Quando o Microsoft Edge WebView2 estiver ausente, o instalador baixa e configura o componente automaticamente. Só essa etapa pode precisar de internet.

![Primeiro acesso em três passos. Adicione uma fonte, explore o catálogo e salve na Minha lista.](assets/github-primeiro-acesso.png)

## Primeiro acesso

O tour apresenta o catálogo e a **Minha lista** e abre **Adicionar fonte** ao terminar. Você pode voltar a essa tela em **Configurações → Fontes**.

- **Xtream Codes** pede servidor, usuário e senha. Use HTTPS quando seu provedor oferecer.
- **Lista M3U** aceita um link HTTP(S) ou um arquivo `.m3u` ou `.m3u8`.
- Para guias M3U, informe uma URL **XMLTV** ou use uma lista que declare a URL do guia no cabeçalho. Em **TV ao vivo**, o ícone do guia mostra os próximos programas e uma grade de horários.
- Dê um **nome** a cada fonte e deixe **Lembrar neste computador** marcado para guardar várias listas. Na aba **Fontes**, você pode alternar entre elas, renomeá-las, removê-las e atualizar a fonte ativa.
- Para assistir sem configurar uma lista, use **Abrir vídeo → Deste PC** ou **Por link**.

O Cinenauta é distribuído sem canais, assinaturas ou credenciais. Use fontes e mídias que você tem autorização para acessar.

## Atualizações

O Cinenauta consulta o GitHub Releases ao iniciar e a cada 24 horas enquanto estiver aberto. A partir da v0.3.6, o aplicativo instalado no Windows baixa novas versões estáveis em segundo plano e verifica a integridade do instalador.

Em **Configurações → Sobre**, acompanhe o download e escolha **Instalar e reiniciar** quando estiver pronto. O Cinenauta salva o progresso, fecha e reabre após a instalação. As fontes, o histórico e as preferências ficam no perfil do Windows.

Para migrar da v0.3.5 ou anterior, feche o app e execute o novo **Windows-Setup.exe** uma vez. A instalação manual também está disponível pela [página de versões](https://github.com/haevn-lab/cinenauta/releases/latest).

Após uma atualização, **O que há de novo** aparece uma vez por versão. Para incluir o resumo de uma nova versão, adicione uma lista com o atributo `data-release-notes` e o número da versão em `interface/index.html` e traduza os itens em `interface/locales.js`.

## Player e atalhos

- Clique no vídeo para pausar ou continuar. Dê dois cliques para alternar a tela cheia.
- Em filmes e séries, use **K** para pausar ou continuar, **J** e **L** para voltar ou avançar 10 segundos, **M** para silenciar e **F** para alternar a tela cheia.
- Em **Configurações → Reprodução**, ajuste o volume inicial, o formato preferido de TV e a marcação automática de assistidos.
- No menu de áudio e legendas do Player, abra uma legenda externa e ajuste a sincronização das faixas. Em **Reprodução**, escolha idiomas preferidos e o limite de créditos de filmes.
- Em **Configurações → Desempenho**, desligue as animações, a rotação dos destaques ou ligue o **Modo leve**.

## Dados locais e metadados

As conexões salvas ficam criptografadas com **Windows DPAPI**, vinculadas à conta que as guardou. O histórico e os favoritos ficam no banco local `%LOCALAPPDATA%\\Player IPTV\\catalog.sqlite3`, separados por fonte.

As sinopses e o elenco podem vir da fonte escolhida. Quando há um catálogo estático disponível, o TMDB complementa os metadados, e a Wikipédia pode fornecer retratos ausentes. **Configurações → Metadados** mostra a disponibilidade do catálogo. A ficha de filmes pode abrir o título no Letterboxd para você fazer sua resenha.

## Desenvolvimento e distribuição

- Para rodar a partir do código, use Python, LibVLC e WebView2. Instale os requisitos com `python -m pip install -r requirements.txt` e execute `python cinenauta.py`.
- Com Python 3.14 x64, rode `powershell -ExecutionPolicy Bypass -File .\\build-release.ps1` para gerar o instalador em `dist`.
- Eleve `VERSION` em `cinenauta.py` para lançar uma nova versão. Ao chegar à branch `main`, o GitHub Actions publica o instalador e o código-fonte correspondente do VLC. O app compara a versão instalada com a tag da release.
- As informações sobre os componentes distribuídos estão em [THIRD-PARTY.md](installer/THIRD-PARTY.md).
- Para gerar um catálogo estático autorizado, mantenha `TMDB_READ_TOKEN` como segredo do GitHub Actions e use o workflow **Catálogo TMDB**. O segredo fica no Actions.
- Para apontar para uma cópia portátil do VLC, use `IPTV_VLC_DIR` com a pasta que contém `libvlc.dll` e `plugins`.

Código sob a [licença MIT](LICENSE). Ícones [Lucide](interface/icons/LICENSE). O projeto usa LibVLC e WebView2. Logotipo TMDB de Travis Bell, sob [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Tmdb.new.logo.svg). Para relatos de segurança, consulte [SECURITY.md](SECURITY.md).
