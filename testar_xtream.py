"""Check a saved connection and optionally probe one channel without printing credentials."""
import argparse
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import urlopen

from xtream_profile import SourceProfiles, XtreamProfile, source_client


def probe_channel(client, channel, output):
    try:
        with urlopen(client.live_url(channel, output), timeout=8) as response:
            sample = response.read(1024)
    except HTTPError as error:
        return False, f"{output}: HTTP {error.code}."
    except (OSError, ValueError, HTTPException):
        return False, f"{output}: falha de conexão ou resposta incompleta."
    valid = (sample.removeprefix(b"\xef\xbb\xbf").lstrip().startswith(b"#EXTM3U")
             if output == "m3u8" else len(sample) >= 189 and sample[0] == sample[188] == 0x47)
    if valid:
        return True, f"{output}: servidor entregou mídia ou manifesto compatível."
    return False, f"{output}: resposta vazia ou fora do formato esperado."


def main():
    parser = argparse.ArgumentParser(description="Diagnóstico privado do perfil Xtream salvo.")
    parser.add_argument("--canal", type=int, help="Posição do canal no catálogo original, começando em 1.")
    args = parser.parse_args()
    try:
        sources = SourceProfiles(XtreamProfile()).load()
        xtream = [entry for entry in sources["entries"] if entry["kind"] == "xtream"]
        record = next((entry for entry in xtream if entry["id"] == sources["active"]), xtream[0] if xtream else None)
        client = source_client(record) if record else None
    except (OSError, ValueError):
        print("Perfil salvo indisponível para esta conta do Windows.")
        return 2
    if client is None:
        print("Nenhum perfil Xtream salvo. Conecte pelo app com a opção de lembrar ativada.")
        return 2
    try:
        channels, preferred = client.live_catalog()
    except HTTPError as error:
        print(f"Falha ao consultar o catálogo (HTTP {error.code}).")
        return 1
    except (OSError, ValueError, HTTPException):
        print("Falha de conexão, autenticação ou resposta inválida do catálogo.")
        return 1
    print(f"Catálogo acessível. Canais: {len(channels)}. Formato inicial: {preferred}.")
    if args.canal is None:
        return 0
    if not 1 <= args.canal <= len(channels):
        print("Posição do canal fora do catálogo.")
        return 2
    channel = channels[args.canal - 1]
    results = [probe_channel(client, channel, output) for output in ("m3u8", "ts")]
    for _, message in results:
        print(message)
    return 0 if any(valid for valid, _ in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
