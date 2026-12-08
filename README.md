# Cinenauta para Windows

[Read in English](README.en.md)

Protótipo com reprodução integrada, arquivos locais, links HTTP(S) e catálogos de fontes Xtream Codes e M3U.

## Como abrir

1. Instale Python 3.10 ou mais recente, 64 bits, com Tkinter.
2. Instale o [VLC 3 para Windows de 64 bits](https://www.videolan.org/vlc/download-windows.html). O app usa a biblioteca do VLC dentro da própria janela. Para uma cópia portátil, aponte a variável `IPTV_VLC_DIR` para a pasta que contém `libvlc.dll` e `plugins`.
3. Na pasta do projeto, execute `python -m pip install -r requirements.txt` para instalar o host WebView e o suporte às capas. Esta etapa é dispensada quando as dependências já estão em `runtime/python`. A janela usa o Microsoft Edge WebView2.
4. Para gerar o executável do Windows, rode `powershell -NoProfile -ExecutionPolicy Bypass -File .\build-launcher.ps1` na pasta do projeto. Abra `Cinenauta.exe` na mesma pasta. Também é possível usar `Abrir IPTV.cmd` ou, durante o desenvolvimento, `python cinenauta.py`.

## Adicionar fontes

- Em **Configurações → Fontes → Adicionar Xtream Codes**, informe o servidor com `http://` ou `https://`, a porta quando fornecida, o usuário e a senha. O aplicativo tenta HLS e TS quando houver falha na abertura de um canal.
- Em **Configurações → Fontes → Adicionar lista M3U**, cole uma URL HTTP(S) ou escolha um arquivo `.m3u` ou `.m3u8`. O catálogo usa os grupos, caminhos e nomes de episódios da lista para identificar filmes e séries quando ela fornece essas informações.

**Lembrar neste computador** permite salvar uma fonte de cada tipo para alternar em **Fontes**. As credenciais Xtream e o endereço ou caminho da M3U são criptografados com DPAPI da conta do Windows e salvos em `%LOCALAPPDATA%\Player IPTV`. A fonte salva selecionada é restaurada na próxima abertura.

O protocolo envia os dados ao servidor escolhido. Use HTTPS quando o provedor oferecer.

Alterne entre **TV**, **Filmes** e **Séries** na barra superior. Filmes e séries exibem seis capas por linha, com rolagem independente da lista de categorias. A busca por título ou ator compartilha a barra dos filtros. Em uma série, selecione a temporada e percorra os episódios na horizontal. Os cartões mostram imagens de episódios e retratos do elenco quando disponíveis.

Use **Marcar como assistido** na página de detalhes. Em **Configurações → Reprodução**, escolha se o aplicativo deve marcar títulos ao fim da reprodução e ocultar títulos assistidos do catálogo. A bolinha verde identifica episódios novos nas séries acompanhadas. A minutagem e o histórico ficam em `%LOCALAPPDATA%\Player IPTV\catalog.sqlite3`.

**Favoritos** aparece em Filmes ou Séries quando há itens favoritados nessa seção. Em **Fila**, filmes e séries ficam juntos na ordem escolhida. Adicione pelo botão na página de detalhes e use as setas da fila para mudar a posição. A fila é salva localmente por fonte.

As sinopses e os nomes de elenco vêm do provedor. Quando a integração opcional com o TMDB encontra o título, ela complementa a sinopse, as fotos e a imagem panorâmica disponíveis. Para ampliar a busca por elenco, salve um token de leitura do TMDB em **Configurações → Idioma**. Ele é criptografado pelo Windows. A variável `CINENAUTA_TMDB_TOKEN` também pode ser usada.

Logotipo do TMDB por Travis Bell, distribuído sob [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) na [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Tmdb.new.logo.svg). A cópia usada no app é uma versão rasterizada do original.

O Início mostra a capa inteira e a sinopse dos destaques. Quando falta uma imagem panorâmica, o fundo usa um degradê com uma cor da capa. **Adicionados recentemente** reúne filmes e séries com datas fornecidas pela fonte. **Agora na TV** usa a programação Xtream para mostrar canais favoritos ou uma seleção de notícias, filmes, séries e variedades. Em **Configurações → Início**, é possível escolher quais seções aparecem.

O carrossel seleciona até cinco títulos do catálogo ativo com base em data de lançamento, data na lista, notas e popularidade disponíveis. Com o TMDB configurado, o ranking também considera filmes e séries em alta na semana. No Início, o aplicativo verifica a lista em segundo plano a cada 15 minutos. Selecione um destaque pelas bolinhas ou arraste o carrossel para o lado.

Em **Configurações → Desempenho**, o **Modo leve** desativa as animações da interface e mantém o destaque fixo. As preferências de estrelas cadentes e rotação voltam a ser aplicadas quando o modo é desligado.

A Astroteca já abre arquivos locais. A indexação de pastas e o compartilhamento pela rede seguem no roadmap.

### Diagnóstico privado

Com o perfil salvo, execute `python testar_xtream.py` na mesma conta do Windows para verificar o catálogo. Para verificar também a primeira resposta de um canal, use `python testar_xtream.py --canal 1`, onde o número é a posição no catálogo original. A saída apresenta somente contagens, formatos e o resultado do teste.

## Testar o player

- **Astroteca → Abrir vídeo** funciona com mídia local, como MP4 e MKV.
- **Configurações → Reprodução → Abrir link de vídeo** abre um endereço de mídia HTTP(S), incluindo um manifesto HLS direto.
- **Áudio** e **Legendas** exibem as faixas detectadas após começar a reprodução.
- O player de filmes e séries reúne minutagem, reprodução, volume, áudio, legendas e expansão dentro da janela do vídeo.

O projeto é gratuito e usa a [licença MIT](LICENSE) para seu código. Cada pessoa fornece suas próprias fontes e pode reproduzir as mídias que tem autorização para acessar. Relatos de segurança podem ser enviados conforme [SECURITY.md](SECURITY.md).
